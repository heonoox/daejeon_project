// 표준노드링크 기반 도로 그래프 위에서 최단경로를 구한다.
// shortcut: 일방통행 구분이 없어 모든 엣지를 양방향으로 취급한다.

export function buildAdjacency(graph) {
  const adjacency = new Map()

  const addEdge = (from, to, length, linkId) => {
    if (!adjacency.has(from)) adjacency.set(from, [])
    adjacency.get(from).push({ to, length, linkId })
  }

  for (const edge of graph.edges) {
    addEdge(edge.from, edge.to, edge.length, edge.linkId)
    addEdge(edge.to, edge.from, edge.length, edge.linkId)
  }

  return adjacency
}

export function findNearestNode(graph, lat, lng) {
  let nearestId = null
  let nearestDistSq = Infinity

  for (const [nodeId, [nLng, nLat]] of Object.entries(graph.nodes)) {
    const dLat = nLat - lat
    const dLng = nLng - lng
    const distSq = dLat * dLat + dLng * dLng

    if (distSq < nearestDistSq) {
      nearestDistSq = distSq
      nearestId = nodeId
    }
  }

  return nearestId
}

// 최소 힙 - 36,000개 노드 규모에서 인터랙티브하게 쓰려면 필요함
class MinHeap {
  constructor() {
    this.items = []
  }

  push(priority, value) {
    this.items.push({ priority, value })
    let i = this.items.length - 1

    while (i > 0) {
      const parent = (i - 1) >> 1
      if (this.items[parent].priority <= this.items[i].priority) break
      ;[this.items[parent], this.items[i]] = [this.items[i], this.items[parent]]
      i = parent
    }
  }

  pop() {
    if (this.items.length === 0) return null

    const top = this.items[0]
    const last = this.items.pop()

    if (this.items.length > 0) {
      this.items[0] = last
      let i = 0

      while (true) {
        const left = i * 2 + 1
        const right = i * 2 + 2
        let smallest = i

        if (left < this.items.length && this.items[left].priority < this.items[smallest].priority) {
          smallest = left
        }
        if (right < this.items.length && this.items[right].priority < this.items[smallest].priority) {
          smallest = right
        }
        if (smallest === i) break

        ;[this.items[smallest], this.items[i]] = [this.items[i], this.items[smallest]]
        i = smallest
      }
    }

    return top
  }

  get size() {
    return this.items.length
  }
}

export function findShortestPath(graph, adjacency, startNodeId, endNodeId) {
  if (startNodeId === endNodeId) {
    return { nodeIds: [startNodeId], totalLength: 0 }
  }

  const dist = new Map([[startNodeId, 0]])
  const prev = new Map()
  const visited = new Set()
  const heap = new MinHeap()

  heap.push(0, startNodeId)

  while (heap.size > 0) {
    const { priority, value: nodeId } = heap.pop()

    if (visited.has(nodeId)) continue
    visited.add(nodeId)

    if (nodeId === endNodeId) break

    for (const edge of adjacency.get(nodeId) || []) {
      if (visited.has(edge.to)) continue

      const next = priority + edge.length

      if (next < (dist.get(edge.to) ?? Infinity)) {
        dist.set(edge.to, next)
        prev.set(edge.to, nodeId)
        heap.push(next, edge.to)
      }
    }
  }

  if (!dist.has(endNodeId)) return null

  const nodeIds = [endNodeId]
  let current = endNodeId

  while (current !== startNodeId) {
    current = prev.get(current)
    if (current === undefined) return null
    nodeIds.push(current)
  }

  nodeIds.reverse()

  return { nodeIds, totalLength: dist.get(endNodeId) }
}

export function pathToLatLngs(graph, nodeIds) {
  return nodeIds.map((id) => {
    const [lng, lat] = graph.nodes[id]
    return [lat, lng]
  })
}

// 자체 검증: 반환된 경로의 길이 합이 totalLength와 맞는지 확인
export function assertPathIsValid(graph, adjacency, result) {
  if (!result) return true

  let sum = 0

  for (let i = 0; i < result.nodeIds.length - 1; i++) {
    const from = result.nodeIds[i]
    const to = result.nodeIds[i + 1]
    const edge = (adjacency.get(from) || []).find((e) => e.to === to)

    if (!edge) {
      console.assert(false, `경로에 존재하지 않는 엣지: ${from} -> ${to}`)
      return false
    }

    sum += edge.length
  }

  const ok = Math.abs(sum - result.totalLength) < 1
  console.assert(ok, `경로 길이 불일치: 합산 ${sum} vs 보고값 ${result.totalLength}`)
  return ok
}

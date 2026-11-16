# network.xml이 약한 연결(undirected)은 돼 있어도 강한 연결(strongly connected -
# 임의의 두 지점 사이 양방향 경로가 항상 존재)은 아니라서, MATSim 라우팅이
# "No route found" 런타임 에러로 전체 실행을 중단시킴 - 가장 큰 강연결요소만
#남기고 나머지(막다른 단방향 가지 등)는 제거.
import os
import sys
from xml.etree import ElementTree as ET

ROOT = os.path.dirname(os.path.abspath(__file__))
NETWORK_PATH = os.path.join(ROOT, "public/data/matsim/network.xml")

sys.setrecursionlimit(10000)


def kosaraju_largest_scc(adj, radj, nodes):
    visited = set()
    order = []

    for start in nodes:
        if start in visited:
            continue
        stack = [(start, iter(adj.get(start, ())))]
        visited.add(start)
        while stack:
            node, it = stack[-1]
            advanced = False
            for nxt in it:
                if nxt not in visited:
                    visited.add(nxt)
                    stack.append((nxt, iter(adj.get(nxt, ()))))
                    advanced = True
                    break
            if not advanced:
                order.append(node)
                stack.pop()

    visited = set()
    best = []
    for start in reversed(order):
        if start in visited:
            continue
        comp = []
        stack = [start]
        visited.add(start)
        while stack:
            node = stack.pop()
            comp.append(node)
            for nxt in radj.get(node, ()):
                if nxt not in visited:
                    visited.add(nxt)
                    stack.append(nxt)
        if len(comp) > len(best):
            best = comp
    return set(best)


def main():
    tree = ET.parse(NETWORK_PATH)
    root = tree.getroot()
    nodes_el = root.find("nodes")
    links_el = root.find("links")

    node_ids = [n.get("id") for n in nodes_el]
    adj = {}
    radj = {}
    for link in links_el:
        fn, tn = link.get("from"), link.get("to")
        adj.setdefault(fn, []).append(tn)
        radj.setdefault(tn, []).append(fn)

    print(f"원본: 노드 {len(node_ids)}개, 링크 {len(links_el)}개")
    biggest_scc = kosaraju_largest_scc(adj, radj, node_ids)
    print(f"최대 강연결요소: 노드 {len(biggest_scc)}개")

    for n in list(nodes_el):
        if n.get("id") not in biggest_scc:
            nodes_el.remove(n)

    removed_links = 0
    for link in list(links_el):
        if link.get("from") not in biggest_scc or link.get("to") not in biggest_scc:
            links_el.remove(link)
            removed_links += 1

    print(f"정제 후: 노드 {len(list(nodes_el))}개, 링크 {len(list(links_el))}개 (링크 {removed_links}개 제거)")

    ET.indent(tree, space="  ")
    with open(NETWORK_PATH, "wb") as f:
        f.write(b'<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write(b'<!DOCTYPE network SYSTEM "http://www.matsim.org/files/dtd/network_v2.dtd">\n')
        tree.write(f, encoding="utf-8")

    size_mb = os.path.getsize(NETWORK_PATH) / 1024 / 1024
    print(f"저장: {NETWORK_PATH} ({size_mb:.1f}MB)")


if __name__ == "__main__":
    main()

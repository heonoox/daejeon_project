const fs = require('fs')

const filePath = './public/data/daejeon_map.geojson'

const data = JSON.parse(
  fs.readFileSync(filePath, 'utf8')
)

const signals = data.features.filter((feature) => {
  const p = feature.properties || {}

  return (
    p.highway === 'traffic_signals' ||
    p.traffic_signals ||
    p.crossing === 'signals'
  )
})

console.log('신호등 관련 객체:', signals.length)

const geometryCounts = {}

for (const feature of signals) {
  const type = feature.geometry?.type || 'Unknown'
  geometryCounts[type] = (geometryCounts[type] || 0) + 1
}

console.log('도형 종류:', geometryCounts)

console.log(
  JSON.stringify(
    signals.slice(0, 15).map((feature) => ({
      geometry: feature.geometry?.type,
      properties: feature.properties,
      coordinates: feature.geometry?.coordinates,
    })),
    null,
    2
  )
)
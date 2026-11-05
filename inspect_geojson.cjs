
const fs = require('fs')

const file = './public/data/daejeon_map.geojson'

console.log('도로 데이터 검사 시작...')

const raw = fs.readFileSync(file, 'utf8')
const geojson = JSON.parse(raw)

const features = geojson.features || []

const geometryTypes = {}
const highwayTypes = {}
const propertyKeys = {}

for (const feature of features) {
  const geometry = feature.geometry?.type
  const properties = feature.properties || {}

  if (geometry) {
    geometryTypes[geometry] = (geometryTypes[geometry] || 0) + 1
  }

  for (const key of Object.keys(properties)) {
    propertyKeys[key] = (propertyKeys[key] || 0) + 1
  }

  const highway = properties.highway

  if (highway) {
    highwayTypes[highway] = (highwayTypes[highway] || 0) + 1
  }
}

console.log('\n===== 검사 결과 =====')
console.log('전체 객체 수:', features.length)

console.log('\n===== 도형 종류 =====')
console.table(geometryTypes)

console.log('\n===== 도로 종류 =====')
console.table(highwayTypes)

console.log('\n===== 속성 종류 =====')
console.table(propertyKeys)

console.log('\n===== 첫 번째 객체 =====')
console.log(JSON.stringify(features[0], null, 2))

console.log('\n검사 완료!')

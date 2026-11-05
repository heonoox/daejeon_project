
const fs = require('fs')
const path = require('path')
const { XMLParser } = require('fast-xml-parser')

// ==========================================
// 기본 설정
// ==========================================

const BASE_URL =
  'https://apis.data.go.kr/6300000/GetTrsnListService1/getTrsnList1'

const OUTPUT_DIR = path.join(
  __dirname,
  'public',
  'data'
)

const OUTPUT_GEOJSON = path.join(
  OUTPUT_DIR,
  'daejeon_official_signals.geojson'
)

const OUTPUT_RAW = path.join(
  OUTPUT_DIR,
  'daejeon_official_signals_raw.json'
)

const NUM_OF_ROWS = 1000
const MAX_PAGES = 100

// ==========================================
// 환경변수 읽기
// ==========================================

function loadEnv() {
  const envPath = path.join(__dirname, '.env')

  if (!fs.existsSync(envPath)) {
    throw new Error('.env 파일이 없습니다.')
  }

  const content = fs.readFileSync(envPath, 'utf8')

  for (const line of content.split(/\r?\n/)) {
    const trimmed = line.trim()

    if (!trimmed || trimmed.startsWith('#')) {
      continue
    }

    const index = trimmed.indexOf('=')

    if (index === -1) {
      continue
    }

    const key = trimmed.slice(0, index).trim()
    const value = trimmed.slice(index + 1).trim()

    if (key && value) {
      process.env[key] = value.replace(/^["']|["']$/g, '')
    }
  }

  const serviceKey = process.env.DATA_GO_KR_SERVICE_KEY

  if (!serviceKey) {
    throw new Error(
      '.env 파일에 DATA_GO_KR_SERVICE_KEY가 없습니다.'
    )
  }

  return serviceKey
}

// ==========================================
// 응답 데이터 파싱
// ==========================================

const xmlParser = new XMLParser({
  ignoreAttributes: false,
  attributeNamePrefix: '',
  parseTagValue: false,
  trimValues: true,
})

function parseResponse(text) {
  const trimmed = text.trim()

  if (!trimmed) {
    throw new Error('API 응답이 비어 있습니다.')
  }

  if (
    trimmed.startsWith('{') ||
    trimmed.startsWith('[')
  ) {
    return JSON.parse(trimmed)
  }

  if (
    trimmed.startsWith('<')
  ) {
    return xmlParser.parse(trimmed)
  }

  throw new Error(
    'JSON 또는 XML 형식이 아닌 응답입니다: ' +
    trimmed.slice(0, 300)
  )
}

// ==========================================
// 객체 내부 값 검색
// ==========================================

function normalizeKey(key) {
  return String(key)
    .toLowerCase()
    .replace(/[_\-\s:]/g, '')
}

function findCoordinateValue(object, aliases) {
  if (!object || typeof object !== 'object') {
    return null
  }

  for (const [key, value] of Object.entries(object)) {
    const normalized = normalizeKey(key)

    if (aliases.includes(normalized)) {
      const number = Number(value)

      if (Number.isFinite(number)) {
        return number
      }
    }
  }

  return null
}

const LAT_KEYS = [
  'latitude',
  'lat',
  'la',
  'trsnla',
  'trsnlat',
  'gpsy',
  'coordy',
  'ycoord',
  '위도',
]

const LNG_KEYS = [
  'longitude',
  'lon',
  'lng',
  'lo',
  'trsnlo',
  'trsnlon',
  'gpsx',
  'coordx',
  'xcoord',
  '경도',
]

// ==========================================
// 좌표가 있는 데이터인지 검사
// ==========================================

function getCoordinates(record) {
  const lat = findCoordinateValue(
    record,
    LAT_KEYS
  )

  const lng = findCoordinateValue(
    record,
    LNG_KEYS
  )

  if (lat === null || lng === null) {
    return null
  }

  // 대한민국 주변 좌표 범위 검사
  if (
    lat < 33 ||
    lat > 39 ||
    lng < 124 ||
    lng > 132
  ) {
    return null
  }

  return { lat, lng }
}

// ==========================================
// 모든 신호등 객체 추출
// ==========================================

function collectRecords(value, result = []) {
  if (Array.isArray(value)) {
    for (const item of value) {
      collectRecords(item, result)
    }

    return result
  }

  if (!value || typeof value !== 'object') {
    return result
  }

  if (getCoordinates(value)) {
    result.push(value)
  }

  for (const child of Object.values(value)) {
    if (child && typeof child === 'object') {
      collectRecords(child, result)
    }
  }

  return result
}

// ==========================================
// API 오류 확인
// ==========================================

function findApiError(value) {
  if (!value || typeof value !== 'object') {
    return null
  }

  for (const [key, child] of Object.entries(value)) {
    const normalized = normalizeKey(key)

    if (
      normalized === 'resultcode' ||
      normalized === 'resultmsg' ||
      normalized === 'errormsg'
    ) {
      const text = String(child)

      if (
        normalized === 'resultcode' &&
        ['00', '0'].includes(text)
      ) {
        continue
      }

      if (
        normalized === 'resultmsg' &&
        ['NORMAL_SERVICE', 'NORMAL SERVICE'].includes(text)
      ) {
        continue
      }

      if (
        normalized === 'resultcode' ||
        normalized === 'resultmsg' ||
        normalized === 'errormsg'
      ) {
        if (
          text &&
          !['00', '0', 'NORMAL_SERVICE'].includes(text)
        ) {
          return `${key}: ${text}`
        }
      }
    }

    if (child && typeof child === 'object') {
      const nested = findApiError(child)

      if (nested) {
        return nested
      }
    }
  }

  return null
}

// ==========================================
// API 요청
// ==========================================

async function requestPage(serviceKey, pageNo) {
  const url = new URL(BASE_URL)

  url.searchParams.set('serviceKey', serviceKey)
  url.searchParams.set('pageNo', String(pageNo))
  url.searchParams.set('numOfRows', String(NUM_OF_ROWS))
  url.searchParams.set('type', 'json')

  console.log(`API 요청: ${pageNo} 페이지`)

  const response = await fetch(url, {
    method: 'GET',
    headers: {
      Accept: 'application/json, application/xml',
    },
    signal: AbortSignal.timeout(60000),
  })

  const text = await response.text()

  if (!response.ok) {
    throw new Error(
      `HTTP 오류 ${response.status}\n${text.slice(0, 500)}`
    )
  }

  const parsed = parseResponse(text)

  const apiError = findApiError(parsed)

  if (apiError) {
    throw new Error(`API 오류: ${apiError}`)
  }

  return parsed
}

// ==========================================
// 중복 제거
// ==========================================

function makeFeature(record) {
  const coordinates = getCoordinates(record)

  if (!coordinates) {
    return null
  }

  const properties = {
    ...record,
    source: '대전광역시 신호등조회서비스',
  }

  return {
    type: 'Feature',
    geometry: {
      type: 'Point',
      coordinates: [
        coordinates.lng,
        coordinates.lat,
      ],
    },
    properties,
  }
}

function uniqueFeatures(records) {
  const map = new Map()

  for (const record of records) {
    const feature = makeFeature(record)

    if (!feature) {
      continue
    }

    const [lng, lat] = feature.geometry.coordinates

    const key =
      `${lat.toFixed(7)},${lng.toFixed(7)}`

    if (!map.has(key)) {
      map.set(key, feature)
    }
  }

  return [...map.values()]
}

// ==========================================
// 전체 다운로드
// ==========================================

async function main() {
  console.log('')
  console.log('====================================')
  console.log(' 대전광역시 공식 신호등 데이터 수집')
  console.log('====================================')
  console.log('')

  const serviceKey = loadEnv()

  fs.mkdirSync(OUTPUT_DIR, {
    recursive: true,
  })

  const allRawPages = []
  const allRecords = []

  let previousPageSignature = ''

  for (
    let pageNo = 1;
    pageNo <= MAX_PAGES;
    pageNo++
  ) {
    const response = await requestPage(
      serviceKey,
      pageNo
    )

    allRawPages.push(response)

    const records = collectRecords(response)

    const signature = records
      .map((record) => {
        const coords = getCoordinates(record)

        return coords
          ? `${coords.lat},${coords.lng}`
          : ''
      })
      .join('|')

    // 페이지 번호가 무시되어 같은 데이터가 반복되면 중단
    if (
      pageNo > 1 &&
      signature &&
      signature === previousPageSignature
    ) {
      console.log(
        '동일한 페이지가 반복되어 다운로드를 종료합니다.'
      )
      break
    }

    previousPageSignature = signature

    allRecords.push(...records)

    console.log(
      `${pageNo}페이지 좌표 객체: ${records.length}개`
    )

    if (records.length === 0) {
      break
    }

    if (records.length < NUM_OF_ROWS) {
      break
    }

    await new Promise((resolve) =>
      setTimeout(resolve, 300)
    )
  }

  // 중복 제거
  const features = uniqueFeatures(allRecords)

  const geojson = {
    type: 'FeatureCollection',
    name: 'daejeon_official_traffic_signals',
    features,
  }

  // 원본 API 응답 저장
  fs.writeFileSync(
    OUTPUT_RAW,
    JSON.stringify(allRawPages, null, 2),
    'utf8'
  )

  // 지도용 GeoJSON 저장
  fs.writeFileSync(
    OUTPUT_GEOJSON,
    JSON.stringify(geojson, null, 2),
    'utf8'
  )

  console.log('')
  console.log('====================================')
  console.log(' 다운로드 완료')
  console.log('====================================')
  console.log(`수집한 원본 객체: ${allRecords.length}개`)
  console.log(`좌표 확인된 신호등: ${features.length}개`)
  console.log('')
  console.log('저장 파일:')
  console.log(OUTPUT_RAW)
  console.log(OUTPUT_GEOJSON)
  console.log('')

  if (features.length === 0) {
    console.log(
      '주의: 좌표 데이터가 추출되지 않았습니다.'
    )
    console.log(
      'RAW JSON 파일의 응답 구조를 확인해야 합니다.'
    )
  }

  // 은행동 주변 신호등 개수 확인
  const bankdongSignals = features.filter((feature) => {
    const [lng, lat] = feature.geometry.coordinates

    return (
      lat >= 36.322 &&
      lat <= 36.334 &&
      lng >= 127.419 &&
      lng <= 127.435
    )
  })

  console.log(
    `은행동 주변 좌표 범위 신호등: ${bankdongSignals.length}개`
  )
}

main().catch((error) => {
  console.error('')
  console.error('다운로드 실패')
  console.error(error.message)
  console.error('')
  process.exitCode = 1
})

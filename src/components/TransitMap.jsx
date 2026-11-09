
import { useEffect, useMemo, useState } from 'react'
import {
  MapContainer,
  TileLayer,
  LayersControl,
  GeoJSON,
  Marker,
  CircleMarker,
  Popup,
  Tooltip,
  Pane,
  useMap,
  useMapEvents,
} from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

// ==========================================
// 기본 설정
// ==========================================

const MAP_CENTER = [36.3504, 127.3845]

// 다운로드한 OSM 데이터 범위(127.161,36.161 ~ 127.618,36.534)에서 약 3km만 더 보이게 확장
const MAP_BOUNDS = [
  [36.134, 127.1276],
  [36.561, 127.6514],
]

const MAP_DATA_URL = '/data/daejeon_map.geojson'

const OFFICIAL_SIGNAL_URL =
  '/data/daejeon_official_signals.geojson'

const TRAFFIC_LINK_URL =
  '/data/traffic/traffic_links.geojson'

const BUS_STOPS_URL = '/data/bus/bus_stops.geojson'

const BUS_ROUTE_LINES_URL = '/data/bus/bus_route_lines.geojson'

const BUS_ROUTE_LIST_URL = '/data/bus/bus_route_list.json'

const BUS_ROUTE_STOPS_URL = '/data/bus/bus_route_stops.json'

const ROUTE_SEGMENT_SPEED_URL = '/data/bus/route_segment_speed.json'

const POPULATION_URL = '/data/population/daejeon_population_oa.geojson'

const STOP_CENTRALITY_URL = '/data/bus/stop_centrality.geojson'

const SUBWAY_STATIONS_URL = '/data/subway/daejeon_subway_stations.geojson'

// 선형 자체는 지도에 안 그리고 배차간격 메타데이터만 꺼내 쓴다
const SUBWAY_ROUTE_URL = '/data/subway/daejeon_subway_route.geojson'

const TRAM_STATIONS_URL = '/data/tram/daejeon_tram_stations.geojson'

const HOSPITALS_URL = '/data/medical/daejeon_hospitals.geojson'

const PHARMACIES_URL = '/data/medical/daejeon_pharmacies.geojson'

const WELFARE_FACILITIES_URL = '/data/welfare/daejeon_welfare_facilities.geojson'

const WELFARE_CENTERS_URL = '/data/welfare/daejeon_welfare_centers.geojson'

const SCHOOLS_URL = '/data/facilities/daejeon_schools.geojson'
const MARKETS_URL = '/data/facilities/daejeon_markets.geojson'
const GOVERNMENT_OFFICES_URL = '/data/facilities/daejeon_government_offices.geojson'

const BUSWAY_OFFICIAL_URL = '/data/bus/busway_official.geojson'

const BUILDINGS_URL = '/data/buildings/daejeon_buildings_official.geojson'

const SUBWAY_LINE_SHAPE_URL = '/data/subway/daejeon_subway_line_shape.json'

const TRAM_LINE_SHAPE_URL = '/data/tram/daejeon_tram_line_shape.json'

const BUS_LINE_SHAPE_URL = '/data/bus/bus_route_line_shape.json'

const DRIVABLE_ROADS = new Set([
  'motorway',
  'motorway_link',
  'trunk',
  'trunk_link',
  'primary',
  'primary_link',
  'secondary',
  'secondary_link',
  'tertiary',
  'tertiary_link',
  'unclassified',
  'residential',
  'living_street',
  'service',
  'road',
  'busway',
])

// ==========================================
// 레이어 목록
// ==========================================

const LAYER_GROUPS = ['대중교통', '도로·지형', '인구·시설', '분석·기타']

const LAYER_ITEMS = [
  { id: 'subway', label: '지하철(OSM 추정, 역 정보 포함)', color: '#2684ff', group: '대중교통' },
  { id: 'subwayTrains', label: '지하철 운행 시뮬레이션', color: '#60a5fa', group: '대중교통' },
  { id: 'tram', label: '트램(OSM 태그 기반, 정거장 포함)', color: '#00d9c0', group: '대중교통' },
  { id: 'tramTrains', label: '트램 운행 시뮬레이션(OSM 공사중 선형 기반)', color: '#fdba74', group: '대중교통' },
  { id: 'officialBusStops', label: '버스정류소(공식)', color: '#ffb020', group: '대중교통' },
  { id: 'busRouteLines', label: '버스 노선(공식)', color: '#22d3ee', group: '대중교통' },
  { id: 'busTrains', label: '버스 운행 시뮬레이션(선택한 노선)', color: '#facc15', group: '대중교통' },
  { id: 'busTrainsAll', label: '버스 운행 시뮬레이션(전체 노선)', color: '#facc15', group: '대중교통' },
  { id: 'railway', label: '철도', color: '#a855f7', group: '대중교통' },

  { id: 'motorway', label: '고속도로', color: '#e34b4b', group: '도로·지형' },
  { id: 'majorRoad', label: '주요도로', color: '#ed8546', group: '도로·지형' },
  { id: 'secondaryRoad', label: '보조간선도로', color: '#f2b84b', group: '도로·지형' },
  { id: 'localRoad', label: '일반도로', color: '#b8c2cc', group: '도로·지형' },
  { id: 'footway', label: '보행로', color: '#e6a4a4', group: '도로·지형' },
  { id: 'cycleway', label: '자전거도로', color: '#43c77a', group: '도로·지형' },
  { id: 'busway', label: '버스전용도로', color: '#00a9a0', group: '도로·지형' },
  { id: 'trafficLinks', label: '소통정보', color: '#f59e0b', group: '도로·지형' },
  { id: 'waterways', label: '하천', color: '#39a9db', group: '도로·지형' },

  { id: 'population', label: '고령인구 비율', color: '#fb7185', group: '인구·시설' },
  { id: 'hospitals', label: '병원·의원(공식)', color: '#60a5fa', group: '인구·시설' },
  { id: 'pharmacies', label: '약국(공식)', color: '#4ade80', group: '인구·시설' },
  { id: 'welfareFacilities', label: '장애인 편의시설(공식)', color: '#c084fc', group: '인구·시설' },
  { id: 'welfareCenters', label: '복지시설(공식)', color: '#f472b6', group: '인구·시설' },
  { id: 'schools', label: '학교(OSM 추정)', color: '#818cf8', group: '인구·시설' },
  { id: 'markets', label: '전통시장(OSM 추정)', color: '#fb923c', group: '인구·시설' },
  { id: 'governmentOffices', label: '행정기관(OSM 추정)', color: '#94a3b8', group: '인구·시설' },
  { id: 'buildings', label: '건물(공식)', color: '#aab2bd', group: '인구·시설' },

  { id: 'signals', label: '교통 신호등', color: '#ff2020', group: '분석·기타' },
  { id: 'stopCentrality', label: '정류장 중심성(연결)', color: '#a3e635', group: '분석·기타' },
  { id: 'stopBetweenness', label: '정류장 중심성(매개)', color: '#dc2626', group: '분석·기타' },
  { id: 'cars', label: '시뮬레이션 차량', color: '#ffffff', group: '분석·기타' },
]

const INITIAL_LAYER_STATE = Object.fromEntries(
  LAYER_ITEMS.map((item) => [item.id, true])
)

// ==========================================
// 객체 판별
// ==========================================

function isSignal(feature) {
  const p = feature.properties || {}

  return (
    p.highway === 'traffic_signals' ||
    Boolean(p.traffic_signals) ||
    p.crossing === 'signals'
  )
}

function isTram(p = {}) {
  return (
    p.railway === 'tram' ||
    p.railway === 'light_rail' ||
    p.tram === 'yes' ||
    p.route === 'tram' ||
    p.construction === 'tram' ||
    p['construction:railway'] === 'tram' ||
    p.proposed === 'tram' ||
    p['proposed:railway'] === 'tram'
  )
}

function isSubway(p = {}) {
  return (
    p.railway === 'subway' ||
    p.subway === 'yes'
  )
}

function isRailway(p = {}) {
  return [
    'rail',
    'narrow_gauge',
    'preserved',
    'funicular',
    'monorail',
  ].includes(p.railway)
}

function isLineFeature(feature) {
  const type = feature.geometry?.type

  return (
    type === 'LineString' ||
    type === 'MultiLineString'
  )
}

function getRoadCategory(p = {}) {
  const h = p.highway

  if (!h) return null

  if (['motorway', 'motorway_link'].includes(h)) {
    return 'motorway'
  }

  if (['trunk', 'trunk_link', 'primary', 'primary_link'].includes(h)) {
    return 'majorRoad'
  }

  if (['secondary', 'secondary_link'].includes(h)) {
    return 'secondaryRoad'
  }

  if (['footway', 'pedestrian', 'path', 'steps', 'bridleway'].includes(h)) {
    return 'footway'
  }

  if (h === 'cycleway') {
    return 'cycleway'
  }

  if (h === 'busway') {
    return 'busway'
  }

  if ([
    'tertiary',
    'tertiary_link',
    'unclassified',
    'residential',
    'living_street',
    'service',
    'road',
  ].includes(h)) {
    return 'localRoad'
  }

  return null
}

// ==========================================
// 레이어별 필터
// ==========================================

function shouldDisplayRoad(feature, category) {
  const p = feature.properties || {}

  if (!isLineFeature(feature)) return false
  if (isSignal(feature)) return false
  if (isTram(p) || isSubway(p) || isRailway(p)) return false

  return getRoadCategory(p) === category
}

function shouldDisplayTram(feature) {
  return isLineFeature(feature) &&
    isTram(feature.properties || {})
}

function shouldDisplaySubway(feature) {
  return isLineFeature(feature) &&
    isSubway(feature.properties || {})
}

function shouldDisplayRailway(feature) {
  const p = feature.properties || {}

  return (
    isLineFeature(feature) &&
    isRailway(p) &&
    !isTram(p) &&
    !isSubway(p)
  )
}

function shouldDisplayWaterway(feature) {
  return (
    isLineFeature(feature) &&
    Boolean(feature.properties?.waterway)
  )
}

// ==========================================
// 지도 스타일
// ==========================================

function getRoadStyle(feature) {
  const p = feature.properties || {}
  const h = p.highway

  const roadStyles = {
    motorway: ['#e34b4b', 5],
    motorway_link: ['#e77a65', 3],
    trunk: ['#ed8546', 4],
    trunk_link: ['#ed9a67', 3],
    primary: ['#f2b84b', 4],
    primary_link: ['#f2c56b', 3],
    secondary: ['#e8d36b', 3],
    secondary_link: ['#e8d98e', 2],
    tertiary: ['#d6d6d6', 2.5],
    tertiary_link: ['#c5c5c5', 2],
    residential: ['#b8c2cc', 2],
    living_street: ['#9ca3af', 2],
    unclassified: ['#aeb7c2', 1.8],
    service: ['#8b95a1', 1.3],
    road: ['#9ca3af', 1.5],
    footway: ['#e6a4a4', 1.8],
    pedestrian: ['#e6a4a4', 2],
    path: ['#b6a28a', 1.5],
    cycleway: ['#43c77a', 2.5],
    steps: ['#bd9b75', 2],
    busway: ['#00a9a0', 3],
  }

  const [color, weight] =
    roadStyles[h] || ['#9ca3af', 1.5]

  return {
    color,
    weight,
    opacity: 0.9,
    lineCap: 'round',
    lineJoin: 'round',
    dashArray: [
      'footway',
      'pedestrian',
      'path',
      'cycleway',
      'steps',
    ].includes(h)
      ? '4 4'
      : undefined,
  }
}

function getTramStyle() {
  return {
    color: '#00d9c0',
    weight: 6,
    opacity: 1,
    lineCap: 'round',
    lineJoin: 'round',
    className: 'tram-route-line',
  }
}

function getSubwayStyle() {
  return {
    color: '#2684ff',
    weight: 5,
    opacity: 0.95,
    lineCap: 'round',
    lineJoin: 'round',
  }
}

function getRailwayStyle() {
  return {
    color: '#a855f7',
    weight: 4,
    opacity: 0.95,
    dashArray: '8 5',
  }
}

function getWaterwayStyle() {
  return {
    color: '#39a9db',
    weight: 2,
    opacity: 0.85,
  }
}

// 혼잡코드 정의 - data.go.kr "대전광역시_대전교통정보"(getTrafficInfoAll) API 문서 기준
// (0:정보없음 1:소통원활 2:지체 3:정체)
const CONGESTION_META = {
  1: { color: '#4ade80', label: '소통원활' },
  2: { color: '#f59e0b', label: '지체' },
  3: { color: '#e34b4b', label: '정체' },
}

function getTrafficLinkStyle(feature) {
  const congestion = feature.properties?.congestion

  return {
    color: CONGESTION_META[congestion]?.color || '#64748b',
    weight: 3,
    opacity: congestion ? 0.95 : 0.4,
    lineCap: 'round',
    lineJoin: 'round',
  }
}

function bindTrafficLinkPopup(feature, layer) {
  const p = feature.properties || {}

  layer.bindPopup(
    `<strong>${p.roadName || '도로명 미상'}</strong><br/>` +
      `소통 상태: ${CONGESTION_META[p.congestion]?.label || '정보 없음'}<br/>` +
      `속도: ${p.speed != null ? `${p.speed}km/h` : '정보 없음'}<br/>` +
      `통행시간: ${p.travelT != null ? `${p.travelT}초` : '정보 없음'}<br/>` +
      `linkID: ${p.linkId}`
  )
}

// 대전시 공식 노선정보 API(getStaionByRouteAll)에서 받은 실제 좌표 기반 정류소
function createOfficialBusStopMarker(feature, latlng) {
  return L.circleMarker(latlng, {
    radius: 4,
    color: '#ffffff',
    weight: 1,
    fillColor: '#ffb020',
    fillOpacity: 1,
  })
}

function bindOfficialBusStopPopup(feature, layer) {
  const p = feature.properties || {}

  layer.bindPopup(
    `<strong>${p.name || '정류소명 미상'}</strong><br/>` +
      `경유 노선 수: ${p.routeCount ?? 0}개<br/>` +
      `정류소ID: ${p.stopId}`
  )
}

// SGIS 집계구 성연령별인구 기반. N/A(소규모 비공개)는 0 처리라 일부 과소집계될 수 있음
function getPopulationStyle(feature) {
  const ratio = feature.properties?.elderlyRatio

  const color =
    ratio == null ? '#334155' :
    ratio < 10 ? '#1e3a8a' :
    ratio < 15 ? '#2563eb' :
    ratio < 20 ? '#f59e0b' :
    ratio < 25 ? '#f97316' :
    '#dc2626'

  return {
    color: '#1e293b',
    weight: 0.5,
    fillColor: color,
    fillOpacity: 0.55,
  }
}

function bindPopulationPopup(feature, layer) {
  const p = feature.properties || {}

  layer.bindPopup(
    `집계구 ${p.oaCode}<br/>` +
      `총인구: ${p.totalPop != null ? p.totalPop.toLocaleString() : '정보 없음'}명<br/>` +
      `65세 이상: ${p.elderlyPop != null ? p.elderlyPop.toLocaleString() : '정보 없음'}명<br/>` +
      `고령인구 비율: ${p.elderlyRatio != null ? `${p.elderlyRatio}%` : '정보 없음'}`
  )
}

// 연결 중심성(이 정류장과 바로 연결된 정류장 수) 기준 크기/색 - 값이 클수록
// 여러 노선이 모이는 교통 거점. 매개/고유벡터 중심성은 팝업에서 확인
function createStopCentralityMarker(feature, latlng) {
  const degree = feature.properties?.degree || 0

  return L.circleMarker(latlng, {
    radius: Math.min(4 + degree, 16),
    color: '#1a2e05',
    weight: 1,
    fillColor: '#a3e635',
    fillOpacity: Math.min(0.3 + degree * 0.06, 0.9),
  })
}

// 매개중심성은 분포가 심하게 치우쳐 있어서 백분위수 기준으로 색칠한다
// (build_stop_network.cjs가 저장한 betweennessPercentiles 사용)
function createBetweennessMarkerFactory(percentiles) {
  return (feature, latlng) => {
    const value = feature.properties?.betweenness || 0
    const p = percentiles || {}

    const [color, radius] =
      value === 0 ? ['#64748b', 3] :
      value < p.p50 ? ['#60a5fa', 4] :
      value < p.p75 ? ['#3b82f6', 6] :
      value < p.p90 ? ['#f59e0b', 8] :
      value < p.p95 ? ['#f97316', 11] :
      value < p.p99 ? ['#ef4444', 14] :
      ['#991b1b', 18]

    return L.circleMarker(latlng, {
      radius,
      color: '#1e293b',
      weight: 1,
      fillColor: color,
      fillOpacity: 0.8,
    })
  }
}

function bindStopCentralityPopup(feature, layer) {
  const p = feature.properties || {}

  layer.bindPopup(
    `<strong>${p.name || '정류소명 미상'}</strong><br/>` +
      `연결 중심성: ${p.degree}<br/>` +
      `매개 중심성: ${p.betweenness}<br/>` +
      `고유벡터 중심성: ${p.eigenvector}`
  )
}

// KRIC 레일포털 "역 편의정보 자료 조사서" 기준 공식 역 좌표는 OSM
// 선로(지하철 OSM 추정 레이어)랑 최대 140m씩 떨어져 있어서, 그대로
// 찍으면 역이 선 옆에 따로 떨어져 보임 - lineShape로 선 위 가장 가까운
// 점으로 스냅해서 찍는다(열차 시뮬레이션이 쓰는 좌표랑 동일).
function createSubwayStationMarker(lineShape, showLabel) {
  return (feature, latlng) => {
    const name = feature.properties?.name
    const idx = lineShape?.toBanseok?.stationIndex?.[name]
    const snapped =
      idx !== undefined
        ? L.latLng(lineShape.toBanseok.line[idx][1], lineShape.toBanseok.line[idx][0])
        : latlng

    const marker = L.circleMarker(snapped, {
      radius: 5,
      color: '#1e293b',
      weight: 1,
      fillColor: '#93c5fd',
      fillOpacity: 1,
    })

    if (showLabel) {
      marker.bindTooltip(name, { permanent: true, direction: 'top', className: 'subway-station-label' })
    }

    return marker
  }
}

// 요일별 배차간격(KRIC 시각표 기반, 반석/판암 전 구간 운행 기준)을
// 역 팝업에 같이 보여준다 - 노선 선형 자체는 정류장을 직선으로 이은
// 것뿐이라 지도에 안 그림, OSM 선형이 더 정확해서 그쪽을 믿는다
function createSubwayStationPopupBinder(headway) {
  return (feature, layer) => {
    const p = feature.properties || {}

    const headwayRows = headway
      ? Object.entries(headway)
          .map(([day, directions]) => {
            const d = directions['반석(칠성대)'] || Object.values(directions)[0]
            return d ? `${day} 평균 ${d.avgHeadwayMin}분` : ''
          })
          .filter(Boolean)
          .join('<br/>')
      : ''

    layer.bindPopup(
      `<strong>${p.name}</strong> (${p.stationNo})<br/>` +
        `${p.nameEn || ''}<br/>` +
        `개통일: ${p.openedAt || '정보 없음'}` +
        (headwayRows ? `<br/>${headwayRows}` : '')
    )
  }
}

// 건강보험심사평가원 병원정보서비스/약국정보서비스 - 공식 데이터
// 학교/전통시장/행정기관 - OSM(daejeon_map.geojson)에서 뽑음(공식 출처
// 아님). 셋 다 이름만 있는 단순 포인트라 마커/팝업 함수를 공용으로 씀.
function createFacilityMarker(color) {
  return (feature, latlng) =>
    L.circleMarker(latlng, {
      radius: 4,
      color: '#1e293b',
      weight: 1,
      fillColor: color,
      fillOpacity: 0.9,
    })
}

function bindFacilityPopup(feature, layer) {
  const p = feature.properties || {}
  const extra = p.schoolType || p.operator || ''
  layer.bindPopup(`<strong>${p.name}</strong>${extra ? ` (${extra})` : ''}`)
}

function createHospitalMarker(feature, latlng) {
  return L.circleMarker(latlng, {
    radius: 4,
    color: '#1e293b',
    weight: 1,
    fillColor: '#60a5fa',
    fillOpacity: 0.9,
  })
}

function bindHospitalPopup(feature, layer) {
  const p = feature.properties || {}
  layer.bindPopup(
    `<strong>${p.name}</strong> (${p.type})<br/>` +
      `${p.address || ''}<br/>` +
      `${p.phone || '전화번호 정보 없음'}`
  )
}

// 대전장애인단체총연합회 정보드림(djid.or.kr) 편의시설 목록 - 공식 데이터
// (좌표는 원본에 없어서 카카오 로컬 API로 지오코딩함, 882건 중 874건 성공)
function createWelfareFacilityMarker(feature, latlng) {
  return L.circleMarker(latlng, {
    radius: 4,
    color: '#1e293b',
    weight: 1,
    fillColor: '#c084fc',
    fillOpacity: 0.9,
  })
}

function bindWelfareFacilityPopup(feature, layer) {
  const p = feature.properties || {}
  const amenities = (p.amenities || []).join(', ')
  layer.bindPopup(
    `<strong>${p.name}</strong> (${p.facilityType})<br/>` +
      `${p.address || ''}<br/>` +
      `${p.phone || '전화번호 정보 없음'}` +
      (amenities ? `<br/>편의시설: ${amenities}` : '')
  )
}

// 대전장애인단체총연합회 정보드림(djid.or.kr) 복지시설 목록 - 공식 데이터
// (편의시설 레이어와 같은 이유로 좌표 없어서 카카오 로컬 API로 지오코딩,
// 517건 중 512건 성공)
function createWelfareCenterMarker(feature, latlng) {
  return L.circleMarker(latlng, {
    radius: 4,
    color: '#1e293b',
    weight: 1,
    fillColor: '#f472b6',
    fillOpacity: 0.9,
  })
}

function bindWelfareCenterPopup(feature, layer) {
  const p = feature.properties || {}
  layer.bindPopup(
    `<strong>${p.name}</strong> (${p.orgType})<br/>` +
      `${p.address || ''}<br/>` +
      `${p.phone || '전화번호 정보 없음'}`
  )
}

function createPharmacyMarker(feature, latlng) {
  return L.circleMarker(latlng, {
    radius: 4,
    color: '#1e293b',
    weight: 1,
    fillColor: '#4ade80',
    fillOpacity: 0.9,
  })
}

function bindPharmacyPopup(feature, layer) {
  const p = feature.properties || {}
  layer.bindPopup(
    `<strong>${p.name}</strong><br/>` +
      `${p.address || ''}<br/>` +
      `${p.phone || '전화번호 정보 없음'}`
  )
}

// 트램 역도 지하철과 같은 문제: 직접 제작한 역 좌표가 OSM 선형이랑 최대
// 50m 떨어져 있어서, lineShape로 선 위 가장 가까운 점으로 스냅해서 찍는다.
const TRAM_LINE_TYPE_TO_BRANCH = { 본선: 'mainline', 연축지선: 'yeonchuk', 진잠지선: 'jinjam' }

function createTramStationMarker(lineShape, showLabel) {
  return (feature, latlng) => {
    const p = feature.properties || {}
    const branch = lineShape?.[TRAM_LINE_TYPE_TO_BRANCH[p.lineType]]
    const idx = branch?.stationIndex?.[p.name]
    const snapped = idx !== undefined ? L.latLng(branch.line[idx][1], branch.line[idx][0]) : latlng

    const marker = L.circleMarker(snapped, {
      radius: 5,
      color: '#1e293b',
      weight: 1,
      fillColor: '#fdba74',
      fillOpacity: 1,
    })

    if (showLabel) {
      marker.bindTooltip(p.name, { permanent: true, direction: 'top', className: 'subway-station-label' })
    }

    return marker
  }
}

function bindTramStationPopup(feature, layer) {
  const p = feature.properties || {}
  layer.bindPopup(`<strong>${p.name}</strong><br/>${p.lineType || ''}`)
}

function getBusRouteLineStyle() {
  return {
    color: '#22d3ee',
    weight: 2,
    opacity: 0.5,
  }
}

function bindBusRouteLinePopup(feature, layer) {
  layer.bindPopup(`노선ID: ${feature.properties?.routeId}`)
}

// data.go.kr 대전광역시_버스전용차로 현황(15081423) 공식 구간표 기반(가로변만) -
// 좌표가 없어서 교차로명을 지오코딩 후 같은 도로명 OSM 선형으로 추적.
// 추적 거리가 공식 거리와 5% 넘게 다르거나 경로를 못 찾은 건 뺐음
// (build_busway_official.cjs 참고) - 일부만 있음. 버스전용도로(OSM)
// 레이어와 같은 토글로 묶어서 보여줌.
function getBuswayOfficialStyle() {
  return {
    color: '#00a9a0',
    weight: 4,
    opacity: 0.8,
  }
}

function bindBuswayOfficialPopup(feature, layer) {
  const p = feature.properties || {}
  layer.bindPopup(
    `<strong>${p.name}</strong> (${p.category})<br/>` +
      `${p.section}<br/>` +
      `공식 거리: ${p.officialKm}km<br/>` +
      `${p.note || ''}`
  )
}

function getBuildingStyle() {
  return {
    color: '#777f89',
    weight: 0.6,
    fillColor: '#aab2bd',
    fillOpacity: 0.55,
  }
}

// ==========================================
// 신호등 마커
// ==========================================

function createSignalMarker(feature, latlng) {
  return L.circleMarker(latlng, {
    radius: 5,
    color: '#ffffff',
    weight: 1,
    fillColor: '#ff2020',
    fillOpacity: 0.95,
  })
}

// ==========================================
// 신호등 좌표 중복 제거
// ==========================================

function coordinateKey(lng, lat) {
  return `${Number(lng).toFixed(6)},${Number(lat).toFixed(6)}`
}

function isInsideMap(lng, lat) {
  return (
    lat >= MAP_BOUNDS[0][0] &&
    lat <= MAP_BOUNDS[1][0] &&
    lng >= MAP_BOUNDS[0][1] &&
    lng <= MAP_BOUNDS[1][1]
  )
}

function combineSignalData(osmData, officialData) {
  const result = []
  const seen = new Set()

  function addFeature(feature, source) {
    if (feature.geometry?.type !== 'Point') {
      return
    }

    const coordinates = feature.geometry.coordinates

    if (!Array.isArray(coordinates) || coordinates.length < 2) {
      return
    }

    const lng = Number(coordinates[0])
    const lat = Number(coordinates[1])

    if (
      !Number.isFinite(lng) ||
      !Number.isFinite(lat) ||
      !isInsideMap(lng, lat)
    ) {
      return
    }

    const key = coordinateKey(lng, lat)

    if (seen.has(key)) return

    seen.add(key)

    result.push({
      type: 'Feature',
      geometry: {
        type: 'Point',
        coordinates: [lng, lat],
      },
      properties: {
        ...(feature.properties || {}),
        signalSource: source,
      },
    })
  }

  for (const feature of officialData.features || []) {
    addFeature(feature, '대전광역시 공식 데이터')
  }

  for (const feature of osmData.features || []) {
    if (isSignal(feature)) {
      addFeature(feature, 'OpenStreetMap')
    }
  }

  return {
    type: 'FeatureCollection',
    name: 'daejeon_combined_signals',
    features: result,
  }
}

// ==========================================
// 차량 아이콘
// ==========================================

const carIcon = L.divIcon({
  className: 'traffic-car-container',
  html: '<div class="traffic-car">🚗</div>',
  iconSize: [20, 20],
  iconAnchor: [10, 10],
})

// ==========================================
// 차량 경로 추출
// ==========================================

function getRoadPaths(data) {
  const paths = []

  for (const feature of data.features || []) {
    const p = feature.properties || {}

    if (!DRIVABLE_ROADS.has(p.highway)) {
      continue
    }

    const geometry = feature.geometry

    if (!geometry) continue

    if (
      geometry.type === 'LineString' &&
      geometry.coordinates.length >= 2
    ) {
      paths.push(geometry.coordinates)
    }

    if (geometry.type === 'MultiLineString') {
      for (const line of geometry.coordinates) {
        if (line.length >= 2) {
          paths.push(line)
        }
      }
    }
  }

  return paths
}

// ==========================================
// 차량 위치 계산
// ==========================================

function getPositionOnPath(path, progress) {
  if (!path || path.length < 2) {
    return null
  }

  const segmentCount = path.length - 1
  const position = progress * segmentCount

  const index = Math.min(
    Math.floor(position),
    segmentCount - 1
  )

  const ratio = position - index

  const start = path[index]
  const end = path[index + 1]

  const lng =
    start[0] + (end[0] - start[0]) * ratio

  const lat =
    start[1] + (end[1] - start[1]) * ratio

  return [lat, lng]
}

// ==========================================
// 차량 시뮬레이션
// ==========================================

function RoadTrafficSimulation({ data, visible }) {
  const [tick, setTick] = useState(0)

  const paths = useMemo(() => {
    return getRoadPaths(data)
      .filter((path) => path.length >= 3)
      .slice(0, 1200)
  }, [data])

  const cars = useMemo(() => {
    if (paths.length === 0) return []

    return Array.from({ length: 45 }, (_, index) => ({
      id: index,
      pathIndex: (index * 17) % paths.length,
      phase: ((index * 37) % 100) / 100,
      speed: 0.0008 + (index % 5) * 0.00012,
    }))
  }, [paths])

  useEffect(() => {
    if (!visible) return undefined

    const timer = setInterval(() => {
      setTick((value) => value + 1)
    }, 100)

    return () => clearInterval(timer)
  }, [visible])

  if (!visible) return null

  return (
    <>
      {cars.map((car) => {
        const path = paths[car.pathIndex]

        const progress =
          (car.phase + tick * car.speed) % 1

        const position =
          getPositionOnPath(path, progress)

        if (!position) return null

        return (
          <Marker
            key={car.id}
            position={position}
            icon={carIcon}
            interactive={false}
            pane="carPane"
          />
        )
      })}
    </>
  )
}

// ==========================================
// 지하철 운행 시뮬레이션
// ==========================================

const subwayTrainIcon = L.divIcon({
  className: 'traffic-car-container',
  html: '<div class="traffic-car">🚇</div>',
  iconSize: [20, 20],
  iconAnchor: [10, 10],
})

const SUBWAY_DIRECTIONS = ['반석(칠성대)', '판암(대전대)']

const DAYS_OF_WEEK = ['월', '화', '수', '목', '금', '토', '일']

// 헤드웨이 데이터엔 평일/토요일/휴일 3종만 있어서 공휴일은 못 따짐
function dayToHeadwayType(day) {
  if (day === '토') return '토요일'
  if (day === '일') return '휴일'
  return '평일'
}

function toMinutes(hhmm) {
  const [h, m] = hhmm.split(':').map(Number)
  return h * 60 + m
}

// 배차간격 통계(firstDeparture~lastDeparture, tripCount)로 출발시각을
// 균등 생성 - 실제 매 열차 출발시각 원본은 안 쓰고 근사함.
function synthesizeDepartures(direction) {
  const firstMin = toMinutes(direction.firstDeparture)
  const lastMin = toMinutes(direction.lastDeparture)
  const n = direction.tripCount

  if (!n || n <= 1) return [firstMin]

  const step = (lastMin - firstMin) / (n - 1)
  return Array.from({ length: n }, (_, i) => Math.round(firstMin + i * step))
}

function haversineMetersLatLng(lat1, lng1, lat2, lng2) {
  const R = 6371000
  const toRad = (v) => (v * Math.PI) / 180
  const dLat = toRad(lat2 - lat1)
  const dLng = toRad(lng2 - lng1)
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2
  return 2 * R * Math.asin(Math.sqrt(a))
}

function pathLengthMeters(points) {
  let total = 0
  for (let i = 0; i < points.length - 1; i++) {
    const [lng1, lat1] = points[i]
    const [lng2, lat2] = points[i + 1]
    total += haversineMetersLatLng(lat1, lng1, lat2, lng2)
  }
  return total
}

function pointAtDistanceAlong(points, targetDist) {
  let acc = 0
  for (let i = 0; i < points.length - 1; i++) {
    const [lng1, lat1] = points[i]
    const [lng2, lat2] = points[i + 1]
    const segDist = haversineMetersLatLng(lat1, lng1, lat2, lng2)
    if (acc + segDist >= targetDist) {
      const frac = segDist > 0 ? (targetDist - acc) / segDist : 0
      return [lat1 + (lat2 - lat1) * frac, lng1 + (lng2 - lng1) * frac]
    }
    acc += segDist
  }
  const [lastLng, lastLat] = points[points.length - 1]
  return [lastLat, lastLng]
}

// 자정 넘김(clockMin>1440 가능)을 다시 00:00~23:45로 접고 15분 단위로
// 내림해서 route_segment_speed.json의 시간대 키("05:00" 등)와 맞춘다.
function timeSlotLabel(min) {
  const wrapped = (((Math.floor(min / 15) * 15) % 1440) + 1440) % 1440
  const h = String(Math.floor(wrapped / 60)).padStart(2, '0')
  const m = String(wrapped % 60).padStart(2, '0')
  return `${h}:${m}`
}

// orderedStations: 열차가 지나는 순서대로 정렬된 역 배열
// offsets: 같은 길이, 0부터 시작해 증가하는 출발 후 경과(분)
// lineShape: build_subway_line_shape.cjs가 만든 {line, stationIndex} -
// 역과 역 사이를 직선이 아니라 실제 OSM 선로 모양대로 이동시키려고 씀
const SUBWAY_DWELL_MIN = 0.3 // 역마다 약 18초 정차(승하차 시간), 공식 역간 소요시간 안에서 나눠씀

function interpolateAlongStations(orderedStations, offsets, elapsedMin, lineShape) {
  for (let i = 0; i < orderedStations.length - 1; i++) {
    if (elapsedMin >= offsets[i] && elapsedMin <= offsets[i + 1]) {
      const span = offsets[i + 1] - offsets[i]
      const dwell = Math.min(SUBWAY_DWELL_MIN, span * 0.4)
      const tInSegment = elapsedMin - offsets[i]

      const nextStationName = orderedStations[i + 1].properties.name

      if (tInSegment < dwell) {
        // 역의 공식 좌표가 아니라 선 위로 스냅된 좌표를 써야 함 - 공식
        // 좌표는 OSM 선로랑 최대 140m씩 떨어져 있어서, 그대로 쓰면
        // 정차할 때마다 열차가 선 밖으로 튀었다가 돌아오는 것처럼 보임
        const idx = lineShape.stationIndex[orderedStations[i].properties.name]
        const [lng, lat] = lineShape.line[idx]
        return { position: [lat, lng], nextStationName, speedKmh: 0 }
      }

      const travelSpan = span - dwell
      const frac = travelSpan > 0 ? (tInSegment - dwell) / travelSpan : 1

      const idxA = lineShape.stationIndex[orderedStations[i].properties.name]
      const idxB = lineShape.stationIndex[orderedStations[i + 1].properties.name]
      const lo = Math.min(idxA, idxB)
      const hi = Math.max(idxA, idxB)
      let segment = lineShape.line.slice(lo, hi + 1)
      if (idxA > idxB) segment = [...segment].reverse()

      const distM = pathLengthMeters(segment)
      // 배차표상 역간 소요시간(span, 분)으로 역산한 평균 속도 - 실측
      // 센서 속도가 아니라 공식 소요시간 기준 추정치임
      const speedKmh = travelSpan > 0 ? Math.round((distM / 1000 / (travelSpan / 60)) * 10) / 10 : 0

      return { position: pointAtDistanceAlong(segment, distM * frac), nextStationName, speedKmh }
    }
  }
  return null
}

function getSubwayTrainPosition(stationsSorted, elapsedMin, direction, lineShape) {
  if (direction === '반석(칠성대)') {
    const offsets = stationsSorted.map((s) => s.properties.offsetFromPanamMin)
    return interpolateAlongStations(stationsSorted, offsets, elapsedMin, lineShape.toBanseok)
  }

  const reversed = [...stationsSorted].reverse()
  const offsets = reversed.map((s) => s.properties.offsetFromBanseokMin)
  return interpolateAlongStations(reversed, offsets, elapsedMin, lineShape.toPanam)
}

function SubwayTrainSimulation({ stations, lineShape, headway, dayType, clockMin, visible }) {
  const stationsSorted = useMemo(() => {
    if (!stations) return []
    return [...stations.features].sort(
      (a, b) => Number(a.properties.stationNo) - Number(b.properties.stationNo)
    )
  }, [stations])

  const schedules = useMemo(() => {
    const dayHeadway = headway?.[dayType]
    if (!dayHeadway) return {}

    const result = {}
    for (const dir of SUBWAY_DIRECTIONS) {
      const d = dayHeadway[dir]
      if (d) result[dir] = synthesizeDepartures(d)
    }
    return result
  }, [headway, dayType])

  if (!visible || stationsSorted.length === 0 || !lineShape) return null

  const trains = []
  for (const dir of SUBWAY_DIRECTIONS) {
    for (const dep of schedules[dir] || []) {
      const elapsed = clockMin - dep
      if (elapsed < 0 || elapsed > 40) continue
      const info = getSubwayTrainPosition(stationsSorted, elapsed, dir, lineShape)
      if (info) trains.push({ key: `${dir}-${dep}`, ...info })
    }
  }

  return (
    <>
      {trains.map((t) => (
        <Marker key={t.key} position={t.position} icon={subwayTrainIcon} interactive pane="subwayTrainPane">
          <Popup>
            지하철 1호선
            <br />
            다음 역: {t.nextStationName}
            <br />
            속도: 약 {t.speedKmh}km/h (배차표 기반 추정)
          </Popup>
        </Marker>
      ))}
    </>
  )
}

// ==========================================
// 트램 운행 시뮬레이션 (2호선, 아직 미개통 - 역 순서/분기점은 공식
// 자료로 확인했고 선형은 OSM에 올라온 공사중 선형(건설 중인 실제 궤도)
// 기준, 역간 소요시간은 표정속도를 거리비례로 배분한 추정치)
// ==========================================

const tramTrainIcon = L.divIcon({
  className: 'traffic-car-container',
  html: '<div class="traffic-car">🚊</div>',
  iconSize: [20, 20],
  iconAnchor: [10, 10],
})

const TRAM_SERVICE_START_MIN = 330 // 05:30
const TRAM_SERVICE_END_MIN = 1470 // 다음날 00:30
const TRAM_MAINLINE_PEAK_HEADWAY = 8
const TRAM_MAINLINE_OFFPEAK_HEADWAY = 10.67
const TRAM_BRANCH_HEADWAY = 10.67
// OSM에 "service":"yard"로 잡힌 차량기지가 정부청사역에서 65m 거리(가장
// 가까운 역) - 본선 순환 열차는 전부 거기서 출고한다고 보고 그 역을
// 기준점으로 삼음. 지선은 차량기지에서 바로 이어지는 선형이 없어서
// (본선 경유 회송은 모델링 안 함) 기존대로 지선 첫 역을 기준점으로 둠.
const TRAM_MAINLINE_DEPOT_STATION = '정부청사(서구청·둔산경찰서·을지대병원)'

function isTramMainlinePeak(clockMin) {
  const m = ((clockMin % 1440) + 1440) % 1440
  return (m >= 420 && m < 540) || (m >= 1080 && m < 1200) // 07-09시, 18-20시
}

function tramOrderedStations(names, branch) {
  return names.map((name) => ({
    properties: { name },
    geometry: { coordinates: branch.line[branch.stationIndex[name]] },
  }))
}

function getTramTrainPosition(branch, elapsedMin, reverse) {
  const order = reverse ? [...branch.stationOrder].reverse() : branch.stationOrder
  const offsets = order.map((name) =>
    reverse ? branch.totalMin - branch.stationOffsetMin[name] : branch.stationOffsetMin[name]
  )
  return interpolateAlongStations(tramOrderedStations(order, branch), offsets, elapsedMin, branch)
}

// 본선은 루프라 한 바퀴 돌면 그대로 다음 바퀴로 이어짐(절대 안 사라짐).
// 지선은 루프가 아니라서 끝까지 갔다가 똑같이 거꾸로 돌아오는 왕복
// 셔틀로 돈다 - 그래서 "주기"가 루프는 totalMin, 지선은 totalMin*2(왕복).
// 루프(본선)는 cycleElapsed=0이 차량기지(정부청사역)가 되도록 기준점을
// 옮겨서, 열차가 서대전역이 아니라 실제 차고지에서 출고하는 것으로 봄.
function positionInCycle(branch, cycleElapsed, isLoop, reverse) {
  if (isLoop) {
    const depotOffset = reverse
      ? branch.totalMin - branch.stationOffsetMin[TRAM_MAINLINE_DEPOT_STATION]
      : branch.stationOffsetMin[TRAM_MAINLINE_DEPOT_STATION]
    const elapsedFromLoopZero = (cycleElapsed + depotOffset) % branch.totalMin
    return getTramTrainPosition(branch, elapsedFromLoopZero, reverse)
  }
  if (cycleElapsed <= branch.totalMin) return getTramTrainPosition(branch, cycleElapsed, false)
  return getTramTrainPosition(branch, cycleElapsed - branch.totalMin, true)
}

// headway만큼 간격을 두고 도는 열차 여러 대를 한 번에 계산. 각 열차는
// 서비스 시작(05:30) 시각에 자기 순번만큼(k*headway) 늦게 종점에서
// 출발하고, 그 뒤로는 절대 사라지지 않고 계속 순환/왕복함(그래서 05:30
// 직후엔 열차가 하나씩만 보이다가 첫 바퀴가 돌 때까지 점점 늘어남).
// 루프(본선)는 상행/하행이 각자 따로 도니까 reverse로 방향을 고정해서
// 넘김, 왕복 지선은 한 열차가 방향을 번갈아가며 왕복하는 거라 reverse
// 의미 없음.
function getCirculatingTrains(branch, effectiveClock, headwayMin, isLoop, reverse) {
  if (effectiveClock < TRAM_SERVICE_START_MIN) return []
  const period = isLoop ? branch.totalMin : branch.totalMin * 2
  const numTrains = Math.max(1, Math.round(period / headwayMin))
  const spacing = period / numTrains
  const positions = []
  for (let k = 0; k < numTrains; k++) {
    const entryTime = TRAM_SERVICE_START_MIN + k * spacing
    if (effectiveClock < entryTime) continue
    const cycleElapsed = (effectiveClock - entryTime) % period
    const position = positionInCycle(branch, cycleElapsed, isLoop, reverse)
    // trainId(k, 출발 순번)를 같이 넘겨서 React key가 "몇 번째로 그려졌는지"가
    // 아니라 "어느 열차인지"로 고정되게 함 - 안 그러면 운행 중인 열차 수가
    // 바뀔 때(05:30 이후 점점 늘어남) 팝업이 다른 열차로 튀어버림
    if (position) positions.push({ ...position, trainId: k })
  }
  return positions
}

function TramTrainSimulation({ lineShape, clockMin, visible }) {
  if (!visible || !lineShape) return null

  const effectiveClock = clockMin < TRAM_SERVICE_START_MIN ? clockMin + 1440 : clockMin
  if (effectiveClock > TRAM_SERVICE_END_MIN) return null

  const mainlineHeadway = isTramMainlinePeak(effectiveClock)
    ? TRAM_MAINLINE_PEAK_HEADWAY
    : TRAM_MAINLINE_OFFPEAK_HEADWAY

  const trains = []
  for (const reverse of [false, true]) {
    for (const info of getCirculatingTrains(lineShape.mainline, effectiveClock, mainlineHeadway, true, reverse)) {
      trains.push({ key: `mainline-${reverse}-${info.trainId}`, label: '트램 본선', ...info })
    }
  }
  for (const branchName of ['yeonchuk', 'jinjam']) {
    for (const info of getCirculatingTrains(lineShape[branchName], effectiveClock, TRAM_BRANCH_HEADWAY, false, false)) {
      trains.push({
        key: `${branchName}-${info.trainId}`,
        label: branchName === 'yeonchuk' ? '트램 연축지선' : '트램 진잠지선',
        ...info,
      })
    }
  }

  return (
    <>
      {trains.map((t) => (
        <Marker key={t.key} position={t.position} icon={tramTrainIcon} interactive pane="subwayTrainPane">
          <Popup>
            {t.label}
            <br />
            다음 역: {t.nextStationName}
            <br />
            속도: 약 {t.speedKmh}km/h (배차표 기반 추정)
          </Popup>
        </Marker>
      ))}
    </>
  )
}

// ==========================================
// 버스 운행 시뮬레이션 (선택한 노선 1개만 - 173개 노선 전부 동시에
// 띄우면 너무 많아서, 버스 패널에서 고른 노선만 움직이게 함)
//
// bus_route_lines.geojson(노선 선형)/bus_route_stops.json(정류소 순서)은
// 이미 로드돼있는 걸 재사용하고, bus_route_line_shape.json(이 두 파일을
// 정류소ID 기준으로 이어주는 인덱스+소요시간 배분만 담은 작은 파일)만
// 추가로 받아온다. 노선 하나는 "기점→종점→기점" 왕복 전체가 한 선형/
// 정류소목록으로 돼있어서(같은 이름 정류소가 왕복 양쪽에 다 나올 수
// 있어 stopId로 구분) 트램 본선 루프와 같은 방식(영구 순환)으로 돈다.
// ==========================================

const busTrainIcon = L.divIcon({
  className: 'traffic-car-container',
  html: '<div class="traffic-car">🚌</div>',
  iconSize: [20, 20],
  iconAnchor: [10, 10],
})

const BUS_DWELL_MIN = 0.3

// "600"/"2230" 같은 HHMM 숫자문자열(공식 API 원본 포맷)을 분으로 변환
function parseBusClockMin(raw) {
  const s = String(raw).padStart(4, '0')
  return Number(s.slice(0, 2)) * 60 + Number(s.slice(2))
}

function getBusHeadwayMin(route, day) {
  if (day === '토') return route.intervalMinSat
  if (day === '일') return route.intervalMinSun
  return route.intervalMin
}

// 지하철/트램의 interpolateAlongStations와 같은 구조지만, 정류소를
// 이름이 아니라 stopId로 구분(왕복이라 같은 이름이 양쪽에 다 나올 수 있음).
// shape.stopIndex/stopOffsetMin은 정류소 ID가 아니라 "몇 번째 정류소인지"
// (배열 위치)로 나란히 저장돼 있음 - build_bus_line_shape.cjs 설명 참고
// (왕복 중 같은 정류소를 두 번 지나는 구간이 있어서 ID로는 구분이 안 됨).
function getBusPosition(lineCoords, shape, elapsedMin) {
  const { stopIndex, stopOffsetMin, stopIds } = shape

  for (let i = 0; i < stopOffsetMin.length - 1; i++) {
    const offsetA = stopOffsetMin[i]
    const offsetB = stopOffsetMin[i + 1]
    if (elapsedMin < offsetA || elapsedMin > offsetB) continue

    const span = offsetB - offsetA
    const dwell = Math.min(BUS_DWELL_MIN, span * 0.4)
    const tInSegment = elapsedMin - offsetA
    const fromStopId = stopIds[i]
    const toStopId = stopIds[i + 1]

    if (tInSegment < dwell) {
      const [lng, lat] = lineCoords[stopIndex[i]]
      return { position: [lat, lng], fromStopId, toStopId, estSpeedKmh: 0 }
    }

    const travelSpan = span - dwell
    const frac = travelSpan > 0 ? (tInSegment - dwell) / travelSpan : 1
    const idxA = stopIndex[i]
    const idxB = stopIndex[i + 1]
    const lo = Math.min(idxA, idxB)
    const hi = Math.max(idxA, idxB)
    let segment = lineCoords.slice(lo, hi + 1)
    if (idxA > idxB) segment = [...segment].reverse()

    const distM = pathLengthMeters(segment)
    // 배차표상 역간 소요시간으로 역산한 추정 속도 - 아래 resolveBusSpeed가
    // route_segment_speed.json(포털 실측치)을 우선 쓰고, 그 구간/시간대
    // 데이터가 없을 때만 이 추정치로 대체함
    const estSpeedKmh = travelSpan > 0 ? Math.round((distM / 1000 / (travelSpan / 60)) * 10) / 10 : 0

    return { position: pointAtDistanceAlong(segment, distM * frac), fromStopId, toStopId, estSpeedKmh }
  }
  return null
}

// route_stop_ridership.json/route_segment_speed.json 둘 다 평일/토/일
// 3단계로만 쪼개놨음(14일 원본이 그 이상 세분화하기엔 요일당 샘플이
// 너무 적어서) - dayToHeadwayType('평일'/'토요일'/'휴일')과 이름만 다름
function dayToSpeedDayType(day) {
  if (day === '토') return '토'
  if (day === '일') return '일'
  return '평일'
}

// route_segment_speed.json(대전교통포털 실측 15분 단위 구간속도, 요일구분별)을
// 먼저 찾아보고, 그 노선/구간/요일/시간대 데이터가 없으면 배차표 기반
// 추정치로 대체
function resolveBusSpeed(routeId, info, routeSegmentSpeed, day, timeLabel) {
  const dayType = dayToSpeedDayType(day)
  const real =
    routeSegmentSpeed?.routes?.[routeId]?.segments?.[`${info.fromStopId}>${info.toStopId}`]?.[dayType]?.[timeLabel]
  if (real != null) return { speedKmh: real, isReal: true }
  return { speedKmh: info.estSpeedKmh, isReal: false }
}

// 트램 본선 루프와 같은 영구 순환 모델: 첫차 시각에 1대만 출발, 이후
// 배차간격만큼씩 순서대로 출발해서 막차 시각까지 계속 왕복(기점→종점→
// 기점이 이미 한 선형 안에 다 들어있어서 그대로 한 바퀴 = totalMin).
function getCirculatingBuses(lineCoords, shape, effectiveClock, firstBusMin, lastBusMin, headwayMin) {
  if (effectiveClock < firstBusMin || effectiveClock > lastBusMin) return []

  const period = shape.totalMin
  const numBuses = Math.max(1, Math.round(period / headwayMin))
  const spacing = period / numBuses
  const positions = []

  for (let k = 0; k < numBuses; k++) {
    const entryTime = firstBusMin + k * spacing
    if (effectiveClock < entryTime) continue
    const cycleElapsed = (effectiveClock - entryTime) % period
    const position = getBusPosition(lineCoords, shape, cycleElapsed)
    // trainId(출발 순번)를 같이 넘겨서 운행 중인 버스 대수가 바뀔 때도
    // React key가 "몇 번째 버스"가 아니라 "어느 버스"로 고정되게 함
    if (position) positions.push({ ...position, trainId: k })
  }
  return positions
}

function getBusPositionsForRoute(routeLine, route, shape, day, clockMin) {
  if (!routeLine || !route || !shape) return []

  const headwayMin = getBusHeadwayMin(route, day)
  if (!headwayMin) return [] // 그 요일엔 운행 없음(예: 주말 운행 없는 광역노선)

  const firstBusMin = parseBusClockMin(route.firstBus)
  const lastBusMin = parseBusClockMin(route.lastBus)
  const effectiveClock = clockMin < firstBusMin ? clockMin + 1440 : clockMin

  return getCirculatingBuses(
    routeLine.geometry.coordinates,
    shape,
    effectiveClock,
    firstBusMin,
    lastBusMin,
    headwayMin
  )
}

function BusSimulation({ routeLine, route, shape, day, clockMin, visible, routeStops, routeSegmentSpeed }) {
  if (!visible) return null

  const infos = getBusPositionsForRoute(routeLine, route, shape, day, clockMin)
  const timeLabel = timeSlotLabel(clockMin)
  const stopNameById = new Map((routeStops || []).map((s) => [s.stopId, s.name]))

  return (
    <>
      {infos.map((info) => {
        const { speedKmh, isReal } = resolveBusSpeed(route.routeId, info, routeSegmentSpeed, day, timeLabel)
        return (
          <Marker key={`bus-${info.trainId}`} position={info.position} icon={busTrainIcon} interactive pane="subwayTrainPane">
            <Popup>
              {route.routeNo}번 버스
              <br />
              다음 정류장: {stopNameById.get(info.toStopId) || info.toStopId}
              <br />
              속도: 약 {speedKmh}km/h ({isReal ? '실측' : '배차표 기반 추정'})
            </Popup>
          </Marker>
        )
      })}
    </>
  )
}

// 전체 노선(141개) 동시 운행 - 노선마다 배차간격이 다 달라서 몇 대가
// 뜰진 미리 알 수 없음(배차 짧은 노선은 많이, 긴 노선은 적게).
function AllBusSimulation({ routeLines, routeList, lineShapeMap, day, clockMin, visible, routeStops, routeSegmentSpeed }) {
  if (!visible || !routeLines || !lineShapeMap) return null

  const lineById = new Map(routeLines.features.map((f) => [f.properties.routeId, f]))
  const routeById = new Map(routeList.map((r) => [r.routeId, r]))
  const timeLabel = timeSlotLabel(clockMin)

  const buses = []
  for (const routeId of Object.keys(lineShapeMap)) {
    const route = routeById.get(routeId)
    const infos = getBusPositionsForRoute(lineById.get(routeId), route, lineShapeMap[routeId], day, clockMin)
    const stopNameById = new Map((routeStops?.[routeId] || []).map((s) => [s.stopId, s.name]))
    infos.forEach((info) => {
      const { speedKmh, isReal } = resolveBusSpeed(routeId, info, routeSegmentSpeed, day, timeLabel)
      buses.push({
        key: `${routeId}-${info.trainId}`,
        position: info.position,
        routeNo: route?.routeNo,
        nextStopName: stopNameById.get(info.toStopId) || info.toStopId,
        speedKmh,
        isReal,
      })
    })
  }

  return (
    <>
      {buses.map((b) => (
        <Marker key={b.key} position={b.position} icon={busTrainIcon} interactive pane="subwayTrainPane">
          <Popup>
            {b.routeNo}번 버스
            <br />
            다음 정류장: {b.nextStopName}
            <br />
            속도: 약 {b.speedKmh}km/h ({b.isReal ? '실측' : '배차표 기반 추정'})
          </Popup>
        </Marker>
      ))}
    </>
  )
}

// ==========================================
// 현재 화면 신호등 개수
// ==========================================

function ZoomTracker({ onZoomChange }) {
  const map = useMap()

  const updateCount = () => {
    onZoomChange(map.getZoom())
  }

  useMapEvents({
    moveend: updateCount,
    zoomend: updateCount,
  })

  useEffect(() => {
    updateCount()
  }, [])

  return null
}

// ==========================================
// 레이어 조작 패널
// ==========================================

function MapLegend({
  layers,
  onToggle,
  onAllOn,
  onAllOff,
  zoom,
}) {
  return (
    <div className="map-legend">
      <div className="legend-header">
        <div>
          <div className="legend-title">
            지도 레이어
          </div>
          <div className="legend-subtitle">
            켜고 끌 레이어를 선택하세요
          </div>
        </div>

        <div className="layer-count">
          {Object.values(layers).filter(Boolean).length}
          /{LAYER_ITEMS.length}
        </div>
      </div>

      <div className="legend-actions">
        <button type="button" onClick={onAllOn}>
          전체 켜기
        </button>

        <button type="button" onClick={onAllOff}>
          전체 끄기
        </button>
      </div>

      <div className="legend-list">
        {LAYER_GROUPS.map((group) => (
          <div key={group} className="legend-group">
            <div className="legend-group-title">{group}</div>
            {LAYER_ITEMS.filter((item) => item.group === group).map((item) => (
              <label
                className={`legend-item ${layers[item.id] ? 'active' : 'inactive'}`}
                key={item.id}
              >
                <input
                  type="checkbox"
                  checked={Boolean(layers[item.id])}
                  onChange={() => onToggle(item.id)}
                />

                <span
                  className={`legend-symbol ${item.id === 'signals' ? 'dot-symbol' : 'line-symbol'}`}
                  style={{
                    backgroundColor: item.color,
                  }}
                />

                <span className="legend-label">
                  {item.label}
                </span>
              </label>
            ))}
          </div>
        ))}
      </div>

      <div className="legend-divider" />

      <div className="legend-info">
        <div>
          확대 레벨
          <strong>{zoom}</strong>
        </div>

        <div className="legend-note">
          건물은 확대 레벨 15부터 표시됩니다.
        </div>
      </div>
    </div>
  )
}

// ==========================================
// 버스 노선 목록 / 상세 패널
// ==========================================

function BusRoutePanel({
  open,
  onToggle,
  routeList,
  routeStops,
  selectedRouteId,
  onSelectRoute,
}) {
  if (!open) {
    return (
      <button
        type="button"
        className="bus-panel-toggle"
        onClick={onToggle}
      >
        🚌 버스 노선
      </button>
    )
  }

  const selectedRoute = routeList.find(
    (route) => route.routeId === selectedRouteId
  )

  const selectedStops = selectedRouteId
    ? routeStops[selectedRouteId] || []
    : []

  return (
    <div className="bus-panel">
      <div className="bus-panel-header">
        <div className="bus-panel-title">
          {selectedRoute ? `${selectedRoute.routeNo}번` : '버스 노선 목록'}
        </div>

        <button
          type="button"
          className="bus-panel-close"
          onClick={onToggle}
        >
          ✕
        </button>
      </div>

      {selectedRoute ? (
        <>
          <button
            type="button"
            className="bus-detail-back"
            onClick={() => onSelectRoute(null)}
          >
            ← 목록으로
          </button>

          <div className="bus-detail-stats">
            <div className="bus-detail-stat">
              <div className="bus-detail-stat-label">정류소</div>
              <div className="bus-detail-stat-value">{selectedRoute.busStopCount}개</div>
            </div>
            <div className="bus-detail-stat">
              <div className="bus-detail-stat-label">운행거리</div>
              <div className="bus-detail-stat-value">{selectedRoute.runDistKm ?? '?'}km</div>
            </div>
            <div className="bus-detail-stat">
              <div className="bus-detail-stat-label">편도 소요</div>
              <div className="bus-detail-stat-value">{selectedRoute.runTimeMin ?? '?'}분</div>
            </div>
            <div className="bus-detail-stat">
              <div className="bus-detail-stat-label">운행시간</div>
              <div className="bus-detail-stat-value">
                {selectedRoute.firstBus || '?'}–{selectedRoute.lastBus || '?'}
              </div>
            </div>
            <div className="bus-detail-stat bus-detail-stat-wide">
              <div className="bus-detail-stat-label">배차간격</div>
              <div className="bus-detail-stat-value">
                평일 {selectedRoute.intervalMin ?? '?'}분 · 주말{' '}
                {selectedRoute.intervalMinSat == null && selectedRoute.intervalMinSun == null
                  ? '운행 없음'
                  : `${selectedRoute.intervalMinSat ?? '?'}/${selectedRoute.intervalMinSun ?? '?'}분`}
              </div>
            </div>
          </div>

          <ol className="bus-stop-list">
            {selectedStops.map((stop, index) => (
              <li className="bus-stop-row" key={`${stop.stopId}-${index}`}>
                <span className="bus-stop-seq">{index + 1}</span>
                <span>{stop.name || '(이름 없음)'}</span>
              </li>
            ))}
          </ol>
        </>
      ) : (
        <div className="bus-route-list">
          {routeList.map((route) => (
            <div
              className="bus-route-item"
              key={route.routeId}
              onClick={() => onSelectRoute(route.routeId)}
            >
              <span className="bus-route-no">{route.routeNo}번</span>
              <span className="bus-route-meta">
                정류소 {route.busStopCount}개
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

// ==========================================
// 선택한 버스 노선으로 지도 이동
// ==========================================

function FitBoundsOnRouteSelect({ routeId, routeLines }) {
  const map = useMap()

  useEffect(() => {
    if (!routeId || !routeLines) return

    const feature = routeLines.features.find(
      (f) => f.properties?.routeId === routeId
    )

    if (!feature) return

    const latLngs = feature.geometry.coordinates.map(
      ([lng, lat]) => [lat, lng]
    )

    map.fitBounds(latLngs, { padding: [40, 40] })
  }, [routeId, routeLines, map])

  return null
}

function getSelectedRouteLine(routeLines, routeId) {
  if (!routeLines || !routeId) return null

  return (
    routeLines.features.find(
      (f) => f.properties?.routeId === routeId
    ) || null
  )
}

// 노선을 선택해서 자세히 볼 때(지도 확대 포함) 정류소마다 이름을 보여준다.
// 왕복 노선이라 같은 정류소를 두 번 지나기도 해서 stopId만으로는 key가
// 겹치니 배열 위치(index)까지 같이 써서 구분.
function SelectedRouteStopLabels({ stops, zoom }) {
  if (!stops || zoom < 13) return null

  return (
    <>
      {stops.map((stop, index) => (
        <CircleMarker
          key={`${stop.stopId}-${index}`}
          center={[stop.lat, stop.lng]}
          radius={4}
          color="#1e293b"
          weight={1}
          fillColor="#ffffff"
          fillOpacity={1}
        >
          <Tooltip permanent direction="top" className="subway-station-label">
            {stop.name}
          </Tooltip>
        </CircleMarker>
      ))}
    </>
  )
}

// ==========================================
// 보조 GeoJSON 레이어 로딩 훅
// ==========================================
//
// 실패해도 throw하지 않고 콘솔 경고만 남긴다 - 기본 지도 표시를 막으면 안 됨.

function useOptionalGeoJSON(url, label, setData) {
  useEffect(() => {
    let cancelled = false

    fetch(url)
      .then((response) => {
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`)
        }
        return response.json()
      })
      .then((json) => {
        if (!cancelled) setData(json)
      })
      .catch((err) => {
        console.warn(`${label} 레이어 로딩 실패:`, err)
      })

    return () => {
      cancelled = true
    }
  }, [url, label, setData])
}

// ==========================================
// 메인 지도
// ==========================================

export default function TransitMap() {
  const [mapData, setMapData] = useState(null)
  const [signalData, setSignalData] = useState(null)
  const [trafficLinkData, setTrafficLinkData] = useState(null)
  const [officialBusStops, setOfficialBusStops] = useState(null)
  const [busRouteLines, setBusRouteLines] = useState(null)
  const [busRouteListRaw, setBusRouteListRaw] = useState(null)
  const [populationData, setPopulationData] = useState(null)
  const [stopCentrality, setStopCentrality] = useState(null)
  const [subwayStationsOfficial, setSubwayStationsOfficial] = useState(null)
  const [subwayRouteOfficial, setSubwayRouteOfficial] = useState(null)
  const [tramStationsOfficial, setTramStationsOfficial] = useState(null)
  const [hospitals, setHospitals] = useState(null)
  const [pharmacies, setPharmacies] = useState(null)
  const [welfareFacilities, setWelfareFacilities] = useState(null)
  const [welfareCenters, setWelfareCenters] = useState(null)
  const [schools, setSchools] = useState(null)
  const [markets, setMarkets] = useState(null)
  const [governmentOffices, setGovernmentOffices] = useState(null)
  const [buswayOfficial, setBuswayOfficial] = useState(null)
  const [buildingsOfficial, setBuildingsOfficial] = useState(null)
  const [subwayDay, setSubwayDay] = useState('월')
  const [subwayClockMin, setSubwayClockMin] = useState(8 * 60)
  const [subwayLineShape, setSubwayLineShape] = useState(null)
  const [tramLineShape, setTramLineShape] = useState(null)
  const [busLineShape, setBusLineShape] = useState(null)
  const [subwaySpeed, setSubwaySpeed] = useState(60)
  const [subwayStartTime, setSubwayStartTime] = useState('08:00')
  const [subwayRunning, setSubwayRunning] = useState(false)
  const [busRouteStops, setBusRouteStops] = useState({})
  const [routeSegmentSpeed, setRouteSegmentSpeed] = useState(null)
  const [busPanelOpen, setBusPanelOpen] = useState(false)
  const [selectedRouteId, setSelectedRouteId] = useState(null)

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [zoom, setZoom] = useState(12)

  const [layers, setLayers] = useState(INITIAL_LAYER_STATE)

  // ========================================
  // 레이어 제어
  // ========================================

  const toggleLayer = (id) => {
    setLayers((previous) => ({
      ...previous,
      [id]: !previous[id],
    }))
  }

  const turnAllLayersOn = () => {
    setLayers(
      Object.fromEntries(
        LAYER_ITEMS.map((item) => [item.id, true])
      )
    )
  }

  const turnAllLayersOff = () => {
    setLayers(
      Object.fromEntries(
        LAYER_ITEMS.map((item) => [item.id, false])
      )
    )
  }

  // ========================================
  // 지도 데이터 및 공식 신호등 데이터 로딩
  // ========================================

  useEffect(() => {
    let cancelled = false

    async function loadData() {
      try {
        setLoading(true)
        setError('')

        const [mapResponse, signalResponse] =
          await Promise.all([
            fetch(MAP_DATA_URL),
            fetch(OFFICIAL_SIGNAL_URL),
          ])

        if (!mapResponse.ok) {
          throw new Error(
            `기존 지도 데이터 오류: HTTP ${mapResponse.status}`
          )
        }

        if (!signalResponse.ok) {
          throw new Error(
            `공식 신호등 데이터 오류: HTTP ${signalResponse.status}`
          )
        }

        const [mapJson, signalJson] =
          await Promise.all([
            mapResponse.json(),
            signalResponse.json(),
          ])

        if (
          !mapJson.features ||
          !signalJson.features
        ) {
          throw new Error(
            'GeoJSON 파일 형식이 올바르지 않습니다.'
          )
        }

        if (!cancelled) {
          setMapData(mapJson)
          setSignalData(signalJson)
          setLoading(false)
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message)
          setLoading(false)
        }
      }
    }

    loadData()

    return () => {
      cancelled = true
    }
  }, [])

  // ========================================
  // 보조 레이어 로딩 (실패해도 기본 지도는 계속 표시)
  // ========================================

  useOptionalGeoJSON(TRAFFIC_LINK_URL, '소통정보', setTrafficLinkData)
  useOptionalGeoJSON(BUS_STOPS_URL, '공식 버스정류소', setOfficialBusStops)
  useOptionalGeoJSON(BUS_ROUTE_LINES_URL, '버스 노선', setBusRouteLines)
  useOptionalGeoJSON(BUS_ROUTE_LIST_URL, '버스 노선 목록', setBusRouteListRaw)
  useOptionalGeoJSON(BUS_ROUTE_STOPS_URL, '버스 노선별 정류소', setBusRouteStops)
  useOptionalGeoJSON(ROUTE_SEGMENT_SPEED_URL, '노선 구간 실측 속도', setRouteSegmentSpeed)
  useOptionalGeoJSON(POPULATION_URL, '고령인구 분포', setPopulationData)
  useOptionalGeoJSON(STOP_CENTRALITY_URL, '정류장 중심성', setStopCentrality)
  useOptionalGeoJSON(SUBWAY_STATIONS_URL, '지하철역(공식)', setSubwayStationsOfficial)
  useOptionalGeoJSON(SUBWAY_ROUTE_URL, '지하철 노선(공식)', setSubwayRouteOfficial)
  useOptionalGeoJSON(TRAM_STATIONS_URL, '트램 정거장(계획)', setTramStationsOfficial)
  useOptionalGeoJSON(HOSPITALS_URL, '병원·의원(공식)', setHospitals)
  useOptionalGeoJSON(PHARMACIES_URL, '약국(공식)', setPharmacies)
  useOptionalGeoJSON(WELFARE_FACILITIES_URL, '장애인 편의시설(공식)', setWelfareFacilities)
  useOptionalGeoJSON(WELFARE_CENTERS_URL, '복지시설(공식)', setWelfareCenters)
  useOptionalGeoJSON(SCHOOLS_URL, '학교', setSchools)
  useOptionalGeoJSON(MARKETS_URL, '전통시장', setMarkets)
  useOptionalGeoJSON(GOVERNMENT_OFFICES_URL, '행정기관', setGovernmentOffices)
  useOptionalGeoJSON(BUSWAY_OFFICIAL_URL, '버스전용도로(공식 구간)', setBuswayOfficial)
  useOptionalGeoJSON(BUILDINGS_URL, '건물(공식)', setBuildingsOfficial)
  useOptionalGeoJSON(SUBWAY_LINE_SHAPE_URL, '지하철 선형', setSubwayLineShape)
  useOptionalGeoJSON(TRAM_LINE_SHAPE_URL, '트램 선형', setTramLineShape)
  useOptionalGeoJSON(BUS_LINE_SHAPE_URL, '버스 노선 선형 인덱스', setBusLineShape)

  // 지하철/트램/버스 공용 시뮬레이션 시계 - speed=1이면 실제 시간과
  // 똑같이(1분/분), speed=240이면 240배 빠르게. 100ms마다 (speed/600)분씩 전진.
  useEffect(() => {
    const anyTrainLayer =
      layers.subwayTrains || layers.tramTrains || layers.busTrains || layers.busTrainsAll
    if (!anyTrainLayer || !subwayRunning) {
      return undefined
    }

    const minutesPerTick = subwaySpeed / 600

    const timer = setInterval(() => {
      setSubwayClockMin((m) => (m + minutesPerTick) % 1440)
    }, 100)

    return () => clearInterval(timer)
  }, [layers.subwayTrains, layers.tramTrains, layers.busTrains, layers.busTrainsAll, subwayRunning, subwaySpeed])

  // 스페이스바로 재생/정지 토글 - 입력창에 타이핑 중일 땐 막음(스크롤도 막아야
  // 페이지가 같이 안 움직임)
  useEffect(() => {
    const anyTrainLayer =
      layers.subwayTrains || layers.tramTrains || layers.busTrains || layers.busTrainsAll
    if (!anyTrainLayer) return undefined

    function onKeyDown(e) {
      if (e.code !== 'Space') return
      const tag = e.target?.tagName
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || e.target?.isContentEditable) return
      // 캡처 단계 + stopPropagation: leaflet이 지도에 포커스가 있을 때
      // 스페이스바를 자체 확대 단축키로 먼저 가로채는 걸 막음
      e.preventDefault()
      e.stopPropagation()
      setSubwayRunning((r) => !r)
    }

    window.addEventListener('keydown', onKeyDown, true)
    return () => window.removeEventListener('keydown', onKeyDown, true)
  }, [layers.subwayTrains, layers.tramTrains, layers.busTrains, layers.busTrainsAll])

  // ========================================
  // 기존 OSM + 공식 신호등 통합
  // ========================================

  const combinedSignals = useMemo(() => {
    if (!mapData || !signalData) {
      return {
        type: 'FeatureCollection',
        features: [],
      }
    }

    return combineSignalData(
      mapData,
      signalData
    )
  }, [mapData, signalData])

  const busRouteList = busRouteListRaw?.routes || []

  // ========================================
  // 메인 화면
  // ========================================

  return (
    <div className="transit-map-wrapper">

      <style>{`
        .transit-map-wrapper {
          --panel-bg: rgba(18, 22, 30, 0.92);
          --panel-border: rgba(255, 255, 255, 0.09);
          --text-primary: #eef1f5;
          --text-secondary: #9aa4b5;
          --text-muted: #6b7686;
          --accent: #3987e5;
          --accent-soft: rgba(57, 135, 229, 0.16);
          --good: #2bb673;
          --critical: #e4685f;
          --divider: rgba(255, 255, 255, 0.1);

          width: 100%;
          height: 100%;
          min-height: 600px;
          position: relative;
          background: #0d1117;
          overflow: hidden;
          font-family: 'IBM Plex Sans KR', system-ui, -apple-system, sans-serif;
        }

        .transit-map {
          width: 100%;
          height: 100%;
          min-height: 600px;
          background: #dce3e8;
        }

        .map-status,
        .map-legend,
        .bus-panel-toggle,
        .bus-panel {
          background: var(--panel-bg);
          border: 1px solid var(--panel-border);
          color: var(--text-primary);
          backdrop-filter: blur(10px);
          box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
        }

        .app-navbar {
          position: absolute;
          z-index: 1400;
          top: 0;
          left: 0;
          right: 0;
          height: 52px;
          display: flex;
          align-items: center;
          gap: 10px;
          padding: 0 18px;
          background: rgba(10, 13, 19, 0.92);
          backdrop-filter: blur(10px);
          border-bottom: 1px solid var(--divider);
          font-weight: 700;
          font-size: 15px;
          letter-spacing: 0.01em;
        }

        .app-navbar-mark {
          width: 24px;
          height: 24px;
          border-radius: 7px;
          background: var(--accent);
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
        }

        .map-status {
          position: absolute;
          z-index: 1200;
          top: 66px;
          left: 60px;
          padding: 11px 15px;
          border-radius: 10px;
          font-size: 12px;
          line-height: 1.7;
          pointer-events: none;
        }

        .map-status strong {
          color: var(--good);
          font-weight: 600;
          letter-spacing: 0.02em;
        }

        .map-legend {
          position: absolute;
          z-index: 1200;
          right: 14px;
          bottom: 25px;
          width: 224px;
          max-height: calc(100% - 50px);
          display: flex;
          flex-direction: column;
          padding: 15px;
          border-radius: 12px;
          font-size: 12px;
          pointer-events: auto;
          overflow: hidden;
        }

        .leaflet-top.leaflet-left {
          z-index: 1300;
          top: 62px;
        }

        /* 버스/지하철/트램 클릭 팝업(기본 z-index 700)이 범례·버스패널
           (z-index 1200)보다 아래라 그 밑에 깔린 차량을 클릭하면 팝업이
           패널에 가려 안 보였음 - 더 위로 올림 */
        .leaflet-popup-pane {
          z-index: 1300;
        }

        .bus-panel-toggle {
          position: absolute;
          z-index: 1200;
          left: 14px;
          bottom: 25px;
          padding: 10px 15px;
          border-radius: 10px;
          font-size: 13px;
          font-weight: 600;
          cursor: pointer;
          transition: border-color 0.15s ease, background 0.15s ease;
        }

        .bus-panel-toggle:hover {
          background: rgba(28, 33, 43, 0.96);
          border-color: var(--accent);
        }

        .bus-panel {
          position: absolute;
          z-index: 1200;
          left: 56px;
          bottom: 25px;
          width: 280px;
          max-height: calc(100% - 50px);
          display: flex;
          flex-direction: column;
          padding: 15px;
          border-radius: 12px;
          font-size: 12px;
          overflow: hidden;
        }

        .bus-panel-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          flex-shrink: 0;
          margin-bottom: 10px;
        }

        .bus-panel-title {
          font-size: 14px;
          font-weight: 600;
          color: var(--text-primary);
        }

        .bus-panel-close {
          background: none;
          border: none;
          color: var(--text-secondary);
          font-size: 16px;
          cursor: pointer;
        }

        .bus-route-list {
          overflow-y: auto;
          min-height: 0;
        }

        .bus-route-item {
          display: flex;
          justify-content: space-between;
          padding: 7px 8px;
          border-radius: 6px;
          cursor: pointer;
          margin: 2px 0;
        }

        .bus-route-item:hover {
          background: rgba(255, 255, 255, 0.06);
        }

        .bus-route-no {
          font-family: 'IBM Plex Mono', monospace;
          font-weight: 600;
          color: var(--accent);
        }

        .bus-route-meta {
          color: var(--text-secondary);
          font-size: 11px;
        }

        .bus-detail-back {
          flex-shrink: 0;
          align-self: flex-start;
          background: rgba(255, 255, 255, 0.06);
          border: 1px solid var(--panel-border);
          color: var(--text-primary);
          border-radius: 6px;
          padding: 5px 10px;
          font-size: 11px;
          cursor: pointer;
          margin-bottom: 10px;
        }

        .bus-detail-stats {
          flex-shrink: 0;
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 10px 14px;
          margin-bottom: 12px;
          padding-bottom: 12px;
          border-bottom: 1px solid var(--divider);
        }

        .bus-detail-stat-wide {
          grid-column: 1 / -1;
        }

        .bus-detail-stat-label {
          font-size: 10px;
          color: var(--text-muted);
        }

        .bus-detail-stat-value {
          font-size: 13px;
          color: var(--text-primary);
          margin-top: 2px;
          font-variant-numeric: tabular-nums;
        }

        .bus-stop-list {
          overflow-y: auto;
          min-height: 0;
          list-style: none;
          margin: 0;
          padding: 0;
        }

        .bus-stop-row {
          display: flex;
          gap: 8px;
          padding: 4px 2px;
          border-bottom: 1px solid var(--divider);
        }

        .bus-stop-seq {
          color: var(--text-muted);
          width: 20px;
          flex-shrink: 0;
          text-align: right;
          font-variant-numeric: tabular-nums;
        }

        .legend-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          flex-shrink: 0;
          margin-bottom: 12px;
        }

        .legend-title {
          font-size: 14px;
          font-weight: 600;
          color: var(--text-primary);
        }

        .legend-subtitle {
          margin-top: 3px;
          color: var(--text-muted);
          font-size: 10px;
        }

        .layer-count {
          color: var(--good);
          font-size: 12px;
          font-weight: 600;
          font-variant-numeric: tabular-nums;
        }

        .legend-actions {
          display: flex;
          gap: 6px;
          margin-bottom: 10px;
          flex-shrink: 0;
        }

        .legend-actions button {
          flex: 1;
          padding: 7px 4px;
          border: 1px solid var(--panel-border);
          border-radius: 6px;
          background: rgba(255, 255, 255, 0.05);
          color: var(--text-primary);
          font-size: 11px;
          cursor: pointer;
          transition: border-color 0.15s ease, background 0.15s ease;
        }

        .legend-actions button:hover {
          background: rgba(255, 255, 255, 0.09);
          border-color: var(--accent);
        }

        .day-select {
          display: flex;
          gap: 3px;
          margin: 4px 0;
          pointer-events: auto;
        }

        .day-select button {
          padding: 2px 6px;
          border: 1px solid var(--panel-border);
          border-radius: 5px;
          background: rgba(255, 255, 255, 0.05);
          color: var(--text-secondary);
          font-size: 10px;
          cursor: pointer;
        }

        .day-select button.active {
          background: var(--accent);
          border-color: var(--accent);
          color: #0b0f14;
          font-weight: 600;
        }

        .subway-sim-controls {
          display: flex;
          align-items: center;
          gap: 5px;
          margin: 4px 0;
          font-size: 11px;
          pointer-events: auto;
        }

        .subway-sim-controls input[type='time'] {
          font-size: 11px;
          padding: 1px 4px;
          background: rgba(255, 255, 255, 0.05);
          color: var(--text-primary);
          border: 1px solid var(--panel-border);
          border-radius: 5px;
          font-family: 'IBM Plex Mono', monospace;
        }

        .subway-sim-controls input[type='range'] {
          width: 90px;
          accent-color: var(--accent);
        }

        .subway-sim-toggle {
          padding: 3px 8px;
          border: 1px solid var(--panel-border);
          border-radius: 5px;
          background: rgba(255, 255, 255, 0.05);
          color: var(--good);
          font-size: 11px;
          cursor: pointer;
        }

        .subway-sim-toggle:hover {
          background: rgba(255, 255, 255, 0.09);
          border-color: var(--accent);
        }

        .legend-list {
          overflow-y: auto;
          min-height: 0;
          padding-right: 3px;
        }

        .legend-list::-webkit-scrollbar {
          width: 5px;
        }

        .legend-list::-webkit-scrollbar-thumb {
          background: var(--panel-border);
          border-radius: 5px;
        }

        .legend-group + .legend-group {
          margin-top: 10px;
          padding-top: 10px;
          border-top: 1px solid var(--divider);
        }

        .legend-group-title {
          font-size: 10px;
          font-weight: 600;
          letter-spacing: 0.04em;
          color: var(--text-muted);
          text-transform: uppercase;
          margin-bottom: 4px;
        }

        .legend-item {
          display: flex;
          align-items: center;
          gap: 9px;
          min-height: 30px;
          margin: 2px 0;
          padding: 3px 5px;
          border-radius: 6px;
          cursor: pointer;
          user-select: none;
        }

        .legend-item:hover {
          background: rgba(255, 255, 255, 0.06);
        }

        .legend-item input {
          width: 14px;
          height: 14px;
          margin: 0;
          accent-color: var(--accent);
          cursor: pointer;
          flex-shrink: 0;
        }

        .legend-item.inactive {
          color: var(--text-muted);
        }

        .legend-symbol {
          display: inline-block;
          flex-shrink: 0;
        }

        .line-symbol {
          width: 22px;
          height: 4px;
          border-radius: 4px;
        }

        .dot-symbol {
          width: 11px;
          height: 11px;
          border-radius: 50%;
          border: 1px solid white;
          margin-left: 5px;
          margin-right: 6px;
        }

        .legend-label {
          flex: 1;
        }

        .legend-divider {
          height: 1px;
          flex-shrink: 0;
          background: var(--divider);
          margin: 10px 0;
        }

        .legend-info {
          flex-shrink: 0;
          color: var(--text-secondary);
          font-size: 10px;
          line-height: 1.8;
        }

        .legend-info > div:not(.legend-note) {
          display: flex;
          justify-content: space-between;
          gap: 8px;
        }

        .legend-info strong {
          color: var(--critical);
          font-variant-numeric: tabular-nums;
          font-family: 'IBM Plex Mono', monospace;
        }

        .legend-note {
          margin-top: 6px;
          padding-top: 6px;
          border-top: 1px solid var(--divider);
          color: var(--text-muted);
          font-size: 10px;
        }

        .traffic-car-container {
          background: transparent;
          border: none;
        }

        .traffic-car {
          font-size: 16px;
          line-height: 20px;
          filter: drop-shadow(
            0 1px 2px rgba(0,0,0,0.7)
          );
        }

        .tram-route-line {
          filter: drop-shadow(0 0 2px rgba(0, 80, 70, 0.9));
        }

        .map-error {
          position: absolute;
          z-index: 1500;
          top: 15px;
          left: 15px;
          right: 15px;
          padding: 20px;
          border-radius: 10px;
          color: #fecaca;
          background: #3a1214;
          border: 1px solid rgba(228, 104, 95, 0.4);
          font-size: 14px;
        }

        .leaflet-container {
          font-family: 'IBM Plex Sans KR', system-ui, sans-serif;
        }

        /* leaflet 기본 컨트롤(줌, 레이어)도 같은 다크 테마로 맞춤 */
        .leaflet-bar,
        .leaflet-control-layers {
          background: var(--panel-bg) !important;
          border: 1px solid var(--panel-border) !important;
          backdrop-filter: blur(10px);
          box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35) !important;
        }

        .leaflet-bar a {
          background: transparent !important;
          color: var(--text-primary) !important;
          border-bottom: 1px solid var(--panel-border) !important;
        }

        .leaflet-bar a:hover {
          background: rgba(255, 255, 255, 0.08) !important;
        }

        .leaflet-control-layers-toggle {
          filter: invert(1) brightness(1.6);
        }

        .leaflet-control-layers-expanded {
          color: var(--text-primary);
          font-size: 12px;
          padding: 10px 12px;
        }

        .leaflet-control-layers-selector {
          accent-color: var(--accent);
        }

        .leaflet-control-attribution {
          background: rgba(18, 22, 30, 0.75) !important;
          color: var(--text-muted) !important;
        }

        .leaflet-control-attribution a {
          color: var(--text-secondary) !important;
        }

        @media (max-width: 600px) {
          .map-legend {
            width: 190px;
            right: 8px;
            bottom: 8px;
            max-height: 65%;
            padding: 10px;
          }

          .map-status {
            top: 60px;
            left: 50px;
            font-size: 10px;
          }

          .bus-panel {
            width: 190px;
            left: 8px;
            bottom: 8px;
            max-height: 65%;
            padding: 10px;
          }

          .bus-panel-toggle {
            left: 8px;
            bottom: 8px;
          }
        }
      `}</style>

      <div className="app-navbar">
        <div className="app-navbar-mark" aria-hidden="true">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none">
            <path d="M4 17h16M6 17V9a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v8M8 21v-2M16 21v-2" stroke="#0b0f14" strokeWidth="2" strokeLinecap="round" />
          </svg>
        </div>
        대전 교통 지도
      </div>

      {loading && (
        <div className="map-status">
          <strong>불러오는 중</strong>
          <br />
          대전 교통 데이터를 가져오고 있습니다...
        </div>
      )}

      {error && (
        <div className="map-error">
          지도 데이터 로딩 실패: {error}
          <br />
          public/data 폴더의 두 GeoJSON 파일을 확인하세요.
          <br />
          {error}
        </div>
      )}

      {mapData && signalData && (
        <>
          <div className="map-status">
            <strong>대전 교통 현황</strong>
            <br />
            시뮬레이션 차량: {layers.cars ? '45대' : '숨김'}
            <br />
            확대 레벨: {zoom}
            {(layers.subwayTrains || layers.tramTrains || layers.busTrains || layers.busTrainsAll) && (
              <>
                <br />
                <div className="day-select">
                  {DAYS_OF_WEEK.map((day) => (
                    <button
                      key={day}
                      className={day === subwayDay ? 'active' : ''}
                      onClick={() => setSubwayDay(day)}
                    >
                      {day}
                    </button>
                  ))}
                </div>
                <div className="subway-sim-controls">
                  <input
                    type="time"
                    value={subwayStartTime}
                    onChange={(e) => {
                      // 시간을 바꾸면 그 시각으로 바로 이동(탐색) - 재생/정지
                      // 상태는 그대로 두고, 정지해 있던 자리에서 재생 누르면
                      // 리셋되지 않고 그 자리부터 이어서 재생되게 함
                      setSubwayStartTime(e.target.value)
                      const [h, m] = e.target.value.split(':').map(Number)
                      if (Number.isFinite(h) && Number.isFinite(m)) setSubwayClockMin(h * 60 + m)
                    }}
                  />
                  <button className="subway-sim-toggle" onClick={() => setSubwayRunning((r) => !r)}>
                    {subwayRunning ? '정지 (Space)' : '재생 (Space)'}
                  </button>
                </div>
                <div className="subway-sim-controls">
                  배속
                  <input
                    type="range"
                    min="1"
                    max="240"
                    value={subwaySpeed}
                    onChange={(e) => setSubwaySpeed(Number(e.target.value))}
                  />
                  {subwaySpeed}x
                </div>
                시각: {String(Math.floor(subwayClockMin / 60)).padStart(2, '0')}:
                {String(Math.floor(subwayClockMin) % 60).padStart(2, '0')} ({subwayDay})
              </>
            )}
          </div>

          <MapContainer
            center={MAP_CENTER}
            zoom={12}
            minZoom={10}
            maxZoom={19}
            maxBounds={MAP_BOUNDS}
            maxBoundsViscosity={0.8}
            className="transit-map"
            zoomControl={true}
            preferCanvas={true}
          >
            <ZoomTracker onZoomChange={setZoom} />

            <FitBoundsOnRouteSelect
              routeId={selectedRouteId}
              routeLines={busRouteLines}
            />

            <LayersControl position="topleft">
              <LayersControl.BaseLayer name="기본(OSM)">
                <TileLayer
                  attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                  url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                  maxZoom={19}
                />
              </LayersControl.BaseLayer>
              <LayersControl.BaseLayer checked name="밝은 테마">
                <TileLayer
                  attribution="Tiles &copy; Esri"
                  url="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"
                  maxZoom={19}
                  maxNativeZoom={13}
                />
              </LayersControl.BaseLayer>
              <LayersControl.BaseLayer name="어두운 테마">
                <TileLayer
                  attribution="Tiles &copy; Esri"
                  url="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}"
                  maxZoom={19}
                  maxNativeZoom={16}
                />
              </LayersControl.BaseLayer>
              <LayersControl.BaseLayer name="위성">
                <TileLayer
                  attribution="Tiles &copy; Esri"
                  url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
                  maxZoom={19}
                />
              </LayersControl.BaseLayer>
            </LayersControl>

            {/* 지도 레이어별 표시 순서 지정 */}

            <Pane name="populationPane" style={{ zIndex: 405 }}>
              {layers.population && populationData && (
                <GeoJSON
                  key="population-layer"
                  data={populationData}
                  style={getPopulationStyle}
                  onEachFeature={bindPopulationPopup}
                />
              )}
            </Pane>

            <Pane name="roadPane" style={{ zIndex: 410 }}>
              {layers.motorway && (
                <GeoJSON
                  key="motorway-layer"
                  data={mapData}
                  filter={(feature) =>
                    shouldDisplayRoad(feature, 'motorway')
                  }
                  style={getRoadStyle}
                />
              )}

              {layers.majorRoad && (
                <GeoJSON
                  key="major-road-layer"
                  data={mapData}
                  filter={(feature) =>
                    shouldDisplayRoad(feature, 'majorRoad')
                  }
                  style={getRoadStyle}
                />
              )}

              {layers.secondaryRoad && (
                <GeoJSON
                  key="secondary-road-layer"
                  data={mapData}
                  filter={(feature) =>
                    shouldDisplayRoad(feature, 'secondaryRoad')
                  }
                  style={getRoadStyle}
                />
              )}

              {layers.localRoad && (
                <GeoJSON
                  key="local-road-layer"
                  data={mapData}
                  filter={(feature) =>
                    shouldDisplayRoad(feature, 'localRoad')
                  }
                  style={getRoadStyle}
                />
              )}

              {layers.footway && (
                <GeoJSON
                  key="footway-layer"
                  data={mapData}
                  filter={(feature) =>
                    shouldDisplayRoad(feature, 'footway')
                  }
                  style={getRoadStyle}
                />
              )}

              {layers.cycleway && (
                <GeoJSON
                  key="cycleway-layer"
                  data={mapData}
                  filter={(feature) =>
                    shouldDisplayRoad(feature, 'cycleway')
                  }
                  style={getRoadStyle}
                />
              )}

              {layers.busway && (
                <GeoJSON
                  key="busway-layer"
                  data={mapData}
                  filter={(feature) =>
                    shouldDisplayRoad(feature, 'busway')
                  }
                  style={getRoadStyle}
                />
              )}
            </Pane>

            <Pane name="buswayOfficialPane" style={{ zIndex: 417 }}>
              {layers.busway && buswayOfficial && (
                <GeoJSON
                  key="busway-official-layer"
                  data={buswayOfficial}
                  style={getBuswayOfficialStyle}
                  onEachFeature={bindBuswayOfficialPopup}
                />
              )}
            </Pane>

            <Pane name="trafficLinkPane" style={{ zIndex: 415 }}>
              {layers.trafficLinks && trafficLinkData && (
                <GeoJSON
                  key="traffic-link-layer"
                  data={trafficLinkData}
                  style={getTrafficLinkStyle}
                  onEachFeature={bindTrafficLinkPopup}
                />
              )}
            </Pane>

            <Pane name="busRouteLinePane" style={{ zIndex: 416 }}>
              {layers.busRouteLines && busRouteLines && (
                <GeoJSON
                  key="bus-route-line-layer"
                  data={busRouteLines}
                  style={getBusRouteLineStyle}
                  onEachFeature={bindBusRouteLinePopup}
                />
              )}
            </Pane>

            <Pane name="waterPane" style={{ zIndex: 420 }}>
              {layers.waterways && (
                <GeoJSON
                  key="waterway-layer"
                  data={mapData}
                  filter={shouldDisplayWaterway}
                  style={getWaterwayStyle}
                />
              )}
            </Pane>

            <Pane name="railwayPane" style={{ zIndex: 430 }}>
              {layers.railway && (
                <GeoJSON
                  key="railway-layer"
                  data={mapData}
                  filter={shouldDisplayRailway}
                  style={getRailwayStyle}
                />
              )}
            </Pane>

            <Pane name="subwayPane" style={{ zIndex: 440 }}>
              {layers.subway && (
                <GeoJSON
                  key="subway-layer"
                  data={mapData}
                  filter={shouldDisplaySubway}
                  style={getSubwayStyle}
                />
              )}
            </Pane>

            <Pane name="subwayStationsOfficialPane" style={{ zIndex: 442 }}>
              {layers.subway && subwayStationsOfficial && subwayLineShape && (
                <GeoJSON
                  key={`subway-stations-official-layer-${zoom >= 13}`}
                  data={subwayStationsOfficial}
                  pointToLayer={createSubwayStationMarker(subwayLineShape, zoom >= 13)}
                  onEachFeature={createSubwayStationPopupBinder(
                    subwayRouteOfficial?.features?.[0]?.properties?.headway
                  )}
                />
              )}
            </Pane>

            {/* 트램은 도로보다 위에 표시 */}

            <Pane name="tramGlowPane" style={{ zIndex: 449 }}>
              {layers.tram && (
                <GeoJSON
                  key="tram-glow-layer"
                  data={mapData}
                  filter={shouldDisplayTram}
                  style={() => ({
                    color: '#075e55',
                    weight: 11,
                    opacity: 0.85,
                    lineCap: 'round',
                    lineJoin: 'round',
                  })}
                />
              )}
            </Pane>

            <Pane name="tramPane" style={{ zIndex: 450 }}>
              {layers.tram && (
                <GeoJSON
                  key="tram-main-layer"
                  data={mapData}
                  filter={shouldDisplayTram}
                  style={getTramStyle}
                />
              )}
            </Pane>

            <Pane name="tramStationsOfficialPane" style={{ zIndex: 452 }}>
              {layers.tram && tramStationsOfficial && tramLineShape && (
                <GeoJSON
                  key={`tram-stations-official-layer-${zoom >= 13}`}
                  data={tramStationsOfficial}
                  pointToLayer={createTramStationMarker(tramLineShape, zoom >= 13)}
                  onEachFeature={bindTramStationPopup}
                />
              )}
            </Pane>

            <Pane name="hospitalsPane" style={{ zIndex: 453 }}>
              {layers.hospitals && hospitals && (
                <GeoJSON
                  key="hospitals-layer"
                  data={hospitals}
                  pointToLayer={createHospitalMarker}
                  onEachFeature={bindHospitalPopup}
                />
              )}
            </Pane>

            <Pane name="pharmaciesPane" style={{ zIndex: 454 }}>
              {layers.pharmacies && pharmacies && (
                <GeoJSON
                  key="pharmacies-layer"
                  data={pharmacies}
                  pointToLayer={createPharmacyMarker}
                  onEachFeature={bindPharmacyPopup}
                />
              )}
            </Pane>

            <Pane name="welfareFacilitiesPane" style={{ zIndex: 456 }}>
              {layers.welfareFacilities && welfareFacilities && (
                <GeoJSON
                  key="welfare-facilities-layer"
                  data={welfareFacilities}
                  pointToLayer={createWelfareFacilityMarker}
                  onEachFeature={bindWelfareFacilityPopup}
                />
              )}
            </Pane>

            <Pane name="welfareCentersPane" style={{ zIndex: 457 }}>
              {layers.welfareCenters && welfareCenters && (
                <GeoJSON
                  key="welfare-centers-layer"
                  data={welfareCenters}
                  pointToLayer={createWelfareCenterMarker}
                  onEachFeature={bindWelfareCenterPopup}
                />
              )}
            </Pane>

            <Pane name="schoolsPane" style={{ zIndex: 458 }}>
              {layers.schools && schools && (
                <GeoJSON
                  key="schools-layer"
                  data={schools}
                  pointToLayer={createFacilityMarker('#818cf8')}
                  onEachFeature={bindFacilityPopup}
                />
              )}
            </Pane>

            <Pane name="marketsPane" style={{ zIndex: 459 }}>
              {layers.markets && markets && (
                <GeoJSON
                  key="markets-layer"
                  data={markets}
                  pointToLayer={createFacilityMarker('#fb923c')}
                  onEachFeature={bindFacilityPopup}
                />
              )}
            </Pane>

            <Pane name="governmentOfficesPane" style={{ zIndex: 460 }}>
              {layers.governmentOffices && governmentOffices && (
                <GeoJSON
                  key="government-offices-layer"
                  data={governmentOffices}
                  pointToLayer={createFacilityMarker('#94a3b8')}
                  onEachFeature={bindFacilityPopup}
                />
              )}
            </Pane>

            <Pane name="buildingPane" style={{ zIndex: 455 }}>
              {layers.buildings && zoom >= 15 && buildingsOfficial && (
                <GeoJSON key="building-layer" data={buildingsOfficial} style={getBuildingStyle} />
              )}
            </Pane>

            <Pane name="officialBusStopPane" style={{ zIndex: 461 }}>
              {layers.officialBusStops && officialBusStops && (
                <GeoJSON
                  key="official-bus-stop-layer"
                  data={officialBusStops}
                  pointToLayer={createOfficialBusStopMarker}
                  onEachFeature={bindOfficialBusStopPopup}
                />
              )}
            </Pane>

            <Pane name="stopCentralityPane" style={{ zIndex: 462 }}>
              {layers.stopCentrality && stopCentrality && (
                <GeoJSON
                  key="stop-centrality-layer"
                  data={stopCentrality}
                  pointToLayer={createStopCentralityMarker}
                  onEachFeature={bindStopCentralityPopup}
                />
              )}
            </Pane>

            <Pane name="stopBetweennessPane" style={{ zIndex: 463 }}>
              {layers.stopBetweenness && stopCentrality && (
                <GeoJSON
                  key="stop-betweenness-layer"
                  data={stopCentrality}
                  pointToLayer={createBetweennessMarkerFactory(
                    stopCentrality.betweennessPercentiles
                  )}
                  onEachFeature={bindStopCentralityPopup}
                />
              )}
            </Pane>

            <Pane name="signalPane" style={{ zIndex: 650 }}>
              {layers.signals && (
                <GeoJSON
                  key="combined-traffic-signals"
                  data={combinedSignals}
                  pointToLayer={createSignalMarker}
                />
              )}
            </Pane>

            <Pane name="selectedRoutePane" style={{ zIndex: 660 }}>
              {getSelectedRouteLine(busRouteLines, selectedRouteId) && (
                <GeoJSON
                  key={`selected-route-${selectedRouteId}`}
                  data={getSelectedRouteLine(busRouteLines, selectedRouteId)}
                  style={() => ({
                    color: '#ffffff',
                    weight: 5,
                    opacity: 1,
                    lineCap: 'round',
                    lineJoin: 'round',
                  })}
                />
              )}
              {selectedRouteId && (
                <SelectedRouteStopLabels
                  stops={busRouteStops[selectedRouteId]}
                  zoom={zoom}
                />
              )}
            </Pane>

            <Pane name="carPane" style={{ zIndex: 700 }}>
              <RoadTrafficSimulation
                data={mapData}
                visible={layers.cars}
              />
            </Pane>

            <Pane name="subwayTrainPane" style={{ zIndex: 701 }}>
              <SubwayTrainSimulation
                stations={subwayStationsOfficial}
                lineShape={subwayLineShape}
                headway={subwayRouteOfficial?.features?.[0]?.properties?.headway}
                dayType={dayToHeadwayType(subwayDay)}
                clockMin={subwayClockMin}
                visible={layers.subwayTrains}
              />
              <TramTrainSimulation
                lineShape={tramLineShape}
                clockMin={subwayClockMin}
                visible={layers.tramTrains}
              />
              <BusSimulation
                routeLine={getSelectedRouteLine(busRouteLines, selectedRouteId)}
                route={busRouteList.find((r) => r.routeId === selectedRouteId)}
                shape={busLineShape?.[selectedRouteId]}
                day={subwayDay}
                clockMin={subwayClockMin}
                visible={layers.busTrains}
                routeStops={busRouteStops[selectedRouteId]}
                routeSegmentSpeed={routeSegmentSpeed}
              />
              <AllBusSimulation
                routeLines={busRouteLines}
                routeList={busRouteList}
                lineShapeMap={busLineShape}
                day={subwayDay}
                clockMin={subwayClockMin}
                visible={layers.busTrainsAll}
                routeStops={busRouteStops}
                routeSegmentSpeed={routeSegmentSpeed}
              />
            </Pane>

          </MapContainer>

          <MapLegend
            layers={layers}
            onToggle={toggleLayer}
            onAllOn={turnAllLayersOn}
            onAllOff={turnAllLayersOff}
            zoom={zoom}
          />

          <BusRoutePanel
            open={busPanelOpen}
            onToggle={() => setBusPanelOpen((value) => !value)}
            routeList={busRouteList}
            routeStops={busRouteStops}
            selectedRouteId={selectedRouteId}
            onSelectRoute={setSelectedRouteId}
          />
        </>
      )}
    </div>
  )
}

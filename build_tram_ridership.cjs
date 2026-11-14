/**
 * 트램(2호선) 역별 예상 승차인원 추정.
 *
 * 방법(위례선 "유사노선 비교법" + Ridge논문 "버스 중첩" 시사점 + 국내
 * 경전철 실제/예측 비율 반영, 5단계):
 *  1. 지하철 1호선 원단위: 역별 도보권(500m) 인구+종사자수 대비 실제
 *     평일 승차인원 비율(전체 합으로 계산한 단일 비율 - 역별로 따로
 *     나누면 분모가 작은 역에서 비율이 튀어서 불안정함).
 *
 * [수정] 역마다 500m 반경을 "독립적으로" 더했더니 역 간격이 좁은 구간
 * (트램 평균 0.86km, 지하철 평균 1.03km)에서 옆 역과 반경이 겹쳐 같은
 * 집계구 인구가 여러 역에 중복으로 더해지는 문제 발견(45개 역 합 630,555명
 * vs 집계구 중복제거 고유 인구 353,093명 - 약 1.8배 과대). 각 집계구를
 * "가장 가까운 역 딱 하나"에만 배정하는 방식(최근접 역 할당)으로 바꿔서
 * 역별로 합산해도 중복이 없게 함(지하철 원단위 계산에도 동일 적용).
 *
 * [수정2] 역세권 반경을 전부 500m로 고정했었는데, "역간 거리가 짧은
 * 도심 역은 500m, 역간 거리가 긴 교외 역은 1000m가 실측에 더 가깝다"는
 * 선행연구(역세권 범위 설정 연구, 대한토목학회논문집 32권6D호, 2012)를
 * 반영해 역간 거리(양옆 역 중 더 가까운 쪽) 900m를 기준으로 도심형(500m)/
 * 외곽형(1000m)을 나눠 적용(지하철·트램 둘 다).
 *
 *  2. 허브 보정: 트램역 300m 안 버스정류장들의 매개중심성(betweenness)
 *     합을 정규화해 곱해줌(환승 허브일수록 승차인원이 더 늘 거라는 가정).
 *  3. 버스 중첩 보정: 트램 노선과 겹침비율(overlapPercent) 10% 이상인
 *     버스노선이 트램역 300m 안에서 올리는 실측 평일 승차인원 합 -
 *     "버스에서 트램으로 전환될 걸로 보이는 승객" 추정치. 1·2번 추정치와
 *     더하지 않고 둘 중 큰 값을 씀(걸어서 닿는 인구 추정과 이미 그 버스를
 *     타는 사람이 상당부분 겹칠 거라서 - 중복 집계 방지).
 *  4. 현실화 계수: 국내 경전철 실제/예측 비율 사례(우이신설선 46%,
 *     신림선 29.6%, 평균 ~38%)를 곱해 "낙관적" 옆에 "현실적" 추정치를
 *     같이 제시.
 *  5. 검증: 전체 45개 역 합을 대광위 공식 최소기준(일 4만명)과 비교.
 *  6. 피크시간 집중도 보정: 지하철1호선 22개역 실측에서 "총승차인원과
 *     피크시간(07,08,17,18시) 비중"의 상관관계를 회귀분석해보니, 직관과
 *     반대로 많이 타는 역(대전역·중앙로 등 복합 상업/환승지)일수록 피크
 *     비중이 낮고(승차가 하루 종일 퍼짐), 적게 타는 역(신흥·오룡 등 순수
 *     주거지)일수록 피크비중이 높음(상관계수 -0.527). 이 회귀식을 그대로
 *     트램 역의 현실적 추정치에 적용해 역마다 다른 피크비중을 부여함
 *     (무조건 올리는 게 아니라 역 성격에 따라 올리거나 내림).
 *  7. 차로축소 전환 보정: 트램 공구별 공사정보(tram_construction_lanes.json,
 *     대전시 공식 트램 홈페이지)로 "차로가 줄어드는 역"(확정 4+추정 22+
 *     일반차로만 확정 1 = 27개)을 추려서, 그 역의 hubAdjusted(1·2번
 *     결과)에만 증분로짓 보정을 곱함. 승용차 효용 변화만 반영
 *     (ΔV=대전광역권 통행시간계수×Δt, 2012년 KDI 예타보고서 표Ⅳ-14,
 *     한국교통연구원 2007 국가교통DB 대전광역권 원자료 - 실제 대전
 *     데이터)하고, 버스/택시/도시철도 효용은 그대로 둔 채 2019년 대전
 *     광역권 기준 수단분담률(표Ⅳ-15)로 재분배함. 단 "역 근처 승용차
 *     평균 통행시간 10분"은 근거 있는 실측치가 아니라 명시적 가정임
 *     (역세권 규모(500~1000m)에 맞춰 잡은 값). 같은 2012년 보고서가
 *     실제 2호선(구형 자기부상 설계) 건설로 추정한 대전시 "전체" 도시철도
 *     분담률 증가(+4.68~4.97%p, 표Ⅳ-15)를 메타데이터에 참고선으로만
 *     같이 적어서, 역 단위 보정 결과(+9.4%)가 공식 전체효과와 방향이
 *     맞는지 교차검증할 수 있게 함(이 참고선으로 계산을 바꾸진 않음).
 *
 * 버스→트램 전환율(몇 %가 버스에서 온다)은 국내에 검증된 숫자가 없음 -
 * 비수도권 트램은 국가교통DB(KTDB)에 버스 O/D 자료 자체가 구조적으로
 * 빠져있어 표준 방법으로 못 구한다는 게 선행연구(비수도권 트램 수요예측
 * 연구, 2021)의 지적. 그래서 3번 "버스중첩보정"은 전환율이 아니라
 * 공학적 근사치임을 분명히 하고, 대신 우이신설선 개통 후 실측(역 500m
 * 버스승차량 약 11% 감소, 서울시 자료)을 "이 근사치가 그럴듯한 범위
 * 안에 있는지" 보는 참고선(sanity check)으로만 같이 보여줌 - 이 수치로
 * 계산을 바꾸진 않음.
 */
const fs = require("fs");
const path = require("path");
const { haversineMeters, centroidOfMultiPolygon } = require("./lib_geo.cjs");

const ROOT_DIR = __dirname;
const SUBWAY_STATIONS_PATH = path.join(ROOT_DIR, "public/data/subway/daejeon_subway_stations.geojson");
const SUBWAY_RIDERSHIP_PATH = path.join(ROOT_DIR, "public/data/subway/subway_station_ridership.json");
const TRAM_STATIONS_PATH = path.join(ROOT_DIR, "public/data/tram/daejeon_tram_stations.geojson");
const TRAM_LINE_SHAPE_PATH = path.join(ROOT_DIR, "public/data/tram/daejeon_tram_line_shape.json");
const POPULATION_PATH = path.join(ROOT_DIR, "public/data/population/daejeon_population_oa.geojson");
const BUSINESS_PATH = path.join(ROOT_DIR, "public/data/population/daejeon_business_oa.geojson");
const STOP_CENTRALITY_PATH = path.join(ROOT_DIR, "public/data/bus/stop_centrality.geojson");
const BUS_STOPS_PATH = path.join(ROOT_DIR, "public/data/bus/bus_stops.geojson");
const OVERLAP_PATH = path.join(ROOT_DIR, "public/data/analysis/bus_tram_overlap.json");
const ROUTE_STOP_RIDERSHIP_PATH = path.join(ROOT_DIR, "public/data/bus/route_stop_ridership.json");
const TRAM_CONSTRUCTION_LANES_PATH = path.join(ROOT_DIR, "public/data/tram/tram_construction_lanes.json");
const OUTPUT_PATH = path.join(ROOT_DIR, "public/data/tram/tram_ridership_estimate.geojson");

const URBAN_RADIUS_M = 500;
const SUBURBAN_RADIUS_M = 1000;
const SUBURBAN_SPACING_THRESHOLD_M = 900; // 이 이상 역간거리면 외곽형(1000m), 아니면 도심형(500m)
const HUB_RADIUS_M = 300;
const OVERLAP_RADIUS_M = 300;
// "상당히 겹친다"고 볼 임계값 - 실제 분포(최댓값 19.2%, 중앙값 2.9%, 버스노선이
// 트램과 완전히 같은 선형을 안 달려서 전반적으로 낮음) 기준으로 상위권인 10%로 잡음.
const OVERLAP_PERCENT_MIN = 10;
const HUB_BONUS_MAX = 0.3; // 허브 보정 최대 +30%
const REALISM_FACTOR = 0.38; // 우이신설선 46% / 신림선 29.6% 평균
const DAE_GWANG_WI_MIN_DAILY = 40000;
// 우이신설선 개통 후 역 500m 버스승차량 감소율(서울시 자료) - 전환율로
// 쓰는 게 아니라, 버스중첩보정 비율이 "그럴듯한 범위"에 있는지 참고용
const BUS_DECLINE_ANCHOR_PCT = 11;
const BUS_DECLINE_SANITY_RANGE = [5, 20];
const PEAK_HOURS = ["07:00", "08:00", "17:00", "18:00"]; // 피크비중 회귀에 쓰는 시간대(6번)

// 7번(차로축소 전환 보정) 재료 - 2012년 KDI 예타보고서 표Ⅳ-14,
// 대전광역권 수단선택 효용함수(한국교통연구원 2007 국가교통DB 원자료)
const DAEJEON_TTIME_COEF = -0.05069; // 승용차 통행시간 계수(분당)
const DAEJEON_BASELINE_CAR_SHARE = 0.5614; // 표Ⅳ-15, 2019년 사업시행전 승용차 분담률
const LANE_REDUCTION_TIME_MULTIPLIER = 1.6; // 3차로이상→2차로이상 구간 통행시간 배수(2025 KDI 차로축소 보고서 표1 중간값)
const ASSUMED_LOCAL_CAR_TRIP_MIN = 10; // 역 인근 단거리 승용차 통행시간 가정(분) - 실측 아님, 역세권 규모에 맞춰 잡은 가정값
const AFFECTED_LANE_STATUSES = new Set(["confirmed_reduction", "estimate_needed", "final_general_lanes_known"]);
// 같은 2012년 보고서가 실제 2호선 건설로 추정한 "대전시 전체" 도시철도 분담률
// 증가분(표Ⅳ-15, 2019~2036년 범위) - 계산엔 안 쓰고 메타데이터 참고선으로만 기록
const DAEJEON_2012_CITYWIDE_RAIL_SHARE_GAIN_PCT = [4.68, 4.97];

// 지하철1호선 22개역 실측으로 "총승차 -> 피크비중" 단순선형회귀를 적합(OLS).
// x=totalBoard, y=peakSharePct. 관측 범위 밖으로 너무 벗어나지 않게 관측된
// 최소/최대 피크비중으로 클램프해서 돌려줌.
function fitPeakShareRegression(subwayRidership) {
  const rows = Object.values(subwayRidership).map((s) => {
    const hrs = s.byDay["평일"];
    const total = weekdayTotalBoard(hrs);
    const peak = PEAK_HOURS.reduce((a, h) => a + (hrs[h]?.board || 0), 0);
    return { total, peakSharePct: total > 0 ? peak / total : 0 };
  });
  const xs = rows.map((r) => r.total);
  const ys = rows.map((r) => r.peakSharePct);
  const n = xs.length;
  const mx = xs.reduce((a, b) => a + b, 0) / n;
  const my = ys.reduce((a, b) => a + b, 0) / n;
  let num = 0, den = 0;
  for (let i = 0; i < n; i++) {
    num += (xs[i] - mx) * (ys[i] - my);
    den += (xs[i] - mx) ** 2;
  }
  const slope = num / den;
  const intercept = my - slope * mx;
  return { slope, intercept, minPct: Math.min(...ys), maxPct: Math.max(...ys) };
}

function weekdayTotalBoard(byDayWeekday) {
  return Object.values(byDayWeekday).reduce((s, h) => s + (h.board || 0), 0);
}

function loadOaPoints() {
  const pop = JSON.parse(fs.readFileSync(POPULATION_PATH, "utf-8"));
  const biz = JSON.parse(fs.readFileSync(BUSINESS_PATH, "utf-8"));
  const bizByCode = new Map(biz.features.map((f) => [f.properties.oaCode, f.properties.employeeCount]));
  return pop.features.map((f) => {
    const [lng, lat] = centroidOfMultiPolygon(f.geometry);
    return {
      lng,
      lat,
      totalPop: f.properties.totalPop,
      employeeCount: bizByCode.get(f.properties.oaCode) || 0,
    };
  });
}

// 집계구마다 "가장 가까운 역 딱 하나"에만 배정(그 역의 반경 이내일 때만) -
// stationCoords와 같은 길이의 배열을 돌려주고, 같은 집계구가 여러 역에
// 중복으로 더해지는 일이 없음(위 [수정] 설명 참고). radiusByStation은
// stationCoords와 같은 길이 - 역마다 반경이 다를 수 있음([수정2]).
function assignNearestStation(oaList, stationCoords, radiusByStation) {
  const weights = new Array(stationCoords.length).fill(0);
  for (const oa of oaList) {
    let bestIdx = -1;
    let bestDist = Infinity;
    for (let i = 0; i < stationCoords.length; i++) {
      const [lng, lat] = stationCoords[i];
      const d = haversineMeters(oa.lat, oa.lng, lat, lng);
      if (d < bestDist) {
        bestDist = d;
        bestIdx = i;
      }
    }
    if (bestIdx >= 0 && bestDist <= radiusByStation[bestIdx]) weights[bestIdx] += oa.totalPop + oa.employeeCount;
  }
  return weights;
}

// 순서가 있는 역 목록(노선 순서대로)에서 역마다 "양옆 역 중 더 가까운 쪽까지
// 거리"를 구하고, SUBURBAN_SPACING_THRESHOLD_M보다 멀면 외곽형(1000m),
// 아니면 도심형(500m) 반경을 돌려줌([수정2] 참고).
function radiusByNeighborSpacing(orderedCoords) {
  return orderedCoords.map(([lng, lat], i) => {
    let minD = Infinity;
    for (const j of [i - 1, i + 1]) {
      if (j < 0 || j >= orderedCoords.length) continue;
      const [lng2, lat2] = orderedCoords[j];
      const d = haversineMeters(lat, lng, lat2, lng2);
      if (d < minD) minD = d;
    }
    return minD > SUBURBAN_SPACING_THRESHOLD_M ? SUBURBAN_RADIUS_M : URBAN_RADIUS_M;
  });
}

function main() {
  console.log("트램 역별 승차인원 추정 시작\n");
  const oaList = loadOaPoints();

  // 1. 지하철 1호선 원단위
  const subwayStations = JSON.parse(fs.readFileSync(SUBWAY_STATIONS_PATH, "utf-8"));
  const subwayRidership = JSON.parse(fs.readFileSync(SUBWAY_RIDERSHIP_PATH, "utf-8")).stations;

  const subwayStationCoords = subwayStations.features.map((f) => f.geometry.coordinates);
  // 역간거리는 노선 순서(stationNo)대로 계산해야 해서 정렬했다가 원래 배열
  // 순서로 다시 매핑([수정2])
  const subwaySortedIdx = subwayStations.features
    .map((_, i) => i)
    .sort((a, b) => Number(subwayStations.features[a].properties.stationNo) - Number(subwayStations.features[b].properties.stationNo));
  const subwaySortedRadii = radiusByNeighborSpacing(subwaySortedIdx.map((i) => subwayStationCoords[i]));
  const subwayRadii = new Array(subwayStationCoords.length);
  subwaySortedIdx.forEach((origIdx, sortedPos) => {
    subwayRadii[origIdx] = subwaySortedRadii[sortedPos];
  });
  const subwayCatchments = assignNearestStation(oaList, subwayStationCoords, subwayRadii);

  let totalSubwayBoard = 0;
  let totalSubwayCatchment = 0;
  subwayStations.features.forEach((f, i) => {
    const no = f.properties.stationNo;
    const station = subwayRidership[no];
    if (!station) return;
    const board = weekdayTotalBoard(station.byDay["평일"]);
    totalSubwayBoard += board;
    totalSubwayCatchment += subwayCatchments[i];
  });
  const globalRatio = totalSubwayBoard / totalSubwayCatchment;
  console.log(
    `지하철 1호선 22개역: 평일 총 승차 ${totalSubwayBoard.toFixed(0)}명, 도보권 인구+종사자수 합 ${totalSubwayCatchment.toFixed(0)} -> 원단위 비율 ${globalRatio.toFixed(5)}`
  );

  // 6. 피크시간 집중도 회귀(위 설명 참고)
  const peakShareReg = fitPeakShareRegression(subwayRidership);
  console.log(
    `피크비중 회귀: peakSharePct = ${peakShareReg.intercept.toFixed(4)} + ${peakShareReg.slope.toExponential(3)} * 총승차 (관측범위 ${(peakShareReg.minPct * 100).toFixed(1)}~${(peakShareReg.maxPct * 100).toFixed(1)}%)`
  );
  function predictPeakSharePct(dailyTotal) {
    const raw = peakShareReg.intercept + peakShareReg.slope * dailyTotal;
    return Math.min(peakShareReg.maxPct, Math.max(peakShareReg.minPct, raw));
  }

  // 7. 차로축소 전환 보정(위 설명 참고) - 증분로짓: 승용차 효용만
  // ΔV=시간계수×Δt만큼 줄이고, 나머지 수단은 그대로 둔 채 재정규화.
  // 도시철도(철도) 몫의 상대적 배수를 구해서 영향받는 역의 hubAdjusted에 곱함.
  const laneData = JSON.parse(fs.readFileSync(TRAM_CONSTRUCTION_LANES_PATH, "utf-8"));
  const deltaLocalCarMin = ASSUMED_LOCAL_CAR_TRIP_MIN * (LANE_REDUCTION_TIME_MULTIPLIER - 1);
  const deltaV = DAEJEON_TTIME_COEF * deltaLocalCarMin;
  const laneReductionDenominator = DAEJEON_BASELINE_CAR_SHARE * Math.exp(deltaV) + (1 - DAEJEON_BASELINE_CAR_SHARE);
  const laneReductionRailBoost = 1 / laneReductionDenominator;
  console.log(
    `차로축소 보정: Δt=${deltaLocalCarMin.toFixed(1)}분 가정 -> 도시철도 몫 배수 ${laneReductionRailBoost.toFixed(4)}` +
      ` (대전시 전체 공식 참고선: 도시철도 분담률 +${DAEJEON_2012_CITYWIDE_RAIL_SHARE_GAIN_PCT.join("~")}%p, 2012년 KDI 표Ⅳ-15)`
  );

  // 2. 허브 보정 재료 - 트램역 300m 안 버스정류장 매개중심성 합
  const centrality = JSON.parse(fs.readFileSync(STOP_CENTRALITY_PATH, "utf-8"));
  const centralityPoints = centrality.features.map((f) => ({
    lng: f.geometry.coordinates[0],
    lat: f.geometry.coordinates[1],
    betweenness: f.properties.betweenness || 0,
  }));

  // 3. 버스 중첩 보정 재료
  const overlap = JSON.parse(fs.readFileSync(OVERLAP_PATH, "utf-8"));
  const overlappingRouteIds = new Set(
    overlap.routes.filter((r) => r.overlapPercent >= OVERLAP_PERCENT_MIN).map((r) => r.routeId)
  );
  console.log(`트램과 ${OVERLAP_PERCENT_MIN}% 이상 겹치는 버스노선: ${overlappingRouteIds.size}개`);

  const busStops = JSON.parse(fs.readFileSync(BUS_STOPS_PATH, "utf-8"));
  const routeStopRidership = JSON.parse(fs.readFileSync(ROUTE_STOP_RIDERSHIP_PATH, "utf-8")).routes;

  const tramStations = JSON.parse(fs.readFileSync(TRAM_STATIONS_PATH, "utf-8"));

  // 허브 보정 정규화 기준값(45개역 중 최댓값) 구하려고 1차 패스
  const hubRawByStation = tramStations.features.map((f) => {
    const [lng, lat] = f.geometry.coordinates;
    let sum = 0;
    for (const p of centralityPoints) {
      if (haversineMeters(lat, lng, p.lat, p.lng) <= HUB_RADIUS_M) sum += p.betweenness;
    }
    return sum;
  });
  const maxHubRaw = Math.max(...hubRawByStation, 1);

  // 트램은 본선/연축지선/진잠지선 각자의 노선 순서대로 역간거리 계산([수정2])
  const tramLineShape = JSON.parse(fs.readFileSync(TRAM_LINE_SHAPE_PATH, "utf-8"));
  const tramCoordByName = new Map(tramStations.features.map((f) => [f.properties.name, f.geometry.coordinates]));
  const tramRadiusByName = new Map();
  for (const branch of Object.values(tramLineShape)) {
    const pairs = branch.stationOrder.map((name) => [name, tramCoordByName.get(name)]).filter(([, c]) => c);
    const radii = radiusByNeighborSpacing(pairs.map(([, c]) => c));
    pairs.forEach(([name], idx) => tramRadiusByName.set(name, radii[idx]));
  }

  const tramStationCoords = tramStations.features.map((f) => f.geometry.coordinates);
  const tramRadii = tramStations.features.map((f) => tramRadiusByName.get(f.properties.name) ?? URBAN_RADIUS_M);
  const unclassified = tramStations.features.filter((f) => !tramRadiusByName.has(f.properties.name)).map((f) => f.properties.name);
  if (unclassified.length) console.log(`역간거리 계산 못한 역(도심형 500m로 둠): ${unclassified.join(", ")}`);
  const tramCatchments = assignNearestStation(oaList, tramStationCoords, tramRadii);

  const features = [];
  let totalRaw = 0;
  let totalRealistic = 0;
  let ridershipLaneAffectedCount = 0;

  tramStations.features.forEach((f, i) => {
    const [lng, lat] = f.geometry.coordinates;
    const catchment = tramCatchments[i];
    const baseEstimate = catchment * globalRatio;

    const hubMultiplier = 1 + HUB_BONUS_MAX * (hubRawByStation[i] / maxHubRaw);
    const laneStatus = laneData.byStationId[String(f.properties.stationId)]?.laneStatus ?? null;
    const laneReductionAffected = AFFECTED_LANE_STATUSES.has(laneStatus);
    if (laneReductionAffected) ridershipLaneAffectedCount++;
    const hubAdjusted = baseEstimate * hubMultiplier * (laneReductionAffected ? laneReductionRailBoost : 1);

    let busOverlapRiders = 0;
    let nearbyBusTotalBoarding = 0; // 겹침 여부 안 가리고 300m 안 전체 노선 승차량 합(참고용 분모)
    for (const stopF of busStops.features) {
      const [sLng, sLat] = stopF.geometry.coordinates;
      if (haversineMeters(lat, lng, sLat, sLng) > OVERLAP_RADIUS_M) continue;
      const stopId = stopF.properties.stopId;
      for (const routeId of stopF.properties.routeIds || []) {
        const stopData = routeStopRidership[routeId]?.stops?.[stopId];
        if (!stopData) continue;
        const board = weekdayTotalBoard(stopData.byDay["평일"]);
        nearbyBusTotalBoarding += board;
        if (overlappingRouteIds.has(routeId)) busOverlapRiders += board;
      }
    }
    // 버스중첩보정이 "주변 버스 승차량 중 몇 %"인지 - 우이신설선 11%
    // 감소 사례와 같은 자리에서 비교해보기 위한 참고 비율(계산엔 안 씀)
    const busOverlapSharePct = nearbyBusTotalBoarding > 0 ? (busOverlapRiders / nearbyBusTotalBoarding) * 100 : null;
    const busOverlapSanity =
      busOverlapSharePct == null
        ? "주변버스없음"
        : busOverlapSharePct >= BUS_DECLINE_SANITY_RANGE[0] && busOverlapSharePct <= BUS_DECLINE_SANITY_RANGE[1]
          ? "참고범위안"
          : "참고범위밖";

    const rawEstimate = Math.max(hubAdjusted, busOverlapRiders);
    const realisticEstimate = rawEstimate * REALISM_FACTOR;
    // 현실적 추정치(실제 규모에 가장 가까운 값) 기준으로 피크비중 예측(6번)
    const boardPeakSharePct = predictPeakSharePct(realisticEstimate);

    totalRaw += rawEstimate;
    totalRealistic += realisticEstimate;

    features.push({
      type: "Feature",
      geometry: f.geometry,
      properties: {
        stationId: f.properties.stationId,
        name: f.properties.name,
        lineType: f.properties.lineType,
        catchmentRadiusM: tramRadii[i],
        catchmentWeight: Math.round(catchment),
        hubMultiplier: Number(hubMultiplier.toFixed(3)),
        laneStatus,
        laneReductionAffected,
        busOverlapRiders: Math.round(busOverlapRiders),
        nearbyBusTotalBoarding: Math.round(nearbyBusTotalBoarding),
        busOverlapSharePct: busOverlapSharePct == null ? null : Number(busOverlapSharePct.toFixed(1)),
        busOverlapSanity,
        rawEstimate: Math.round(rawEstimate),
        realisticEstimate: Math.round(realisticEstimate),
        boardPeakSharePct: Number(boardPeakSharePct.toFixed(4)),
      },
    });
  });

  console.log(`\n차로축소 영향 역: ${ridershipLaneAffectedCount}/45개`);
  console.log(`45개 역 합계: 낙관적(원단위+허브+버스중첩+차로축소) ${totalRaw.toFixed(0)}명/일, 현실화계수(${REALISM_FACTOR}) 적용 ${totalRealistic.toFixed(0)}명/일`);
  console.log(
    `대광위 최소기준(${DAE_GWANG_WI_MIN_DAILY.toLocaleString()}명/일) 대비: 낙관적 ${((totalRaw / DAE_GWANG_WI_MIN_DAILY) * 100).toFixed(0)}%, 현실적 ${((totalRealistic / DAE_GWANG_WI_MIN_DAILY) * 100).toFixed(0)}%`
  );

  fs.mkdirSync(path.dirname(OUTPUT_PATH), { recursive: true });
  fs.writeFileSync(
    OUTPUT_PATH,
    JSON.stringify({
      type: "FeatureCollection",
      name: "daejeon_tram_ridership_estimate",
      generatedAt: new Date().toISOString(),
      methodology:
        "1.지하철1호선 원단위(역세권 인구+종사자수 대비 실측 승차인원 비율, 역세권은 역간거리 900m 기준 도심형500m/외곽형1000m 구분, 집계구는 최근접 역 1곳에만 배정해 중복집계 방지) 2.정류장 허브보정(매개중심성) 3.버스중첩보정(겹침 10%+ 노선의 실측 승차인원, 1·2번과 더하지 않고 max) 4.현실화계수(국내 경전철 실제/예측 비율 평균) 5.대광위 최소기준(4만명/일) 대비 검증 6.피크시간 집중도 보정(지하철1호선 실측 회귀식 - 많이 타는 역일수록 피크비중이 낮다는 상관관계 r=-0.527을 역별로 적용) 7.차로축소 전환 보정(공구별 차로감소 역 27개에, 대전광역권 실측 수단선택계수로 증분로짓 적용 - 역 근처 승용차 통행시간 10분은 가정값)",
      urbanRadiusM: URBAN_RADIUS_M,
      suburbanRadiusM: SUBURBAN_RADIUS_M,
      suburbanSpacingThresholdM: SUBURBAN_SPACING_THRESHOLD_M,
      globalRatio,
      peakHours: PEAK_HOURS,
      peakShareRegression: { intercept: peakShareReg.intercept, slope: peakShareReg.slope, minPct: peakShareReg.minPct, maxPct: peakShareReg.maxPct },
      overlapPercentMin: OVERLAP_PERCENT_MIN,
      realismFactor: REALISM_FACTOR,
      daeGwangWiMinDaily: DAE_GWANG_WI_MIN_DAILY,
      busDeclineAnchorPct: BUS_DECLINE_ANCHOR_PCT,
      busDeclineSanityRange: BUS_DECLINE_SANITY_RANGE,
      laneReduction: {
        ttimeCoef: DAEJEON_TTIME_COEF,
        baselineCarSharePct: DAEJEON_BASELINE_CAR_SHARE * 100,
        laneTimeMultiplier: LANE_REDUCTION_TIME_MULTIPLIER,
        assumedLocalCarTripMin: ASSUMED_LOCAL_CAR_TRIP_MIN,
        railBoostFactor: Number(laneReductionRailBoost.toFixed(4)),
        affectedStationCount: ridershipLaneAffectedCount,
        citywideReferenceRailShareGainPct: DAEJEON_2012_CITYWIDE_RAIL_SHARE_GAIN_PCT,
        note:
          "역 근처 승용차 평균 통행시간 10분은 실측이 아니라 역세권 규모(500~1000m)에 맞춰 잡은 가정값. " +
          "citywideReferenceRailShareGainPct는 2012년 KDI 예타보고서(표Ⅳ-15)가 실제 2호선(구형 설계) 건설로 추정한 " +
          "대전시 '전체' 도시철도 분담률 증가분 - 역 단위 보정 결과가 공식 전체효과와 방향이 맞는지 보는 참고선일 뿐, 계산엔 안 씀.",
      },
      totalRawEstimate: Math.round(totalRaw),
      totalRealisticEstimate: Math.round(totalRealistic),
      note:
        "모두 공학적 근사치(검증된 수요예측 아님) - 가정을 바꾸면 결과가 어떻게 달라지는지 보여주는 비교/공론화 목적. " +
        "버스→트램 전환율은 국내 검증된 수치가 없음(비수도권 트램은 KTDB에 버스O/D 자료가 구조적으로 빠져있다는 게 선행연구 지적) - " +
        "busOverlapSharePct/busOverlapSanity는 전환율이 아니라 우이신설선 개통 후 실측 버스승차량 감소율(약 11%)과 같은 자리에서 " +
        "비교해보는 참고선일 뿐, 이 값으로 계산을 바꾸지는 않음. 차로축소 전환 보정(7번)도 대전 실측 수단선택계수를 쓰지만 " +
        "역 근처 승용차 통행시간(10분)은 가정값임 - laneReduction 메타데이터 참고.",
      features,
    })
  );
  console.log(`저장: ${OUTPUT_PATH}`);
}

main();

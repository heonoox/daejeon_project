/**
 * 버스 운행 시뮬레이션용 정류소 위치 인덱스/소요시간 오프셋 계산.
 *
 * bus_route_lines.geojson(노선 1개 = 왕복 전체 선형, OSRM 도로 스냅 완료)과
 * bus_route_stops.json(같은 왕복 전체 정류소 순서 - 기점에서 종점 갔다가
 * 같은 이름의 기점으로 복귀)은 이미 있어서 다시 안 만듦 - 여기선 그 둘을
 * 정류소 ID 기준으로 이어주는 얇은 인덱스만 만든다.
 *
 * 공식 runDistKm/runTimeMin이 "RUN_DIST_HALF"(편도) 필드라서 실제 선형
 * 길이가 그 2배 정도로 나옴(확인 완료, 비율 2.0~2.2) - 그래서 왕복 전체
 * 소요시간은 runTimeMin*2로 추정.
 *
 * 정류소는 왕복이라 같은 이름이 왕복 양쪽에 다 나올 수 있어서(예: 같은
 * 정류소가 가는 길/오는 길에 각각) 이름이 아니라 stopId로 구분하고,
 * 직전 정류소 위치부터 앞쪽만 탐색해서 왕복 반대쪽 구간에 잘못 스냅되는
 * 걸 막는다(지하철 선형 스크립트와 같은 원리).
 */

const fs = require("fs");
const path = require("path");

const ROOT_DIR = __dirname;
const LINES_PATH = path.join(ROOT_DIR, "public/data/bus/bus_route_lines.geojson");
const STOPS_PATH = path.join(ROOT_DIR, "public/data/bus/bus_route_stops.json");
const ROUTE_LIST_PATH = path.join(ROOT_DIR, "public/data/bus/bus_route_list.json");
const OUTPUT_PATH = path.join(ROOT_DIR, "public/data/bus/bus_route_line_shape.json");

function haversineMeters(lat1, lng1, lat2, lng2) {
  const R = 6371000;
  const toRad = (v) => (v * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLng = toRad(lng2 - lng1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(a));
}

function pathLengthMeters(points) {
  let total = 0;
  for (let i = 0; i < points.length - 1; i++) {
    const [lng1, lat1] = points[i];
    const [lng2, lat2] = points[i + 1];
    total += haversineMeters(lat1, lng1, lat2, lng2);
  }
  return total;
}

// from 이후(포함)에서만 찾아서, 왕복 반대쪽 구간의 더 가까운 점으로
// 잘못 스냅되는 걸 막는다.
function nearestIndexFrom(line, pt, from) {
  let best = from;
  let bestDist = Infinity;
  for (let i = from; i < line.length; i++) {
    const [lng, lat] = line[i];
    const d = haversineMeters(pt[1], pt[0], lat, lng);
    if (d < bestDist) {
      bestDist = d;
      best = i;
    }
  }
  return best;
}

function main() {
  console.log("버스 노선 선형 인덱스 생성 시작");

  const lines = JSON.parse(fs.readFileSync(LINES_PATH, "utf-8"));
  const stopsByRoute = JSON.parse(fs.readFileSync(STOPS_PATH, "utf-8"));
  const routeList = JSON.parse(fs.readFileSync(ROUTE_LIST_PATH, "utf-8")).routes;
  const lineByRoute = new Map(lines.features.map((f) => [f.properties.routeId, f.geometry.coordinates]));
  const routeInfoById = new Map(routeList.map((r) => [r.routeId, r]));

  const result = {};
  let skipped = 0;

  for (const [routeId, stops] of Object.entries(stopsByRoute)) {
    const line = lineByRoute.get(routeId);
    const info = routeInfoById.get(routeId);
    if (!line || !info || !info.runTimeMin) {
      skipped++;
      continue;
    }

    const stopIndex = {};
    let cursor = 0;
    for (const stop of stops) {
      cursor = nearestIndexFrom(line, [stop.lng, stop.lat], cursor);
      stopIndex[stop.stopId] = cursor;
    }

    const totalDistM = pathLengthMeters(line);
    const totalMin = info.runTimeMin * 2; // RUN_TM은 편도 - 왕복 전체 선형이라 2배

    const stopOffsetMin = {};
    for (const stop of stops) {
      const idx = stopIndex[stop.stopId];
      const distSoFar = pathLengthMeters(line.slice(0, idx + 1));
      stopOffsetMin[stop.stopId] = Math.round((distSoFar / totalDistM) * totalMin * 10) / 10;
    }

    result[routeId] = {
      stopOrder: stops.map((s) => s.stopId),
      stopIndex,
      stopOffsetMin,
      totalMin: Math.round(totalMin * 10) / 10,
    };
  }

  console.log(`완료: ${Object.keys(result).length}개 노선 (건너뜀: ${skipped}개 - 선형/소요시간 없음)`);

  fs.writeFileSync(OUTPUT_PATH, JSON.stringify(result));
  console.log(`저장: ${OUTPUT_PATH}`);
}

main();

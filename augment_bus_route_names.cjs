/**
 * bus_route_list.json에 기점/종점(회차지) 정류소 이름을 추가한다.
 *
 * 처음엔 route_info/*.xml(포털 원본)의 START_STOP_ID/TURN_STOP_ID로
 * 풀었는데, 그 필드 자체가 없는 노선이 많아서(TURN_STOP_ID 82/141개뿐)
 * 88/141개밖에 못 채웠다. 근데 생각해보면 bus_route_stops.json에 모든
 * 노선의 전체 정류소 목록(좌표 포함)이 이미 다 있어서, 외부 필드에
 * 기댈 필요가 없다 - 기점은 그냥 첫 정류소, 종점(회차지)은 "기점에서
 * 가장 멀리 떨어진 정류소"로 직접 구하면 141개 전부 채워진다
 * (기점→회차지→기점 왕복 구조라 회차지가 기점에서 가장 먼 지점이라는
 * 가정이 거의 항상 맞음).
 */

const fs = require("fs");
const path = require("path");
const { haversineMeters } = require("./lib_geo.cjs");

const ROOT_DIR = __dirname;
const ROUTE_LIST_PATH = path.join(ROOT_DIR, "public/data/bus/bus_route_list.json");
const ROUTE_STOPS_PATH = path.join(ROOT_DIR, "public/data/bus/bus_route_stops.json");

function main() {
  const routeListData = JSON.parse(fs.readFileSync(ROUTE_LIST_PATH, "utf-8"));
  const routeStops = JSON.parse(fs.readFileSync(ROUTE_STOPS_PATH, "utf-8"));

  let matched = 0;
  for (const route of routeListData.routes) {
    const stops = routeStops[route.routeId];
    if (!stops || stops.length === 0) continue;

    const origin = stops[0];
    let farthest = origin;
    let farthestDist = -1;
    for (const s of stops) {
      const d = haversineMeters(origin.lat, origin.lng, s.lat, s.lng);
      if (d > farthestDist) {
        farthestDist = d;
        farthest = s;
      }
    }

    route.originName = origin.name || null;
    route.turnName = farthest.name || null;
    if (route.originName && route.turnName) matched++;
  }

  console.log(`${matched}/${routeListData.routes.length}개 노선 기점/종점 이름 채워짐`);
  fs.writeFileSync(ROUTE_LIST_PATH, JSON.stringify(routeListData));
  console.log(`저장: ${ROUTE_LIST_PATH}`);
}

main();

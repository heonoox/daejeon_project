/**
 * bus_route_list.json에 기점/종점(회차지) 정류소 이름을 추가한다.
 * route_info/*.xml(포털 원본)의 START_STOP_ID/TURN_STOP_ID를
 * bus_stops.geojson으로 이름까지 붙여서 originName/turnName 필드로 넣음.
 * 카카오맵처럼 "기점 ↔ 종점" 식으로 노선을 표시하는 데 씀.
 */

const fs = require("fs");
const path = require("path");

const ROOT_DIR = __dirname;
const ROUTE_LIST_PATH = path.join(ROOT_DIR, "public/data/bus/bus_route_list.json");
const ROUTE_INFO_DIR = path.join(ROOT_DIR, "public/data/route_info");
const BUS_STOPS_PATH = path.join(ROOT_DIR, "public/data/bus/bus_stops.geojson");

function main() {
  const routeListData = JSON.parse(fs.readFileSync(ROUTE_LIST_PATH, "utf-8"));
  const busStops = JSON.parse(fs.readFileSync(BUS_STOPS_PATH, "utf-8"));
  const nameByStopId = new Map(busStops.features.map((f) => [f.properties.stopId, f.properties.name]));

  let matched = 0;
  for (const route of routeListData.routes) {
    const xmlPath = path.join(ROUTE_INFO_DIR, `${route.routeId}.xml`);
    if (!fs.existsSync(xmlPath)) continue;
    const xml = fs.readFileSync(xmlPath, "utf-8");
    const startId = xml.match(/<START_STOP_ID>(\d+)<\/START_STOP_ID>/)?.[1];
    // 상당수 노선에 TURN_STOP_ID(회차지)가 없어서 END_STOP_ID(종점)로 대체
    const turnId =
      xml.match(/<TURN_STOP_ID>(\d+)<\/TURN_STOP_ID>/)?.[1] ||
      xml.match(/<END_STOP_ID>(\d+)<\/END_STOP_ID>/)?.[1];
    route.originName = startId ? nameByStopId.get(startId) || null : null;
    route.turnName = turnId ? nameByStopId.get(turnId) || null : null;
    if (route.originName && route.turnName) matched++;
  }

  console.log(`${matched}/${routeListData.routes.length}개 노선 기점/종점 이름 매칭됨`);
  fs.writeFileSync(ROUTE_LIST_PATH, JSON.stringify(routeListData));
  console.log(`저장: ${ROUTE_LIST_PATH}`);
}

main();

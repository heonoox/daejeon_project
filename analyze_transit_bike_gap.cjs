/**
 * "환승 사각지대" 분석 - 버스정류소/지하철역 기준으로 가까운 타슈
 * 대여소까지 거리를 재서, 대중교통에서 내려도 타슈로 마지막 구간을
 * 잇기 힘든 지점(300m·500m 밖)을 찾는다.
 *
 * analyze_service_population.cjs와 같은 300m/500m 기준, 같은
 * buildGrid/nearestDist(lib_geo.cjs)를 재사용.
 */

const fs = require("fs");
const path = require("path");
const { buildIndexedGrid, nearestK } = require("./lib_geo.cjs");

const ROOT_DIR = __dirname;
const BUS_STOPS_PATH = path.join(ROOT_DIR, "public/data/bus/bus_stops.geojson");
const SUBWAY_STATIONS_PATH = path.join(ROOT_DIR, "public/data/subway/daejeon_subway_stations.geojson");
const TASHU_STATIONS_PATH = path.join(ROOT_DIR, "public/data/tashu/tashu_stations.geojson");
const OUTPUT_PATH = path.join(ROOT_DIR, "public/data/analysis/transit_bike_gap.json");

const RADII_M = [300, 500];

function loadPoints(filePath, nameFn) {
  const data = JSON.parse(fs.readFileSync(filePath, "utf-8"));
  return data.features.map((f) => ({
    name: nameFn(f.properties),
    lng: f.geometry.coordinates[0],
    lat: f.geometry.coordinates[1],
  }));
}

// nearestDist(buildGrid)는 바로 옆 3x3 셀만 보기 때문에, 외곽처럼 타슈가
// 드문드문 있는 지역에서는 후보를 못 찾고 Infinity를 돌려줌(실제로
// 괴곡동 등 외곽 정류소에서 발생) - nearestK는 링을 넓혀가며 찾을 때까지
// 탐색해서 항상 실제 거리를 돌려준다.
function analyze(points, tashuIndex) {
  const withDist = points.map((p) => {
    const nearest = nearestK(tashuIndex, p.lng, p.lat, 1)[0];
    // nearestK도 10링(약 5km) 안에서 못 찾으면 빈 배열을 돌려줌 - 시 외곽
    // 경계부 정류소처럼 타슈가 아예 근처에 없는 경우라, "사각지대"로
    // 잡히도록 큰 값(10km)으로 둔다.
    return { ...p, nearestTashuM: nearest ? Math.round(nearest.dist) : 10000 };
  });

  const byRadius = {};
  for (const radius of RADII_M) {
    const covered = withDist.filter((p) => p.nearestTashuM <= radius).length;
    byRadius[radius] = { covered, total: withDist.length, uncovered: withDist.length - covered };
  }

  const gaps500m = withDist
    .filter((p) => p.nearestTashuM > 500)
    .sort((a, b) => b.nearestTashuM - a.nearestTashuM);

  return { byRadius, gapCount500m: gaps500m.length, gaps500m };
}

function main() {
  console.log("환승 사각지대(대중교통-타슈) 분석 시작");

  const tashuStations = JSON.parse(fs.readFileSync(TASHU_STATIONS_PATH, "utf-8"));
  const tashuPoints = tashuStations.features.map((f) => f.geometry.coordinates);
  const tashuIndex = buildIndexedGrid(tashuPoints, 0.005); // 약 500m 셀

  const busStops = loadPoints(BUS_STOPS_PATH, (p) => p.name);
  const subwayStations = loadPoints(SUBWAY_STATIONS_PATH, (p) => p.name);

  console.log(`버스정류소 ${busStops.length}개, 지하철역 ${subwayStations.length}개, 타슈 대여소 ${tashuPoints.length}개\n`);

  const bus = analyze(busStops, tashuIndex);
  const subway = analyze(subwayStations, tashuIndex);

  for (const [label, r] of [["버스정류소", bus], ["지하철역", subway]]) {
    console.log(`=== ${label} ===`);
    for (const radius of RADII_M) {
      const b = r.byRadius[radius];
      console.log(`  ${radius}m 안에 타슈 있음: ${b.covered}/${b.total}개(${((b.covered / b.total) * 100).toFixed(1)}%)`);
    }
    console.log(`  500m 밖(사각지대): ${r.gapCount500m}개`);
  }

  const result = {
    generatedAt: new Date().toISOString(),
    thresholdsM: RADII_M,
    tashuStationCount: tashuPoints.length,
    busStops: bus,
    subwayStations: subway,
  };

  fs.mkdirSync(path.dirname(OUTPUT_PATH), { recursive: true });
  fs.writeFileSync(OUTPUT_PATH, JSON.stringify(result));
  console.log(`\n저장: ${OUTPUT_PATH}`);
}

main();

/**
 * 지하철 열차 마커가 "지하철(OSM 추정)" 선형 위를 실제로 따라가도록,
 * OSM에 있는 1호선 선로(이름 "대전 도시철도 1호선")를 판암->반석
 * 순서로 이어붙이고 각 역이 이 선 위 몇 번째 점에 가장 가까운지 계산.
 *
 * OSM엔 같은 이름의 way가 3개 있는데, 그중 2개(101점+56점)는 끝점이
 * 정확히 맞닿아 있어서 이어붙이면 판암~반석 전체가 되고, 나머지 1개
 * (183점)는 양 끝이 그 전체 구간과 거의 겹쳐서 반대쪽 선로(복선의
 * 다른 쪽 레일)로 보여 안 씀.
 */

const fs = require("fs");
const path = require("path");

const ROOT = process.argv[2] || ".";
const MAP_PATH = path.join(ROOT, "public/data/daejeon_map.geojson");
const STATIONS_PATH = path.join(ROOT, "public/data/subway/daejeon_subway_stations.geojson");
const OUTPUT_PATH = path.join(ROOT, "public/data/subway/daejeon_subway_line_shape.json");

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

function nearestIndex(path, pt) {
  let best = 0;
  let bestDist = Infinity;
  path.forEach((c, i) => {
    const d = haversineMeters(pt[1], pt[0], c[1], c[0]);
    if (d < bestDist) {
      bestDist = d;
      best = i;
    }
  });
  return { index: best, dist: bestDist };
}

function main() {
  const mapData = JSON.parse(fs.readFileSync(MAP_PATH, "utf-8"));
  const named = mapData.features.filter((f) => f.properties?.name === "대전 도시철도 1호선");

  if (named.length !== 3) {
    throw new Error(`예상과 다름: "대전 도시철도 1호선" feature ${named.length}개 (3개 예상)`);
  }

  const byLength = [...named].sort(
    (a, b) => a.geometry.coordinates.length - b.geometry.coordinates.length
  );
  const [panamSide, banseokSide] = byLength; // 56점(판암쪽), 101점(반석쪽) - 183점짜리는 반대쪽 선로

  const joinEnd = panamSide.geometry.coordinates[panamSide.geometry.coordinates.length - 1];
  const joinStart = banseokSide.geometry.coordinates[0];
  const joinGapM = haversineMeters(joinEnd[1], joinEnd[0], joinStart[1], joinStart[0]);
  if (joinGapM > 5) {
    throw new Error(`두 way가 안 이어짐 (간격 ${joinGapM.toFixed(1)}m) - 순서/방향 재확인 필요`);
  }

  // 판암쪽(56점) + 반석쪽(101점) 순서로 이어붙임
  const line = panamSide.geometry.coordinates.concat(
    banseokSide.geometry.coordinates.slice(1)
  );

  const stationsData = JSON.parse(fs.readFileSync(STATIONS_PATH, "utf-8"));
  const stationsSorted = [...stationsData.features].sort(
    (a, b) => Number(a.properties.stationNo) - Number(b.properties.stationNo)
  );

  let prevIndex = -1;
  const stationIndex = {};
  for (const f of stationsSorted) {
    const { index, dist } = nearestIndex(line, f.geometry.coordinates);
    if (index <= prevIndex) {
      throw new Error(`${f.properties.name}의 스냅 위치가 역 순서랑 안 맞음 (선형 확인 필요)`);
    }
    stationIndex[f.properties.name] = index;
    console.log(`${f.properties.name}: 선 위 ${index}번째 점 (${dist.toFixed(1)}m)`);
    prevIndex = index;
  }

  fs.writeFileSync(
    OUTPUT_PATH,
    JSON.stringify({ line, stationIndex })
  );
  console.log(`저장: ${OUTPUT_PATH} (선 위 점 ${line.length}개)`);
}

main();

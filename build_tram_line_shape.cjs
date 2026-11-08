/**
 * 트램 2호선은 아직 공사 중이라 실제 선로가 없음 - 버스 때와 같은 방식으로
 * OSRM에 정거장 순서를 넘겨서 도로를 따라가는 선형을 만든다.
 *
 * stationId 순서가 이미 공식 노선 설명(서대전역~대전역~대동~정부청사~
 * 유성온천~서대전역 본선 루프, 중리/관저네거리에서 갈라지는 지선 2개)과
 * 정확히 일치함(좌표로 분기점 확인 완료). 역간 소요시간은 공식 자료가
 * 없어서 표정속도(22.06km/h, 정차시간 포함)를 도로-스냅 거리에 비례
 * 배분해서 추정한다.
 */

const fs = require("fs");
const path = require("path");

const ROOT_DIR = __dirname;
const STATIONS_PATH = path.join(ROOT_DIR, "public/data/tram/daejeon_tram_stations.geojson");
const OUTPUT_PATH = path.join(ROOT_DIR, "public/data/tram/daejeon_tram_line_shape.json");

const OSRM_BASE = "https://router.project-osrm.org/route/v1/driving";
const AVG_SPEED_KMH = 22.06; // 표정속도(정차시간 포함), 대전시 발표

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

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

async function snapRoute(coords) {
  const coordStr = coords.map(([lng, lat]) => `${lng},${lat}`).join(";");
  const url = `${OSRM_BASE}/${coordStr}?overview=full&geometries=geojson`;
  const response = await fetch(url);
  const json = await response.json();
  if (json.code !== "Ok" || !json.routes?.[0]) {
    throw new Error(`OSRM 오류: ${json.code} / ${json.message || ""}`);
  }
  return json.routes[0].geometry.coordinates;
}

function nearestIndex(line, pt) {
  let best = 0;
  let bestDist = Infinity;
  line.forEach((c, i) => {
    const d = haversineMeters(pt[1], pt[0], c[1], c[0]);
    if (d < bestDist) {
      bestDist = d;
      best = i;
    }
  });
  return { index: best, dist: bestDist };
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

// stationIds 순서대로 도로 스냅 -> 역별 누적거리 비율로 소요시간(분) 배분.
// routeIds는 OSRM에 넘길 전체 좌표(본선은 루프를 닫으려고 첫 역을 끝에
// 한 번 더 넣음), snapIds는 실제 역 목록(중복 없이, 여기 기준으로만
// 인덱스/소요시간을 계산함).
async function buildBranch(label, stationsById, routeIds, snapIds, totalMin) {
  const coords = routeIds.map((id) => stationsById[id].geometry.coordinates);
  const line = await snapRoute(coords);

  let prevIndex = -1;
  const stationIndex = {};
  for (const id of snapIds) {
    const name = stationsById[id].properties.name;
    const { index, dist } = nearestIndex(line, stationsById[id].geometry.coordinates);
    if (index <= prevIndex) {
      throw new Error(`[${label}] ${name}의 스냅 위치가 역 순서랑 안 맞음`);
    }
    stationIndex[name] = index;
    console.log(`[${label}] ${name}: 선 위 ${index}번째 점 (${dist.toFixed(1)}m)`);
    prevIndex = index;
  }

  const totalDistM = pathLengthMeters(line);
  const stationOffsetMin = {};
  for (const id of snapIds) {
    const name = stationsById[id].properties.name;
    const idx = stationIndex[name];
    const distSoFar = pathLengthMeters(line.slice(0, idx + 1));
    stationOffsetMin[name] = Math.round((distSoFar / totalDistM) * totalMin * 10) / 10;
  }

  const stationOrder = snapIds.map((id) => stationsById[id].properties.name);

  return { line, stationIndex, stationOffsetMin, stationOrder, totalMin };
}

async function main() {
  console.log("트램 선형(도로 스냅) 생성 시작");

  const stationsData = JSON.parse(fs.readFileSync(STATIONS_PATH, "utf-8"));
  const stationsById = {};
  for (const f of stationsData.features) stationsById[f.properties.stationId] = f;

  const mainlineSnapIds = Array.from({ length: 40 }, (_, i) => 201 + i);
  const mainlineRouteIds = mainlineSnapIds.concat([201]); // 루프: 서대전역으로 복귀
  const yeonchukIds = [213, 241, 242, 243, 244]; // 중리에서 분기
  const jinjamIds = [233, 245]; // 관저네거리에서 분기

  const mainlineKm = 33.9;
  const yeonchukKm = 3.9;
  const jinjamKm = 1.0;

  const result = {
    mainline: await buildBranch(
      "본선",
      stationsById,
      mainlineRouteIds,
      mainlineSnapIds,
      Math.round(((mainlineKm / AVG_SPEED_KMH) * 60 * 10)) / 10
    ),
  };
  await sleep(300);
  result.yeonchuk = await buildBranch(
    "연축지선",
    stationsById,
    yeonchukIds,
    yeonchukIds,
    Math.round(((yeonchukKm / AVG_SPEED_KMH) * 60 * 10)) / 10
  );
  await sleep(300);
  result.jinjam = await buildBranch(
    "진잠지선",
    stationsById,
    jinjamIds,
    jinjamIds,
    Math.round(((jinjamKm / AVG_SPEED_KMH) * 60 * 10)) / 10
  );

  fs.writeFileSync(OUTPUT_PATH, JSON.stringify(result));
  console.log(`\n저장: ${OUTPUT_PATH}`);
  console.log(
    `본선 ${result.mainline.totalMin}분, 연축지선 ${result.yeonchuk.totalMin}분, 진잠지선 ${result.jinjam.totalMin}분`
  );
}

main().catch((err) => {
  console.error("실패:", err);
  process.exitCode = 1;
});

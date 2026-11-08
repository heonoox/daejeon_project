/**
 * 트램 2호선은 아직 공사 중이라 실제 선로가 없음 - 버스 때와 같은 방식으로
 * OSRM에 역과 역 사이를 넘겨서 도로를 따라가는 선형을 만든다.
 *
 * stationId 순서가 이미 공식 노선 설명(서대전역~대전역~대동~정부청사~
 * 유성온천~서대전역 본선 루프, 중리/관저네거리에서 갈라지는 지선 2개)과
 * 정확히 일치함(좌표로 분기점 확인 완료).
 *
 * 역간 구간을 하나씩 따로 스냅한다(한 번에 다 넘기면 어디서 틀어졌는지
 * 못 찾음). 둔산 관공서 단지처럼 실제로 직결 도로가 없는 구간은 OSRM이
 * 멀리 돌아가는 경로를 주는데(직선 대비 2배 넘게 - 자동차/보행자
 * 프로필 둘 다 같은 결과라 일방통행 문제가 아니라 진짜 길이 없는 것),
 * 그런 구간은 직선으로 대체함 - 트램은 전용 궤도라 차량 도로망 제약을
 * 안 받기 때문.
 *
 * 역간 소요시간은 공식 표정속도(22.06km/h, 정차시간 포함)를 거리비례로
 * 배분한 추정치.
 */

const fs = require("fs");
const path = require("path");

const ROOT_DIR = __dirname;
const STATIONS_PATH = path.join(ROOT_DIR, "public/data/tram/daejeon_tram_stations.geojson");
const OUTPUT_PATH = path.join(ROOT_DIR, "public/data/tram/daejeon_tram_line_shape.json");

const OSRM_BASE = "https://router.project-osrm.org/route/v1/driving";
const AVG_SPEED_KMH = 22.06; // 표정속도(정차시간 포함), 대전시 발표
const DETOUR_RATIO_LIMIT = 2.0; // 스냅거리/직선거리가 이걸 넘으면 직선으로 대체
const DELAY_MS = 300;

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

function pathLengthMeters(points) {
  let total = 0;
  for (let i = 0; i < points.length - 1; i++) {
    const [lng1, lat1] = points[i];
    const [lng2, lat2] = points[i + 1];
    total += haversineMeters(lat1, lng1, lat2, lng2);
  }
  return total;
}

async function snapLeg(coordA, coordB) {
  const coordStr = `${coordA[0]},${coordA[1]};${coordB[0]},${coordB[1]}`;
  const url = `${OSRM_BASE}/${coordStr}?overview=full&geometries=geojson`;
  const response = await fetch(url);
  const json = await response.json();
  if (json.code !== "Ok" || !json.routes?.[0]) {
    throw new Error(`OSRM 오류: ${json.code} / ${json.message || ""}`);
  }
  return json.routes[0].geometry.coordinates;
}

// snapIds 순서대로 역간 구간을 하나씩 스냅해서 이어붙임. 직선 대비 너무
// 돌아가면 그 구간만 직선으로 대체.
async function buildBranch(label, stationsById, snapIds, totalMin) {
  const line = [];
  const stationIndex = {};
  let straightFallbacks = 0;

  for (let i = 0; i < snapIds.length; i++) {
    const name = stationsById[snapIds[i]].properties.name;
    // 본선처럼 루프를 닫으려고 마지막에 첫 역을 다시 넣은 경우, 같은
    // 이름이 이미 등록돼 있으면(= 시작점) 그 인덱스를 덮어쓰지 않음
    const isLoopClose = name in stationIndex;
    if (!isLoopClose) stationIndex[name] = line.length;

    if (i === 0) {
      line.push(stationsById[snapIds[i]].geometry.coordinates);
      continue;
    }

    const coordA = stationsById[snapIds[i - 1]].geometry.coordinates;
    const coordB = stationsById[snapIds[i]].geometry.coordinates;
    const straightM = haversineMeters(coordA[1], coordA[0], coordB[1], coordB[0]);

    let leg;
    try {
      const snapped = await snapLeg(coordA, coordB);
      const snappedM = pathLengthMeters(snapped);
      if (straightM > 0 && snappedM / straightM > DETOUR_RATIO_LIMIT) {
        leg = [coordA, coordB];
        straightFallbacks++;
        console.log(
          `[${label}] ${stationsById[snapIds[i - 1]].properties.name} -> ${name}: ` +
            `${snappedM.toFixed(0)}m (직선 ${straightM.toFixed(0)}m, 비율 ${(snappedM / straightM).toFixed(2)}) - 직선으로 대체`
        );
      } else {
        leg = snapped;
        console.log(`[${label}] ${stationsById[snapIds[i - 1]].properties.name} -> ${name}: ${snappedM.toFixed(0)}m`);
      }
    } catch (err) {
      leg = [coordA, coordB];
      straightFallbacks++;
      console.log(`[${label}] ${stationsById[snapIds[i - 1]].properties.name} -> ${name}: 요청 실패, 직선 대체 (${err.message})`);
    }

    line.push(...leg.slice(1));
    if (!isLoopClose) stationIndex[name] = line.length - 1;

    await sleep(DELAY_MS);
  }

  const totalDistM = pathLengthMeters(line);
  const stationOffsetMin = {};
  const uniqueIds = [...new Set(snapIds)];
  for (const id of uniqueIds) {
    const name = stationsById[id].properties.name;
    const distSoFar = pathLengthMeters(line.slice(0, stationIndex[name] + 1));
    stationOffsetMin[name] = Math.round((distSoFar / totalDistM) * totalMin * 10) / 10;
  }

  const stationOrder = snapIds.map((id) => stationsById[id].properties.name);

  console.log(`[${label}] 완료: ${line.length}개 점, 직선 대체 ${straightFallbacks}구간`);

  return { line, stationIndex, stationOffsetMin, stationOrder, totalMin };
}

async function main() {
  console.log("트램 선형(역간 구간별 도로 스냅) 생성 시작");

  const stationsData = JSON.parse(fs.readFileSync(STATIONS_PATH, "utf-8"));
  const stationsById = {};
  for (const f of stationsData.features) stationsById[f.properties.stationId] = f;

  const mainlineIds = Array.from({ length: 40 }, (_, i) => 201 + i).concat([201]); // 루프: 서대전역으로 복귀
  const yeonchukIds = [213, 241, 242, 243, 244]; // 중리에서 분기
  const jinjamIds = [233, 245]; // 관저네거리에서 분기

  const mainlineKm = 33.9;
  const yeonchukKm = 3.9;
  const jinjamKm = 1.0;

  const result = {};
  result.mainline = await buildBranch(
    "본선",
    stationsById,
    mainlineIds,
    Math.round((mainlineKm / AVG_SPEED_KMH) * 60 * 10) / 10
  );
  // 루프라 마지막 "서대전역"(복귀점)은 stationOrder/stationOffsetMin에서 뺀다
  // (같은 이름이 맨 앞에 이미 있어서 중복됨)
  result.mainline.stationOrder = result.mainline.stationOrder.slice(0, -1);

  result.yeonchuk = await buildBranch(
    "연축지선",
    stationsById,
    yeonchukIds,
    Math.round((yeonchukKm / AVG_SPEED_KMH) * 60 * 10) / 10
  );
  result.jinjam = await buildBranch(
    "진잠지선",
    stationsById,
    jinjamIds,
    Math.round((jinjamKm / AVG_SPEED_KMH) * 60 * 10) / 10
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

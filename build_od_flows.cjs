/**
 * 대전 OD(기종점) 데이터(2026-10-10~10-23, 14일, 교통빅데이터플랫폼)에서
 * 대전 내부(출발/도착 둘 다 대전) 읍면동 간 통행을 뽑아서
 *  1) 동별 출발/도착 총 통행량(평일평균/주말평균) - 버블 레이어용
 *  2) 상위 통행 흐름(OD쌍, 평일평균 기준 상위 N개) - 데시라인(flow line)용
 * 을 만든다. 평일/주말을 섞어 평균내지 않고 따로 집계(이 프로젝트의 "날짜
 * 평균 내지 말고 구분해서 쓰라"는 원칙을 요일 단위로 적용).
 *
 * 원본(17.6MB, 1개 파일)은 raw_od_flows_2026/에 그대로 보관.
 */
const fs = require("fs");
const path = require("path");
const readline = require("readline");

const ROOT_DIR = __dirname;
const OD_CSV_PATH = path.join(ROOT_DIR, "raw_od_flows_2026/daejeon_od_20261010_20261023.csv");
const CENTROIDS_PATH = path.join(ROOT_DIR, "public/data/population/daejeon_dong_centroids.json");
const OUTPUT_PATH = path.join(ROOT_DIR, "public/data/population/daejeon_od_flows.json");

const WEEKEND_DATES = new Set(["2026-10-10", "2026-10-11", "2026-10-17", "2026-10-18"]); // 토/일

const TOP_EDGES = 300; // 흐름선은 평일평균 기준 상위 N개만(전부 그리면 172*171쌍이라 지도가 안 보임)

async function main() {
  console.log("OD 데이터 파싱 시작(대전 내부만)");
  const centroids = JSON.parse(fs.readFileSync(CENTROIDS_PATH, "utf8")).dongs;

  // key: "구출발|동출발>구도착|동도착" -> { weekdaySum, weekdayDays, weekendSum, weekendDays }
  const edges = new Map();
  // key: "구|동" -> { outWeekday, outWeekend, inWeekday, inWeekend } (합계, 날짜수로 나눠 평균 냄)
  const nodeAgg = new Map();

  let totalRows = 0;
  let daejeonRows = 0;
  const weekdayDatesSeen = new Set();
  const weekendDatesSeen = new Set();

  const rl = readline.createInterface({ input: fs.createReadStream(OD_CSV_PATH, "utf8"), crlfDelay: Infinity });
  let isFirst = true;
  for await (const line of rl) {
    if (isFirst) {
      isFirst = false;
      continue;
    }
    if (!line) continue;
    totalRows++;
    const cols = line.split(",");
    const [dateRaw, sido1, gu1, dong1, sido2, gu2, dong2, volumeRaw] = cols;
    if (sido1 !== "대전광역시" || sido2 !== "대전광역시") continue;
    daejeonRows++;

    const date = dateRaw.slice(0, 10); // "2026-10-10(토)" -> "2026-10-10"
    const isWeekend = WEEKEND_DATES.has(date);
    if (isWeekend) weekendDatesSeen.add(date);
    else weekdayDatesSeen.add(date);

    const volume = Number(volumeRaw) || 0;

    const originKey = `${gu1}|${dong1}`;
    const destKey = `${gu2}|${dong2}`;
    const edgeKey = `${originKey}>${destKey}`;

    if (!edges.has(edgeKey)) edges.set(edgeKey, { weekdaySum: 0, weekendSum: 0 });
    const e = edges.get(edgeKey);
    if (isWeekend) e.weekendSum += volume;
    else e.weekdaySum += volume;

    if (!nodeAgg.has(originKey)) nodeAgg.set(originKey, { outWeekday: 0, outWeekend: 0, inWeekday: 0, inWeekend: 0 });
    if (!nodeAgg.has(destKey)) nodeAgg.set(destKey, { outWeekday: 0, outWeekend: 0, inWeekday: 0, inWeekend: 0 });
    const o = nodeAgg.get(originKey);
    const d = nodeAgg.get(destKey);
    if (isWeekend) {
      o.outWeekend += volume;
      d.inWeekend += volume;
    } else {
      o.outWeekday += volume;
      d.inWeekday += volume;
    }
  }

  const weekdayDayCount = weekdayDatesSeen.size || 1;
  const weekendDayCount = weekendDatesSeen.size || 1;
  console.log(`전체 행: ${totalRows.toLocaleString()}, 대전 내부: ${daejeonRows.toLocaleString()}`);
  console.log(`평일 ${weekdayDayCount}일, 주말 ${weekendDayCount}일로 나눠 평균`);

  // 동 노드(버블용)
  const nodeFeatures = [];
  let missingCentroid = [];
  for (const [key, agg] of nodeAgg) {
    const c = centroids[key];
    if (!c) {
      missingCentroid.push(key);
      continue;
    }
    nodeFeatures.push({
      type: "Feature",
      geometry: { type: "Point", coordinates: [c.lng, c.lat] },
      properties: {
        gu: c.gu,
        dong: c.dong,
        outWeekdayAvg: Math.round(agg.outWeekday / weekdayDayCount),
        outWeekendAvg: Math.round(agg.outWeekend / weekendDayCount),
        inWeekdayAvg: Math.round(agg.inWeekday / weekdayDayCount),
        inWeekendAvg: Math.round(agg.inWeekend / weekendDayCount),
      },
    });
  }
  if (missingCentroid.length) console.log("좌표 없어서 빠진 동:", missingCentroid.join(", "));

  // 흐름선(평일평균 기준 상위 N개, 자기자신 제외)
  const edgeList = [];
  for (const [key, e] of edges) {
    const [originKey, destKey] = key.split(">");
    if (originKey === destKey) continue; // 동 내부 통행은 선으로 안 그림
    edgeList.push({
      originKey,
      destKey,
      weekdayAvg: e.weekdaySum / weekdayDayCount,
      weekendAvg: e.weekendSum / weekendDayCount,
    });
  }
  edgeList.sort((a, b) => b.weekdayAvg - a.weekdayAvg);
  const topEdges = edgeList.slice(0, TOP_EDGES);

  const edgeFeatures = [];
  let missingEdgeCentroid = [];
  for (const e of topEdges) {
    const co = centroids[e.originKey];
    const cd = centroids[e.destKey];
    if (!co || !cd) {
      missingEdgeCentroid.push(`${e.originKey}>${e.destKey}`);
      continue;
    }
    const [guO, dongO] = e.originKey.split("|");
    const [guD, dongD] = e.destKey.split("|");
    edgeFeatures.push({
      type: "Feature",
      geometry: {
        type: "LineString",
        coordinates: [
          [co.lng, co.lat],
          [cd.lng, cd.lat],
        ],
      },
      properties: {
        originGu: guO,
        originDong: dongO,
        destGu: guD,
        destDong: dongD,
        weekdayAvg: Math.round(e.weekdayAvg),
        weekendAvg: Math.round(e.weekendAvg),
      },
    });
  }

  console.log(`동 노드: ${nodeFeatures.length}개, 흐름선: ${edgeFeatures.length}개(상위 ${TOP_EDGES} 중 좌표 있는 것)`);

  fs.mkdirSync(path.dirname(OUTPUT_PATH), { recursive: true });
  fs.writeFileSync(
    OUTPUT_PATH,
    JSON.stringify({
      generatedAt: new Date().toISOString(),
      source: "대전 OD(기종점) 데이터 2026-10-10~10-23(14일), 교통빅데이터플랫폼",
      note: "평일/주말 따로 집계(섞어서 평균 안 냄). 흐름선은 대전 내부 동간 통행 중 평일평균 상위 300쌍만(전체 다 그리면 과밀).",
      weekdayDayCount,
      weekendDayCount,
      nodes: { type: "FeatureCollection", features: nodeFeatures },
      flows: { type: "FeatureCollection", features: edgeFeatures },
    })
  );
  console.log(`저장: ${OUTPUT_PATH}`);
}

main();

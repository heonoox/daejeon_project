/**
 * what-if: 버스 노선 하나를 없앴을 때
 *   1) 그 노선 승객이 트램/다른 데로 얼마나 재배분될지(정적 추정)
 *   2) 정류장 연결성이 빠지면서 허브 후보지 점수·순위가 어떻게 바뀌는지
 * 를 한 번에 보여준다. MATSim처럼 몇 시간 걸리는 재시뮬레이션 없이,
 * 이미 있는 데이터(노선-트램 겹침 비율, 실측 승하차)로 계산하는
 * 1차 근사 - "실제 교통 흐름 재배정"이 아니라 "지금 있는 숫자를
 * 다시 더한 것"이라는 한계는 명확히 밝힌다.
 *
 * 사용법: node analyze_route_removal_impact.cjs <routeId>
 * 예:     node analyze_route_removal_impact.cjs 30300039   (104번, 트램 겹침 1위)
 */
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const ROOT_DIR = __dirname;
const routeId = process.argv[2];
if (!routeId) {
  console.error("사용법: node analyze_route_removal_impact.cjs <routeId>");
  process.exit(1);
}

function readJson(rel) {
  return JSON.parse(fs.readFileSync(path.join(ROOT_DIR, "public/data", rel), "utf8"));
}

// ----------------------------------------
// 1) 승차인원 재배분 추정
// ----------------------------------------
const overlapData = readJson("analysis/bus_tram_overlap.json");
const overlap = overlapData.routes.find((r) => r.routeId === routeId);
const ridership = readJson("bus/route_stop_ridership.json").routes[routeId];

if (!ridership) {
  console.error(`routeId ${routeId}의 승하차 데이터가 없습니다(route_stop_ridership.json).`);
  process.exit(1);
}

let totalBoardWeekday = 0;
for (const stop of Object.values(ridership.stops)) {
  for (const hourData of Object.values(stop.byDay?.["평일"] || {})) {
    totalBoardWeekday += hourData.board || 0;
  }
}

const overlapPct = overlap ? overlap.overlapPercent : 0;
const toTram = Math.round(totalBoardWeekday * (overlapPct / 100));
const needsAlternative = Math.round(totalBoardWeekday - toTram);

console.log("========================================");
console.log(`노선 ${ridership.routeNo}번(routeId ${routeId}) 제거 - 승차인원 재배분 추정`);
console.log("========================================");
console.log(`평일 하루 총 승차: 약 ${Math.round(totalBoardWeekday).toLocaleString()}명`);
if (overlap) {
  console.log(`트램과 노선 겹침: ${overlapPct}% (총 ${overlap.totalKm}km 중 ${overlap.overlapKm}km)`);
  console.log(`  -> 트램으로 흡수 추정: 약 ${toTram.toLocaleString()}명`);
  console.log(`  -> 트램 도보권 밖(다른 노선/도보/승용차로 가정해야 함): 약 ${needsAlternative.toLocaleString()}명`);
} else {
  console.log("트램 겹침 데이터 없음 - 전량 다른 노선/도보/승용차로 가정해야 함");
}
console.log(
  "\n※ 한계: 노선 전체의 '겹침 비율'을 승객 전체에 균등하게 적용한 1차 근사입니다.\n" +
  "   실제로는 정류장별로 트램 접근성이 다르고, 승객 개개인의 목적지도 달라서\n" +
  "   '트램 도보권 안 승객이 전부 트램으로 간다'는 가정은 상한선에 가깝습니다."
);

// ----------------------------------------
// 2) 허브 후보지 점수·순위 변화 (노선 제외하고 연결성 재계산)
// ----------------------------------------
console.log("\n========================================");
console.log("허브 후보지 점수·순위 변화 (연결성 재계산)");
console.log("========================================");

const scratchDir = fs.mkdtempSync("/tmp/route-removal-");
const altCentrality = path.join(scratchDir, "stop_centrality.geojson");
const altHubCandidates = path.join(scratchDir, "hub_candidates.geojson");

execFileSync("node", ["build_stop_network.cjs", `--exclude-routes=${routeId}`, `--output=${altCentrality}`], {
  cwd: ROOT_DIR,
  stdio: "ignore",
});
execFileSync("python3", ["build_hub_candidates.py", `--centrality=${altCentrality}`, `--output=${altHubCandidates}`], {
  cwd: ROOT_DIR,
  stdio: "ignore",
});

const before = readJson("analysis/hub_candidates.geojson").features;
const after = JSON.parse(fs.readFileSync(altHubCandidates, "utf8")).features;

const beforeByStop = new Map(before.map((f) => [f.properties.stopId, f.properties]));
const afterByStop = new Map(after.map((f) => [f.properties.stopId, f.properties]));

const allStopIds = new Set([...beforeByStop.keys(), ...afterByStop.keys()]);
const changes = [];
for (const stopId of allStopIds) {
  const b = beforeByStop.get(stopId);
  const a = afterByStop.get(stopId);
  if (b && a && b.score !== a.score) {
    changes.push({ name: b.name, stopId, beforeRank: b.rank, beforeScore: b.score, afterRank: a.rank, afterScore: a.score, delta: a.score - b.score });
  } else if (b && !a) {
    changes.push({ name: b.name, stopId, beforeRank: b.rank, beforeScore: b.score, afterRank: null, afterScore: null, delta: null });
  } else if (!b && a) {
    changes.push({ name: a.name, stopId, beforeRank: null, beforeScore: null, afterRank: a.rank, afterScore: a.score, delta: null });
  }
}

if (!changes.length) {
  console.log("상위 20개 후보지 중 점수가 바뀐 곳 없음(이 노선이 그 후보들의 연결성에 영향을 안 줌)");
} else {
  changes.sort((x, y) => (x.delta ?? -999) - (y.delta ?? -999));
  for (const c of changes) {
    if (c.delta == null) {
      console.log(`${c.name}(${c.stopId}): 상위 20위 ${c.beforeRank ? "안에 있었는데 밖으로 밀려남" : "밖에 있었는데 새로 진입"} (${c.beforeRank ?? "-"}위 -> ${c.afterRank ?? "-"}위)`);
    } else {
      console.log(`${c.name}(${c.stopId}): 점수 ${c.beforeScore} -> ${c.afterScore} (${c.delta > 0 ? "+" : ""}${c.delta.toFixed(1)}), 순위 ${c.beforeRank}위 -> ${c.afterRank}위`);
    }
  }
}

fs.rmSync(scratchDir, { recursive: true, force: true });

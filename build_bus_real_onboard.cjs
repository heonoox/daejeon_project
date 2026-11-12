/**
 * 대전교통포털 "노선별 차내 재차인원"(노선·정류장·시간대별 실측 차내
 * 탑승 인원, 2026-10-10~10-23 14일 × 파일 4분할) CSV를 파싱한다.
 *
 * 사용자 지시: 날짜를 평균내지 않는다. 14일 중 같은 요일이 2번씩
 * 있는데(평일 2주치), 그걸 합쳐서 평균내는 대신 요일마다 딱 하루(첫
 * 번째로 나오는 날짜)를 그대로 골라서 그 실측값을 그대로 쓴다
 * (10/10=토, 10/11=일, 10/12=월, 10/13=화, 10/14=수, 10/15=목, 10/16=금).
 *
 * 표의 "정류장순번"은 1부터 시작하는 왕복 전체 순번이라, bus_route_stops.json/
 * shape.stopIds의 0-base 인덱스와 seq-1로 바로 맞는다(별도 누적 계산 필요 없음 -
 * 이 숫자 자체가 이미 "그 시간대 그 정류소의 실측 차내 인원"임).
 *
 * "노선" 칸이 숫자만인 경우도 있고 "300산성동-충남대"처럼 지선 구분이
 * 붙은 경우도 있어서, 앞쪽 노선번호만 뽑고 "기종점"(기점 이름)으로
 * bus_route_list.json의 originName과 대조해 routeId를 역추적한다.
 * 못 찾으면 그 행은 버린다(앱에서는 기존 추정 로직이 대신 쓰임).
 */

const fs = require("fs");
const path = require("path");
const { execSync } = require("child_process");

const ROOT_DIR = __dirname;
const RAW_DIR = process.argv[2] || path.join(ROOT_DIR, "raw_bus_onboard");
const ROUTE_LIST_PATH = path.join(ROOT_DIR, "public/data/bus/bus_route_list.json");
const ROUTE_STOPS_PATH = path.join(ROOT_DIR, "public/data/bus/bus_route_stops.json");
const OUTPUT_PATH = path.join(ROOT_DIR, "public/data/bus/route_stop_onboard_real.json");

// 요일마다 쓸 딱 하루(평균 안 냄) - 2026-10-10이 토요일인 주
const DATE_FOR_DAY = { 토: "1010", 일: "1011", 월: "1012", 화: "1013", 수: "1014", 목: "1015", 금: "1016" };
const DAY_FOR_DATE = Object.fromEntries(Object.entries(DATE_FOR_DAY).map(([d, m]) => [m, d]));

function parseCsvLine(line) {
  return line.split(",");
}

function normalizeName(s) {
  return (s || "").replace(/[\s.()·]/g, "");
}

function main() {
  console.log("노선별 차내 재차인원(실측) 파싱 시작");
  if (!fs.existsSync(RAW_DIR)) throw new Error(`입력 폴더가 없습니다: ${RAW_DIR}`);

  const routeListData = JSON.parse(fs.readFileSync(ROUTE_LIST_PATH, "utf-8"));
  const routeStops = JSON.parse(fs.readFileSync(ROUTE_STOPS_PATH, "utf-8"));
  const byRouteNo = new Map();
  for (const r of routeListData.routes) {
    if (!byRouteNo.has(r.routeNo)) byRouteNo.set(r.routeNo, []);
    byRouteNo.get(r.routeNo).push(r);
  }

  function resolveRouteId(rawField) {
    const m = String(rawField).match(/^([A-Za-z]?\d+(-\d+)?)/);
    const routeNoGuess = m ? m[1] : rawField;
    let candidates = byRouteNo.get(routeNoGuess) || byRouteNo.get(String(rawField)) || [];
    if (candidates.length === 0) return null;
    if (candidates.length === 1) return candidates[0].routeId;
    return { ambiguous: candidates };
  }

  const files = fs.readdirSync(RAW_DIR).filter((f) => f.endsWith(".csv"));
  console.log(`파일 ${files.length}개 발견`);

  // routeId -> day -> stopSeqIndex(0-base) -> hourLabel -> count
  const result = {};
  let matchedRows = 0;
  let unmatchedRoutes = new Set();
  let ambiguousResolved = 0;

  for (const filename of files) {
    const dateMatch = filename.match(/_(\d{4})_\d+\.csv$/);
    const mmdd = dateMatch ? dateMatch[1] : null;
    const day = mmdd ? DAY_FOR_DATE[mmdd] : null;
    if (!day) continue; // 이 요일에 쓰기로 고른 날짜가 아니면 통째로 스킵(평균 안 냄)

    const utf8 = execSync(`iconv -f CP949 -t UTF-8 "${path.join(RAW_DIR, filename)}"`, {
      encoding: "utf-8",
      maxBuffer: 1024 * 1024 * 50,
    });
    const lines = utf8.split(/\r?\n/).filter(Boolean);
    const header = parseCsvLine(lines[0]);
    const hourCols = header.slice(4).filter(Boolean).map((h) => `${h.slice(0, 2)}:00`);

    for (const line of lines.slice(1)) {
      const cells = parseCsvLine(line);
      const [routeField, originField, seqRaw, , ...values] = cells;
      if (!routeField || !seqRaw) continue;

      let routeId = resolveRouteId(routeField);
      if (routeId && routeId.ambiguous) {
        const originName = normalizeName((originField || "").split("-")[0]);
        const best = routeId.ambiguous.find((r) => {
          const on = normalizeName(r.originName || "");
          return on && (on.includes(originName) || originName.includes(on));
        });
        routeId = best ? best.routeId : routeId.ambiguous[0].routeId;
        ambiguousResolved++;
      }
      if (!routeId) {
        unmatchedRoutes.add(routeField);
        continue;
      }

      const stopSeqIndex = Number(seqRaw) - 1;
      const stops = routeStops[routeId];
      if (!stops || stopSeqIndex < 0 || stopSeqIndex >= stops.length) continue;

      const dayBucket = ((result[routeId] ||= {})[day] ||= {});
      const stopBucket = (dayBucket[stopSeqIndex] ||= {});
      hourCols.forEach((hour, i) => {
        const v = Number(values[i]);
        if (Number.isFinite(v)) stopBucket[hour] = v;
      });
      matchedRows++;
    }
  }

  console.log(`매칭된 행: ${matchedRows.toLocaleString()}개 (모호 노선번호 중 겹침으로 해결: ${ambiguousResolved}건)`);
  console.log(`routeId 매칭 실패한 "노선" 값: ${unmatchedRoutes.size}개`);
  if (unmatchedRoutes.size) console.log([...unmatchedRoutes].slice(0, 30).join(", "));
  console.log(`실측 데이터 확보된 노선 수: ${Object.keys(result).length}개`);

  fs.mkdirSync(path.dirname(OUTPUT_PATH), { recursive: true });
  fs.writeFileSync(
    OUTPUT_PATH,
    JSON.stringify({ generatedAt: new Date().toISOString(), dateForDay: DATE_FOR_DAY, routes: result })
  );
  console.log(`저장: ${OUTPUT_PATH}`);
}

main();

/**
 * 대전교통포털 "노선별 차내 재차인원"(노선·정류장·시간대별 실측 차내
 * 탑승 인원, 2026-10-10~10-23 14일 × 파일 4분할) CSV를 파싱한다.
 * 원본 54개 파일(18MB)은 raw_busportal_2026/03_노선별_차내재차인원_14일/에
 * 그대로 보관.
 *
 * 14일 중 같은 요일이 2번씩 있음(평일 2주치) - 하루만 쓰면 7일치밖에
 * 안 돼서 표본이 너무 적다는 지적에 따라, 같은 요일의 두 날짜 값을
 * 평균(정류소·시간대별로 둘 다 있으면 평균, 한쪽만 있으면 그 값 그대로)
 * 내서 쓴다 (10/10,17=토, 10/11,18=일, 10/12,19=월, 10/13,20=화,
 * 10/14,21=수, 10/15,22=목, 10/16,23=금).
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
const RAW_DIR = process.argv[2] || path.join(ROOT_DIR, "raw_busportal_2026/03_노선별_차내재차인원_14일");
const ROUTE_LIST_PATH = path.join(ROOT_DIR, "public/data/bus/bus_route_list.json");
const ROUTE_STOPS_PATH = path.join(ROOT_DIR, "public/data/bus/bus_route_stops.json");
const OUTPUT_PATH = path.join(ROOT_DIR, "public/data/bus/route_stop_onboard_real.json");

// 요일마다 2주치 날짜(평균용) - 2026-10-10이 토요일인 주 + 그 다음 주
const DATES_FOR_DAY = {
  토: ["1010", "1017"], 일: ["1011", "1018"], 월: ["1012", "1019"], 화: ["1013", "1020"],
  수: ["1014", "1021"], 목: ["1015", "1022"], 금: ["1016", "1023"],
};
const DAY_FOR_DATE = Object.fromEntries(
  Object.entries(DATES_FOR_DAY).flatMap(([d, mmdds]) => mmdds.map((m) => [m, d]))
);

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

  // routeId -> day -> stopSeqIndex(0-base) -> hourLabel -> {sum, count}
  const sums = {};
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

      const dayBucket = ((sums[routeId] ||= {})[day] ||= {});
      const stopBucket = (dayBucket[stopSeqIndex] ||= {});
      hourCols.forEach((hour, i) => {
        const v = Number(values[i]);
        if (!Number.isFinite(v)) return;
        const acc = (stopBucket[hour] ||= { sum: 0, count: 0 });
        acc.sum += v;
        acc.count += 1;
      });
      matchedRows++;
    }
  }

  console.log(`매칭된 행: ${matchedRows.toLocaleString()}개 (모호 노선번호 중 겹침으로 해결: ${ambiguousResolved}건)`);
  console.log(`routeId 매칭 실패한 "노선" 값: ${unmatchedRoutes.size}개`);
  if (unmatchedRoutes.size) console.log([...unmatchedRoutes].slice(0, 30).join(", "));
  console.log(`실측 데이터 확보된 노선 수: ${Object.keys(sums).length}개`);

  // sum/count -> 평균(2주치 중 있는 값들만 평균, 반올림)
  const result = {};
  for (const [routeId, dayBucket] of Object.entries(sums)) {
    result[routeId] = {};
    for (const [day, stopBucket] of Object.entries(dayBucket)) {
      result[routeId][day] = {};
      for (const [stopSeqIndex, hourBucket] of Object.entries(stopBucket)) {
        result[routeId][day][stopSeqIndex] = {};
        for (const [hour, { sum, count }] of Object.entries(hourBucket)) {
          result[routeId][day][stopSeqIndex][hour] = Math.round(sum / count);
        }
      }
    }
  }

  fs.mkdirSync(path.dirname(OUTPUT_PATH), { recursive: true });
  fs.writeFileSync(
    OUTPUT_PATH,
    JSON.stringify({ generatedAt: new Date().toISOString(), dateForDay: DATES_FOR_DAY, routes: result })
  );
  console.log(`저장: ${OUTPUT_PATH}`);
}

main();

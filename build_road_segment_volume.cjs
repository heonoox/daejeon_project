/**
 * 전사 markdown(제2장 2.주요 간선도로 교통량 + 3.시계 유출입 도로 교통량,
 * 둘 다 "A → B (상행/하행)" 이름 붙은 구간 표 형식이 똑같음)에서 구간별
 * 상행/하행 "계" 행(평균(평일)/평균(주말) 포함)을 뽑아 Kakao로 양끝점을
 * 지오코딩하고 선(LineString)으로 만든다. 이미 지오코딩된 교차로 이름과
 * 겹치면 그 좌표를 그대로 쓴다(중복 호출 안 함).
 */
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const ROOT_DIR = __dirname;
const MD_PATH = "/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/2025_daejeon_traffic_survey.md";
const INTERSECTIONS_PATH = path.join(ROOT_DIR, "public/data/traffic/intersection_locations.geojson");
const OUTPUT_PATH = path.join(ROOT_DIR, "public/data/traffic/road_segment_volume.geojson");

const key = fs.readFileSync(path.join(ROOT_DIR, ".env"), "utf8").match(/KAKAO_REST_API_KEY=(.+)/)[1].trim();

function kakaoSearch(query) {
  const url = `https://dapi.kakao.com/v2/local/search/keyword.json?query=${encodeURIComponent(query)}&size=3`;
  const out = execFileSync("curl", ["-s", "-m", "15", url, "-H", `Authorization: KakaoAK ${key}`], { encoding: "utf8" });
  return JSON.parse(out);
}

// 두 지점을 직선으로 이으면 실제 도로랑 안 맞아 보여서(교차로 이름 두
// 개를 지오코딩한 점일 뿐 도로 선형이 아님), OSRM으로 실제 주행 경로를
// 받아 그 선을 쓴다. 실패하면 직선으로 돌아감(그래도 없는 것보단 나음).
function osrmRoute(fromCoord, toCoord) {
  const url = `https://router.project-osrm.org/route/v1/driving/${fromCoord[0]},${fromCoord[1]};${toCoord[0]},${toCoord[1]}?overview=full&geometries=geojson`;
  try {
    const out = execFileSync("curl", ["-s", "-m", "15", url], { encoding: "utf8" });
    const data = JSON.parse(out);
    const coords = data.routes?.[0]?.geometry?.coordinates;
    if (coords && coords.length >= 2) return coords;
  } catch (e) {
    // 무시하고 직선으로 폴백
  }
  return [fromCoord, toCoord];
}

// 1차 검색에서 못 찾은 지점명 - 실제 지명/약칭으로 재시도해서 확인된 것들
// (과기원삼거리/삼성성당네거리는 그래도 못 찾아서 좌표 없이 둠)
const QUERY_OVERRIDE = {
  "신구교삼거리": "대전 유성구 신구교",
  "갈마중(단)": "대전 갈마중학교",
  "산성우성아파트네거리": "대전 산성우성아파트",
  "현암교": "대전 현암교",
  "대흥초교(단)": "대전 대흥초등학교",
  "대흥네거리": "대전 대흥동네거리",
  "대성여상삼거리": "대전 대성여자고등학교",
  "동아공고네거리": "대전 동아마이스터고등학교",
  "우송정보대삼거리": "대전 우송정보대학",
  "회덕IC": "대전 회덕IC주유소",
  "선바위삼거리정류장": "대전 선바위삼거리",
};

function geocode(name, cache) {
  if (cache.has(name)) return cache.get(name);
  const query = QUERY_OVERRIDE[name] ? QUERY_OVERRIDE[name] : `대전 ${name}`;
  let res;
  try {
    res = kakaoSearch(query);
  } catch (e) {
    cache.set(name, null);
    return null;
  }
  const doc = res.documents?.[0];
  const coord = doc ? [Number(doc.x), Number(doc.y)] : null;
  cache.set(name, coord);
  return coord;
}

function main() {
  const md = fs.readFileSync(MD_PATH, "utf8");
  const chapterStart = md.indexOf("## 2.1. 유성대로(1)");
  const chapterEnd = md.indexOf("# 4. 고속도로 TG 교통량");
  const chapter = md.slice(chapterStart, chapterEnd > 0 ? chapterEnd : undefined);

  // 이미 지오코딩된 68개 교차로 이름 캐시로 재사용
  const existing = JSON.parse(fs.readFileSync(INTERSECTIONS_PATH, "utf8"));
  const cache = new Map();
  for (const f of existing.features) {
    cache.set(f.properties.name, f.geometry.coordinates);
  }

  // 일부 구간(2.11~2.23, 3.1)은 "## 로드명" 부모 헤딩이 아예 빠져있어서(원본
  // 전사 누락), 로드명에 의존 안 하고 "### 시간대별·방향별 교통량 A → B
  // (상행/하행/유입/유출)" 서브헤딩만으로 전부 스캔하고, 끝점 쌍(A,B 순서 무관)
  // 으로 묶는다 - 로드명 라벨은 없어도 되고 끝점 쌍 자체가 식별자가 됨.
  //
  // 표 헤더/구분선 줄 형식이 파트마다 미묘하게 달라 표 전체를 한 정규식으로
  // 매칭하면 다수가 누락됨 - 헤딩 위치만 찾고, 거기서 다음 헤딩 전까지
  // "| 계 | ..." 줄만 느슨하게 찾는 2단계 방식으로 바꿈(표 서식 변화에 안전).
  const headingRe = /###\s*시간대별[·.]방향별\s*교통량\s*[:—-]*\s*(\S+)\s*→\s*(\S+)\s*\((상행|하행|유입|유출)\)/g;
  const headings = [];
  let hm;
  while ((hm = headingRe.exec(chapter))) {
    headings.push({ from: hm[1], to: hm[2], dir: hm[3], start: headingRe.lastIndex });
  }

  const byPair = new Map(); // key: "A|B"(정렬된 두 이름) -> { dirs: {...} }
  for (let i = 0; i < headings.length; i++) {
    const h = headings[i];
    const sectionEnd = i + 1 < headings.length ? headings[i + 1].start - 200 : h.start + 4000;
    const section = chapter.slice(h.start, Math.max(h.start, sectionEnd));
    const totalRows = [...section.matchAll(/\|\s*계\s*\|([^\n]+)\|/g)];
    if (!totalRows.length) continue;
    const lastRow = totalRows[totalRows.length - 1][1];
    const cells = lastRow.split("|").map((c) => c.trim()).filter(Boolean);
    if (cells.length < 9) continue;
    const weekdayAvg = Number(cells[7].replace(/,/g, ""));
    const weekendAvg = Number(cells[8].replace(/,/g, ""));
    if (!Number.isFinite(weekdayAvg) || !Number.isFinite(weekendAvg)) continue;

    const pairKey = [h.from, h.to].sort().join("|");
    if (!byPair.has(pairKey)) byPair.set(pairKey, { dirs: {} });
    const normDir = h.dir === "유입" ? "상행" : h.dir === "유출" ? "하행" : h.dir;
    byPair.get(pairKey).dirs[normDir] = { from: h.from, to: h.to, weekdayAvg, weekendAvg };
  }

  const roads = [...byPair.values()].map((r) => ({ roadName: null, dirs: r.dirs }));
  console.log(`구간 ${roads.length}개 파싱됨(간선도로+시계유출입 합)`);

  const features = [];
  let geocodeFailCount = 0;
  for (const road of roads) {
    const up = road.dirs["상행"];
    const down = road.dirs["하행"];
    const ref = up || down;
    if (!ref) continue;
    const fromCoord = geocode(ref.from, cache);
    const toCoord = geocode(ref.to, cache);
    if (!fromCoord || !toCoord) {
      geocodeFailCount++;
      console.log(`  [좌표 없음] ${ref.from} <-> ${ref.to}`);
      continue;
    }
    const routeCoords = osrmRoute(fromCoord, toCoord);
    features.push({
      type: "Feature",
      geometry: { type: "LineString", coordinates: routeCoords },
      properties: {
        from: ref.from,
        to: ref.to,
        upWeekdayAvg: up?.weekdayAvg ?? null,
        upWeekendAvg: up?.weekendAvg ?? null,
        downWeekdayAvg: down?.weekdayAvg ?? null,
        downWeekendAvg: down?.weekendAvg ?? null,
      },
    });
  }

  console.log(`좌표 확보: ${features.length}개, 실패: ${geocodeFailCount}개`);

  fs.mkdirSync(path.dirname(OUTPUT_PATH), { recursive: true });
  fs.writeFileSync(
    OUTPUT_PATH,
    JSON.stringify({
      type: "FeatureCollection",
      name: "daejeon_road_segment_volume",
      generatedAt: new Date().toISOString(),
      source: "2025년 대전광역시 교통현황조사 및 분석 보고서 제2장 2절(주요 간선도로)+3절(시계 유출입도로)",
      note: "상행/하행(또는 유입/유출)별 평일/주말 평균 교통량(대/일). 양 끝점은 보고서에 적힌 교차로/지점명을 Kakao로 지오코딩(직선 연결, 실제 도로 선형 아님).",
      features,
    })
  );
  console.log(`저장: ${OUTPUT_PATH}`);
}

main();

/**
 * 승용차 통행속도 25개 구간(제3장 1절) - 도로명별 2025년 상행/하행 x
 * 평일/주말 평균 속도(km/h)를 뽑는다. 새 지오코딩 없이, 이미 있는
 * traffic_links.geojson(대전교통정보 소통링크, roadName 필드 보유)에서
 * 같은 도로명 링크를 전부 찾아 그 선형을 그대로 쓴다.
 */
const fs = require("fs");
const path = require("path");

const ROOT_DIR = __dirname;
const MD_PATH = "/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/2025_daejeon_traffic_survey.md";
const TRAFFIC_LINKS_PATH = path.join(ROOT_DIR, "public/data/traffic/traffic_links.geojson");
const OUTPUT_PATH = path.join(ROOT_DIR, "public/data/traffic/car_speed_survey.geojson");

// 보고서 "통행속도 조사 지점도"의 25개 도로명 - roadName 필드와 안 맞는
// 표기(괄호 안 국도번호 등)는 매칭용 별칭을 따로 둠
const ALIASES = {
  "대전로(국도17호선)": "대전로",
  "금산로(국도17호선)": "금산로",
  "계룡로(국도32호선)": "계룡로",
  "계백로(국도4호선)": "계백로",
};

function main() {
  const md = fs.readFileSync(MD_PATH, "utf8");
  const chapterStart = md.indexOf("## 1. 승용차 통행속도");
  const chapterEnd = md.indexOf("## 2. 버스 통행속도");
  const chapter = md.slice(chapterStart, chapterEnd > 0 ? chapterEnd : chapterStart + 60000);

  const roadRe = /^## 1\.\d+\.\s*(.+?)\s*$/gm;
  const roads = [];
  let m;
  while ((m = roadRe.exec(chapter))) roads.push({ name: m[1].trim(), start: roadRe.lastIndex });

  for (let i = 0; i < roads.length; i++) {
    const r = roads[i];
    const end = i + 1 < roads.length ? roads[i + 1].start - 100 : r.start + 2000;
    const section = chapter.slice(r.start, end);
    const tableMatch = section.match(/###\s*전년도 대비 비교[^\n]*\n\|[^\n]*\n\|[-\s|]+\n\|\s*2024[^\n]*\n\|\s*2025년\s*\|([^\n]+)\|/);
    if (!tableMatch) continue;
    const cells = tableMatch[1].split("|").map((c) => c.trim()).filter(Boolean);
    if (cells.length < 4) continue;
    r.speed = {
      upWeekday: Number(cells[0]),
      upWeekend: Number(cells[1]),
      downWeekday: Number(cells[2]),
      downWeekend: Number(cells[3]),
    };
  }

  const withSpeed = roads.filter((r) => r.speed);
  console.log(`도로 ${roads.length}개 중 속도 데이터 확보: ${withSpeed.length}개`);

  const links = JSON.parse(fs.readFileSync(TRAFFIC_LINKS_PATH, "utf8"));
  const byRoadName = new Map();
  for (const f of links.features) {
    const name = f.properties?.roadName;
    if (!name) continue;
    if (!byRoadName.has(name)) byRoadName.set(name, []);
    byRoadName.get(name).push(f);
  }

  const features = [];
  let noMatch = [];
  for (const r of withSpeed) {
    const matchName = ALIASES[r.name] || r.name;
    const matchedLinks = byRoadName.get(matchName);
    if (!matchedLinks) {
      noMatch.push(r.name);
      continue;
    }
    for (const link of matchedLinks) {
      features.push({
        type: "Feature",
        geometry: link.geometry,
        properties: {
          roadName: r.name,
          linkId: link.properties.linkId,
          upWeekdaySpeed: r.speed.upWeekday,
          upWeekendSpeed: r.speed.upWeekend,
          downWeekdaySpeed: r.speed.downWeekday,
          downWeekendSpeed: r.speed.downWeekend,
        },
      });
    }
  }

  console.log(`매칭된 도로: ${withSpeed.length - noMatch.length}개, 못 찾음: ${noMatch.join(", ") || "없음"}`);
  console.log(`선형 피처(링크) 수: ${features.length}개`);

  fs.mkdirSync(path.dirname(OUTPUT_PATH), { recursive: true });
  fs.writeFileSync(
    OUTPUT_PATH,
    JSON.stringify({
      type: "FeatureCollection",
      name: "daejeon_car_speed_survey",
      generatedAt: new Date().toISOString(),
      source: "2025년 대전광역시 교통현황조사 및 분석 보고서 제3장 1절(승용차 통행속도) + traffic_links.geojson(roadName으로 매칭, 방향 구분은 안 함)",
      note: "상행/하행 구분은 traffic_links 개별 링크와 1:1 대응이 안 돼서 못 살림 - 평일/주말 평균(상행+하행 평균)만 씀",
      features,
    })
  );
  console.log(`저장: ${OUTPUT_PATH}`);
}

main();

/**
 * 2025년 대전광역시 교통현황조사 보고서 전사본(md)에서 68개 교차로의
 * 시간대별(7/8/12/13/17/18시) 총 교통량과 오전/오후첨두시 차종별 집계("계" 행)를
 * 뽑아서, geocode_intersections_kakao.cjs가 만든 좌표(intersection_locations.geojson)와
 * 합친다.
 *
 * "## N.M. 이름" 헤딩마다 바로 뒤에 오는 "시간대별 교차로 총 교통량" 줄과
 * 그 아래 오전/오후첨두시 표의 "계" 행 2개를 찾는다. 같은 N.M 번호가
 * "(지하차도)"처럼 여러 번 나오면 첫 번째(본선)만 쓴다.
 */
const fs = require("fs");
const path = require("path");

const ROOT_DIR = __dirname;
const MD_PATH = "/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/2025_daejeon_traffic_survey.md";
const LOCATIONS_PATH = path.join(ROOT_DIR, "public/data/traffic/intersection_locations.geojson");
const OUTPUT_PATH = path.join(ROOT_DIR, "public/data/traffic/intersection_traffic_volume.geojson");

function main() {
  const fullMd = fs.readFileSync(MD_PATH, "utf8");
  // "### 1. 주요 교차로 교통량" 이전(제1장 조사개요)엔 "1.2. 조사의 범위" 같은
  // 가짜 1.N 헤딩이 있어서 거기서부터만 스캔(교차로 68개 다 끝나는 지점 전까지,
  // 2장 2절 "주요 간선도로 교통량" 전까지로 안전하게 자른다)
  const chapterStart = fullMd.indexOf("### 1. 주요 교차로 교통량");
  const chapterEnd = fullMd.indexOf("주요 간선도로 교통량", chapterStart + 100);
  const md = fullMd.slice(chapterStart, chapterEnd > 0 ? chapterEnd : undefined);
  const locations = JSON.parse(fs.readFileSync(LOCATIONS_PATH, "utf8"));
  const byKey = new Map(locations.features.map((f) => [`${f.properties.no}`, f]));

  // 헤딩 위치 전부 찾기: "#### 1.1. 반석네거리" 또는 "## 1.8. 유성IC삼거리" (교차로 챕터만, 간선도로 챕터의
  // "## 1.3. 계룡로" 같은 재사용 번호와 안 섞이게 — 교차로 섹션은 "<!-- ===== part0X" 블록 중 1~4번 파일에만 있음
  const headingRe = /^#{2,4}\s+1\.(\d+)\.\s+([^\n(]+?)\s*(\(.*\))?\s*$/gm;
  const seen = new Set();
  const parsed = [];

  let m;
  while ((m = headingRe.exec(md))) {
    const no = Number(m[1]);
    if (no < 1 || no > 68) continue; // 간선도로 챕터(2장)도 1.1~1.27로 번호 재사용 - 그쪽은 이름이 "로"로 끝나는 도로명이라 교차로 이름 패턴과 다름, 아래에서 구분
    const name = m[2].trim();
    if (/로$/.test(name)) continue; // 간선도로 챕터의 "OO로" 도로명(같은 1.N 번호 재사용)은 제외
    if (seen.has(no)) continue; // (지하차도) 등 같은 번호 중복은 첫 본선만
    seen.add(no);

    const sectionEnd = headingRe.lastIndex;
    const chunk = md.slice(sectionEnd, sectionEnd + 4000);

    let hourlyMatch = chunk.match(
      /시간대별\s*교차로\s*총\s*교통량\(대\/시\)\*?\*?:\s*7시\s*([\d,]+)[^\d]+8시\s*([\d,]+)[^\d]+12시\s*([\d,]+)[^\d]+13시\s*([\d,]+)[^\d]+17시\s*([\d,]+)[^\d]+18시\s*([\d,]+)/
    );
    if (!hourlyMatch) {
      // part02 스타일: "| 시간 | 7시 | 8시 | 12시 | 13시 | 17시 | 18시 |" 표 + "| 교통량 | ... |" 행
      const tableMatch = chunk.match(
        /\|\s*시간\s*\|\s*7시\s*\|\s*8시\s*\|\s*12시\s*\|\s*13시\s*\|\s*17시\s*\|\s*18시\s*\|[^\n]*\n[^\n]*\n\|\s*교통량\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|/
      );
      if (tableMatch) hourlyMatch = tableMatch;
    }

    // "계" 행 2개(오전/오후) - 각: 승용차|버스소형|버스대형|화물소형|화물중형|화물대형|계(총)|중차량비%
    const totalRowRe = /\|\s*계\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d.]+)%/g;
    const totalRows = [];
    let tm;
    let searchChunk = chunk.slice(0, 2500); // 다음 교차로 섹션까지 넘어가지 않게 앞부분만
    while ((tm = totalRowRe.exec(searchChunk)) && totalRows.length < 2) {
      totalRows.push({
        car: Number(tm[1].replace(/,/g, "")),
        busSmall: Number(tm[2].replace(/,/g, "")),
        busLarge: Number(tm[3].replace(/,/g, "")),
        truckSmall: Number(tm[4].replace(/,/g, "")),
        truckMid: Number(tm[5].replace(/,/g, "")),
        truckLarge: Number(tm[6].replace(/,/g, "")),
        total: Number(tm[7].replace(/,/g, "")),
        heavyRatioPct: Number(tm[8]),
      });
    }

    parsed.push({
      no,
      name,
      hourly: hourlyMatch
        ? {
            "07": Number(hourlyMatch[1].replace(/,/g, "")),
            "08": Number(hourlyMatch[2].replace(/,/g, "")),
            "12": Number(hourlyMatch[3].replace(/,/g, "")),
            "13": Number(hourlyMatch[4].replace(/,/g, "")),
            "17": Number(hourlyMatch[5].replace(/,/g, "")),
            "18": Number(hourlyMatch[6].replace(/,/g, "")),
          }
        : null,
      amPeak: totalRows[0] || null,
      pmPeak: totalRows[1] || null,
    });
  }

  console.log(`파싱된 교차로: ${parsed.length}/68`);
  const missingHourly = parsed.filter((p) => !p.hourly).map((p) => p.no);
  const missingPeak = parsed.filter((p) => !p.amPeak || !p.pmPeak).map((p) => p.no);
  if (missingHourly.length) console.log("시간대별 분포 못 찾음:", missingHourly.join(", "));
  if (missingPeak.length) console.log("첨두시 계 행 못 찾음:", missingPeak.join(", "));

  const features = [];
  let matchedWithLocation = 0;
  for (const p of parsed) {
    const loc = byKey.get(String(p.no));
    if (!loc) {
      console.log(`  ${p.no}. ${p.name}: 좌표 없음(지오코딩 실패) - 건너뜀`);
      continue;
    }
    matchedWithLocation++;
    features.push({
      type: "Feature",
      geometry: loc.geometry,
      properties: {
        no: p.no,
        name: p.name,
        gu: loc.properties.gu,
        type: loc.properties.type,
        adjacentRoads: loc.properties.adjacentRoads,
        hourlyVolume: p.hourly,
        amPeak: p.amPeak,
        pmPeak: p.pmPeak,
      },
    });
  }

  console.log(`좌표까지 매칭 완료: ${matchedWithLocation}/${parsed.length}`);

  fs.mkdirSync(path.dirname(OUTPUT_PATH), { recursive: true });
  fs.writeFileSync(
    OUTPUT_PATH,
    JSON.stringify({
      type: "FeatureCollection",
      name: "daejeon_intersection_traffic_volume",
      generatedAt: new Date().toISOString(),
      source: "2025년 대전광역시 교통현황조사 및 분석 보고서 제2장 1절(주요 교차로 교통량), 2025년 10월 23일(목) 조사",
      note: "hourlyVolume: 07/08/12/13/17/18시 교차로 총 교통량(대/시). amPeak/pmPeak: 그 시간대 전체(15분x4구간) 합계, 차종별 분해 포함.",
      features,
    }),
    "utf8"
  );
  console.log(`저장: ${OUTPUT_PATH}`);
}

main();

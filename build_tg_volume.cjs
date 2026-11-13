/**
 * 고속도로 TG 8개소 교통량(유입/유출, 평일/주말 평균) - 전사 markdown
 * 제2장 4절에서 "## 4.N. OOTG" 헤딩 + 그 아래 "시간대별·방향별 교통량 —
 * 고속도로 → 시내 (유입)" / "시내 → 고속도로 (유출)" 표의 "계" 행을 뽑는다.
 * TG는 지점 하나라 점으로 찍음(road_segment_volume.cjs와 달리 톨게이트
 * 이름 자체를 Kakao로 지오코딩).
 */
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const ROOT_DIR = __dirname;
const MD_PATH = "/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/2025_daejeon_traffic_survey.md";
const OUTPUT_PATH = path.join(ROOT_DIR, "public/data/traffic/tg_volume.geojson");

const key = fs.readFileSync(path.join(ROOT_DIR, ".env"), "utf8").match(/KAKAO_REST_API_KEY=(.+)/)[1].trim();

function kakaoSearch(query) {
  const url = `https://dapi.kakao.com/v2/local/search/keyword.json?query=${encodeURIComponent(query)}&size=2`;
  const out = execFileSync("curl", ["-s", "-m", "15", url, "-H", `Authorization: KakaoAK ${key}`], { encoding: "utf8" });
  return JSON.parse(out);
}

function main() {
  const md = fs.readFileSync(MD_PATH, "utf8");
  const chapterStart = md.indexOf("## 4.1. 대전TG");
  const chapterEnd = md.indexOf("# 제3장 통행속도 조사");
  const chapter = md.slice(chapterStart, chapterEnd > 0 ? chapterEnd : chapterStart + 40000);

  const tgRe = /^## 4\.\d+\.\s*(\S+TG)\s*$/gm;
  const tgs = [];
  let m;
  while ((m = tgRe.exec(chapter))) tgs.push({ name: m[1], start: tgRe.lastIndex });

  for (let i = 0; i < tgs.length; i++) {
    const tg = tgs[i];
    const end = i + 1 < tgs.length ? tgs[i + 1].start - 200 : tg.start + 6000;
    const section = chapter.slice(tg.start, end);

    const inflowIdx = section.indexOf("유입)");
    const outflowIdx = section.indexOf("유출)");
    const inflowSection = section.slice(inflowIdx, outflowIdx > inflowIdx ? outflowIdx : undefined);
    const outflowSection = outflowIdx > -1 ? section.slice(outflowIdx) : "";

    function lastTotalRow(text) {
      const rows = [...text.matchAll(/\|\s*계\s*\|([^\n]+)\|/g)];
      if (!rows.length) return null;
      const cells = rows[rows.length - 1][1].split("|").map((c) => c.trim()).filter(Boolean);
      if (cells.length < 9) return null;
      return { weekdayAvg: Number(cells[7].replace(/,/g, "")), weekendAvg: Number(cells[8].replace(/,/g, "")) };
    }

    tg.inflow = lastTotalRow(inflowSection);
    tg.outflow = lastTotalRow(outflowSection);
  }

  console.log(`TG ${tgs.length}개 파싱: ${tgs.map((t) => t.name).join(", ")}`);

  const features = [];
  for (const tg of tgs) {
    if (!tg.inflow && !tg.outflow) {
      console.log(`  [데이터 없음] ${tg.name}`);
      continue;
    }
    let res;
    try {
      res = kakaoSearch(`대전 ${tg.name}`);
    } catch (e) {
      console.log(`  [검색 실패] ${tg.name}`);
      continue;
    }
    const doc = res.documents?.[0];
    if (!doc) {
      console.log(`  [좌표 없음] ${tg.name}`);
      continue;
    }
    features.push({
      type: "Feature",
      geometry: { type: "Point", coordinates: [Number(doc.x), Number(doc.y)] },
      properties: {
        name: tg.name,
        inflowWeekdayAvg: tg.inflow?.weekdayAvg ?? null,
        inflowWeekendAvg: tg.inflow?.weekendAvg ?? null,
        outflowWeekdayAvg: tg.outflow?.weekdayAvg ?? null,
        outflowWeekendAvg: tg.outflow?.weekendAvg ?? null,
      },
    });
    console.log(`  ${tg.name} -> [${doc.x}, ${doc.y}]`);
  }

  fs.mkdirSync(path.dirname(OUTPUT_PATH), { recursive: true });
  fs.writeFileSync(
    OUTPUT_PATH,
    JSON.stringify({
      type: "FeatureCollection",
      name: "daejeon_tg_volume",
      generatedAt: new Date().toISOString(),
      source: "2025년 대전광역시 교통현황조사 및 분석 보고서 제2장 4절(고속도로 TG 교통량)",
      features,
    })
  );
  console.log(`저장: ${OUTPUT_PATH} (${features.length}/${tgs.length}개)`);
}

main();

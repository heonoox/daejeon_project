/**
 * UTIC(tsihub.utic.go.kr) PlanCrossRoadInfoService는 REGION_CD가 시도 코드가
 * 아니라 UTIC 내부 지역ITS센터 그룹코드라서 공식 코드표를 못 찾았다.
 * 전체 페이지를 돌면서 REGION_CD별 교차로명 샘플을 모아, 대전 동네 이름이
 * 섞인 코드를 직접 찾아낸다. (실행은 이 API를 실제로 열 수 있는 사용자
 * 환경에서 - 이 세션 네트워크에서는 tsihub.utic.go.kr이 막혀있어 테스트 못함)
 *
 * 사용법: node find_utic_region_code.cjs <serviceKey>
 */

const SERVICE_KEY = process.argv[2];
if (!SERVICE_KEY) throw new Error("사용법: node find_utic_region_code.cjs <serviceKey>");

const BASE_URL = "http://tsihub.utic.go.kr/tsi/api/PlanCrossRoadInfoService/getPlanCRRSInfo";
const NUM_OF_ROWS = 1000;

// 대전 동/구/랜드마크 이름 - 교차로명에 이 중 하나라도 들어있으면 그 REGION_CD를 의심
const DAEJEON_KEYWORDS = [
  "대전", "유성", "둔산", "대덕", "갑천", "신탄진", "유성온천", "정부청사",
  "중구청", "동구청", "서구청", "판암", "오룡", "은행동", "노은", "관평",
];

async function fetchPage(pageNo) {
  const url = `${BASE_URL}?serviceKey=${SERVICE_KEY}&type=json&pageNo=${pageNo}&numOfRows=${NUM_OF_ROWS}`;
  const res = await fetch(url, { signal: AbortSignal.timeout(30000) });
  const text = await res.text();
  return JSON.parse(text);
}

async function main() {
  const first = await fetchPage(1);
  const meta = first[0];
  const totCount = Number(meta.totCount);
  const totPage = Math.ceil(totCount / NUM_OF_ROWS);
  console.log(`총 ${totCount}건, ${totPage}페이지 (페이지당 ${NUM_OF_ROWS}건)`);

  const byRegion = new Map(); // REGION_CD -> { count, samples: Set(INT_NM) }
  const allRows = [];
  const addRows = (rows) => {
    for (const row of rows) {
      const bucket = byRegion.get(row.REGION_CD) || { count: 0, samples: new Set() };
      bucket.count++;
      if (bucket.samples.size < 5) bucket.samples.add(row.INT_NM);
      byRegion.set(row.REGION_CD, bucket);
      allRows.push(row);
    }
  };
  addRows(first.slice(1));

  for (let pageNo = 2; pageNo <= totPage; pageNo++) {
    const page = await fetchPage(pageNo);
    addRows(page.slice(1));
    if (pageNo % 10 === 0) console.log(`  ${pageNo}/${totPage} 페이지 처리...`);
    await new Promise((r) => setTimeout(r, 150)); // API 부담 줄이기
  }

  console.log(`\nREGION_CD 종류: ${byRegion.size}개\n`);
  const likely = [];
  for (const [code, { count, samples }] of byRegion) {
    const sampleList = [...samples];
    const hasDaejeonKeyword = sampleList.some((name) =>
      DAEJEON_KEYWORDS.some((kw) => name.includes(kw))
    );
    if (hasDaejeonKeyword) likely.push(code);
    console.log(`${code}  (${count}건)  예: ${sampleList.join(", ")}`);
  }

  console.log("\n=== 대전 키워드가 섞인 REGION_CD 후보 ===");
  console.log(likely.length ? likely.join(", ") : "없음 - 위 목록에서 직접 눈으로 확인 필요");

  if (likely.length === 1) {
    const fs = require("fs");
    const matched = allRows.filter((r) => r.REGION_CD === likely[0]);
    fs.writeFileSync("utic_daejeon_rows.json", JSON.stringify(matched, null, 2), "utf-8");
    console.log(`\n후보가 하나라 "${likely[0]}" 데이터 ${matched.length}건을 utic_daejeon_rows.json에 저장했습니다.`);
  }
}

main().catch((err) => {
  console.error("실패:", err.message);
  process.exitCode = 1;
});

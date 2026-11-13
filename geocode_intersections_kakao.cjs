/**
 * 2025년 대전광역시 교통현황조사 보고서(p.8-9)의 교차로 교통량 조사 68개 지점을
 * Kakao 키워드검색으로 지오코딩한다. .env에 KAKAO_REST_API_KEY 필요.
 *
 * "성남네거리"(28번/32번, 둘 다 동구)처럼 이름+구가 겹치는 경우는 인접도로를
 * 검색어에 더 붙여서 구분한다(ROAD_HINT).
 *
 * curl을 통해 호출(Node https 모듈은 이 환경의 프록시를 안 타서 raw https로는
 * ENOTFOUND가 남 - curl은 프록시 설정을 이미 인식함).
 */
const fs = require("fs");
const { execFileSync } = require("child_process");

const ROOT_DIR = __dirname;
const OUTPUT_PATH = require("path").join(ROOT_DIR, "public/data/traffic/intersection_locations.geojson");

const key = fs.readFileSync(require("path").join(ROOT_DIR, ".env"), "utf8").match(/KAKAO_REST_API_KEY=(.+)/)[1].trim();

// [번호, 이름, 구, 유형, 인접도로, 비고]
const INTERSECTIONS = [
  [1, "반석네거리", "유성구", "4지 교차로", "북유성대로, 지족로, 송림로", "스마트교차로"],
  [2, "노은네거리", "유성구", "4지 교차로", "한밭대로, 노은로", "스마트교차로"],
  [3, "월드컵네거리", "유성구", "4지 교차로", "북유성대로, 한밭대로, 월드컵대로", "스마트교차로+지하차도"],
  [4, "장대네거리", "유성구", "4지 교차로", "한밭대로, 유성대로", "스마트교차로"],
  [5, "충대정문오거리", "유성구", "5지 교차로", "한밭대로, 대학로", "-"],
  [6, "갑천대교네거리", "서구", "4지 교차로", "한밭대로, 천변도시고속화도로", "스마트교차로"],
  [7, "덕명네거리", "유성구", "4지 교차로", "한밭대로, 동변로, 현충원로", "-"],
  [8, "유성IC삼거리", "유성구", "4지 교차로", "월드컵대로", "-"],
  [9, "유성네거리", "유성구", "4지 교차로", "계룡로, 대학로, 도안대로", "스마트교차로"],
  [10, "신탄진네거리", "대덕구", "4지 교차로", "대덕대로, 대청로, 신탄진로", "스마트교차로"],
  [11, "상서삼거리", "대덕구", "3지 교차로", "산업단지로, 신탄진로", "스마트교차로"],
  [12, "화암네거리", "유성구", "4지 교차로", "대덕대로, 유성대로", "-"],
  [13, "도룡삼거리", "유성구", "3지 교차로", "대덕대로, 문지로", "-"],
  [14, "과학공원네거리", "유성구", "4지 교차로", "대덕대로, 대학로, 엑스포로", "스마트교차로"],
  [15, "만년네거리", "서구", "4지 교차로", "대덕대로, 둔산대로", "스마트교차로"],
  [16, "정부청사역네거리", "서구", "4지 교차로", "대덕대로, 한밭대로", "지하차도"],
  [17, "큰마을네거리", "서구", "4지 교차로", "대덕대로, 계룡로", "스마트교차로+지하차도"],
  [18, "전민네거리", "유성구", "4지 교차로", "엑스포로, 문지로", "스마트교차로"],
  [19, "원촌교네거리", "대덕구", "4지 교차로", "아리랑로", "-"],
  [20, "읍내네거리", "대덕구", "3지 교차로", "대전로, 계족로, 신탄진로", "스마트교차로"],
  [21, "한밭대교네거리", "서구", "4지 교차로", "한밭대로, 유동로", "스마트교차로+지하차도"],
  [22, "오정네거리", "대덕구", "4지 교차로", "한밭대로, 대전로", "-"],
  [23, "중리네거리", "동구", "4지 교차로", "한밭대로, 계족로", "-"],
  [24, "남선공원네거리", "서구", "4지 교차로", "유동로, 산로로, 대종로", "-"],
  [25, "중촌네거리", "중구", "4지 교차로", "동서대로, 대종로", "스마트교차로"],
  [26, "중앙로역네거리", "중구", "4지 교차로", "중앙로, 대종로", "-"],
  [27, "부사오거리", "중구", "5지 교차로", "보문로, 대종로", "-"],
  [28, "삼성네거리", "동구", "4지 교차로", "우암로, 대전로", "스마트교차로"],
  [29, "대전역네거리", "동구", "4지 교차로", "중앙로, 대전로", "스마트교차로"],
  [30, "효동네거리", "동구", "4지 교차로", "보문로, 대전로", "스마트교차로"],
  [31, "용전네거리", "동구", "4지 교차로", "동서대로, 계족로", "-"],
  [32, "성남네거리", "동구", "4지 교차로", "우암로, 계족로", "스마트교차로"],
  [33, "대동역오거리", "동구", "5지 교차로", "동대전로, 계족로", "-"],
  [34, "제2치수교앞네거리", "동구", "4지 교차로", "옥천로, 계족로", "-"],
  [35, "대성동삼거리", "동구", "3지 교차로", "대전로, 대충로", "-"],
  [36, "동부네거리", "동구", "4지 교차로", "동서대로, 가양로, 한밭대로, 동대전로", "-"],
  [37, "가양네거리", "동구", "4지 교차로", "우암로, 동대전로", "-"],
  [38, "판암네거리", "동구", "4지 교차로", "옥천로, 새옹로", "-"],
  [39, "가장네거리", "서구", "4지 교차로", "도산로, 갈마로", "-"],
  [40, "태평오거리", "중구", "5지 교차로", "동서대로, 태평로, 유천로", "-"],
  [41, "유천네거리", "중구", "4지 교차로", "계백로, 유선로", "-"],
  [42, "탄방네거리", "서구", "4지 교차로", "도솔로, 계룡로", "스마트교차로"],
  [43, "용문역네거리", "서구", "4지 교차로", "도산로, 계룡로", "스마트교차로"],
  [44, "오룡역네거리", "중구", "4지 교차로", "동서대로, 계룡로", "스마트교차로"],
  [45, "서대전네거리", "중구", "4지 교차로", "계백로, 중앙로", "-"],
  [46, "충대병원네거리", "중구", "4지 교차로", "충무로, 문화로, 계룡로, 보문산로", "-"],
  [47, "진잠네거리", "유성구", "4지 교차로", "계백로, 유성대로, 구봉로", "스마트교차로"],
  [48, "가수원네거리", "서구", "4지 교차로", "도안동로, 계백로, 발곡로", "-"],
  [49, "도마네거리", "서구", "4지 교차로", "계백로, 도산로", "-"],
  [50, "산성네거리", "중구", "4지 교차로", "보문산로, 대둔산로", "-"],
  [51, "계룡대교네거리", "서구", "4지 교차로", "월드컵대로, 도안동로", "스마트교차로"],
  [52, "옥녀봉네거리", "서구", "4지 교차로", "동서대로, 도안동로", "스마트교차로+지하차도"],
  [53, "안골네거리", "서구", "4지 교차로", "동서대로, 대덕대로, 배재로", "스마트교차로"],
  [54, "보문산공원오거리", "중구", "4지 교차로", "충무로, 보문로, 보문산공원로", "-"],
  [55, "북대전IC네거리", "유성구", "4지 교차로", "대덕대로989번길, 대덕대로", "스마트교차로"],
  [56, "대전보훈요양원앞", "유성구", "3지 교차로", "유성대로, 유성대로935번길", "-"],
  [57, "구암역삼거리", "유성구", "3지 교차로", "유성대로, 계룡로", "스마트교차로"],
  [58, "승적골삼거리", "유성구", "3지 교차로", "가정로, 과학로", "스마트교차로"],
  [59, "변동오거리", "서구", "5지 교차로", "동서대로, 도산로, 중변5길", "-"],
  [60, "학하천삼거리", "유성구", "3지 교차로", "유성대로, 농서대로", "스마트교차로"],
  [61, "유성생명과학고삼거리", "유성구", "3지 교차로", "유성대로, 월드컵대로", "스마트교차로"],
  [62, "신성네거리", "유성구", "4지 교차로", "유성대로, 가정로", "스마트교차로+지하차도"],
  [63, "도안네거리", "유성구", "4지 교차로", "도안대로, 동서대로", "스마트교차로+지하차도"],
  [64, "원신흥네거리", "유성구", "4지 교차로", "원신흥로, 도안동로", "스마트교차로"],
  [65, "관저네거리", "서구", "4지 교차로", "계백로, 도안대로", "지하차도"],
  [66, "용신교네거리", "유성구", "4지 교차로", "갑천로, 테크노7로", "-"],
  [67, "청벽산공원삼거리", "유성구", "3지 교차로", "배울1로, 테크노중앙로", "-"],
  [68, "돌다리네거리", "중구", "4지 교차로", "대종로, 대종로224번길", "-"],
];

// 1차 검색에서 못 찾은 것들 - 보고서 표기가 OCR/판독 오차로 실제 지명과
// 다른 경우가 많아서(단벙→탄방, 진정→진잠, 학하천→학하) 확인된 실제 지명으로
// 검색어를 바꿔줌. 그래도 못 찾은 건(가상네거리/신성네거리(중구)/제2치수교앞
// 네거리/생명과학삼거리/청벽산공원삼거리) 좌표 없이 둔다(추측 안 함).
const QUERY_OVERRIDE = {
  "제2치수교앞네거리|동구": "대전 동구 제2치수교",
  "학하천삼거리|유성구": "대전 유성구 학하삼거리",
  "대전보훈요양원앞|유성구": "대전 보훈요양원",
  "유성생명과학고삼거리|유성구": "대전 유성구 유성생명과학고",
};

function kakaoSearch(query) {
  const url = `https://dapi.kakao.com/v2/local/search/keyword.json?query=${encodeURIComponent(query)}&size=5`;
  const out = execFileSync("curl", ["-s", "-m", "15", url, "-H", `Authorization: KakaoAK ${key}`], { encoding: "utf8" });
  return JSON.parse(out);
}

function pickBest(docs, name) {
  if (!docs || docs.length === 0) return null;
  const inCategory = docs.filter((d) => d.category_name.includes("교차로") || d.category_name.includes("도로시설"));
  const exact = (inCategory.length ? inCategory : docs).find((d) => d.place_name === name);
  return exact || inCategory[0] || docs[0];
}

function main() {
  console.log("68개 교차로 지오코딩 시작");
  const features = [];
  const needsReview = [];

  for (const [no, name, gu, type, roads, note] of INTERSECTIONS) {
    // 성남네거리(28/32), 신성네거리(50/62) 같은 이름+구 중복은 첫번째 인접도로를 검색어에 추가
    const dupCount = INTERSECTIONS.filter((r) => r[1] === name && r[2] === gu).length;
    const firstRoad = roads.split(",")[0].trim();
    const override = QUERY_OVERRIDE[`${name}|${gu}`];
    const query = override || (dupCount > 1 ? `대전 ${gu} ${name} ${firstRoad}` : `대전 ${gu} ${name}`);

    let result;
    try {
      result = kakaoSearch(query);
    } catch (e) {
      console.log(`  ${no}. ${name}: 요청 실패(${e.message})`);
      needsReview.push({ no, name, gu, reason: "request_failed" });
      continue;
    }

    const best = pickBest(result.documents, name);
    if (!best) {
      console.log(`  ${no}. ${name}: 검색결과 없음`);
      needsReview.push({ no, name, gu, reason: "no_result" });
      continue;
    }

    const lng = Number(best.x);
    const lat = Number(best.y);
    const exactNameMatch = best.place_name === name;
    if (!exactNameMatch) needsReview.push({ no, name, gu, reason: `name_mismatch(검색결과: ${best.place_name})`, lng, lat });

    features.push({
      type: "Feature",
      geometry: { type: "Point", coordinates: [lng, lat] },
      properties: {
        no,
        name,
        gu,
        type,
        adjacentRoads: roads,
        note: note === "-" ? null : note,
        matchedPlaceName: best.place_name,
        matchedAddress: best.address_name,
        exactNameMatch,
      },
    });
    console.log(`  ${no}. ${name}(${gu}) -> ${best.place_name} [${lng.toFixed(5)}, ${lat.toFixed(5)}]${exactNameMatch ? "" : " (주의: 이름 불일치)"}`);
  }

  console.log(`\n성공: ${features.length}/${INTERSECTIONS.length}`);
  console.log(`재검토 필요: ${needsReview.length}건`);
  if (needsReview.length) console.log(JSON.stringify(needsReview, null, 2));

  fs.mkdirSync(require("path").dirname(OUTPUT_PATH), { recursive: true });
  fs.writeFileSync(
    OUTPUT_PATH,
    JSON.stringify({
      type: "FeatureCollection",
      name: "daejeon_traffic_intersections",
      generatedAt: new Date().toISOString(),
      source: "2025년 대전광역시 교통현황조사 및 분석 보고서 p.8-9 교차로 목록, Kakao 키워드검색으로 지오코딩",
      note: "needsReview 필드 있는 지점은 검색 결과 이름이 보고서 표기와 달라 위치 재확인 권장",
      needsReview,
      features,
    }),
    "utf8"
  );
  console.log(`저장: ${OUTPUT_PATH}`);
}

main();

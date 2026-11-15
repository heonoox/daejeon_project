/**
 * 2030 대전광역시 도시교통정비 기본계획(수정)(대전광역시, 2024.12) 7-2-1절의
 * 환승센터 계획(복합/도심/광역 3단계)을 지도 레이어로 만든다.
 *
 * 이름이 기존 지하철/트램 역 데이터와 겹치면 그 좌표를 그대로 쓰고(중복
 * 지오코딩 안 함), 없는 것만(터미널, 아직 미개통 역, 일반철도역) Kakao로
 * 지오코딩한다. .env에 KAKAO_REST_API_KEY 필요.
 */
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const ROOT_DIR = __dirname;
const SUBWAY_PATH = path.join(ROOT_DIR, "public/data/subway/daejeon_subway_stations.geojson");
const TRAM_PATH = path.join(ROOT_DIR, "public/data/tram/daejeon_tram_stations.geojson");
const OUTPUT_PATH = path.join(ROOT_DIR, "public/data/transit/transfer_centers.geojson");
const ACCESS_SURVEY_PATH = path.join(ROOT_DIR, "public/data/transit/terminal_access_survey.json");

const key = fs.readFileSync(path.join(ROOT_DIR, ".env"), "utf8").match(/KAKAO_REST_API_KEY=(.+)/)[1].trim();

// [이름, 단계, 비고]
const CENTERS = [
  ["대전역", "복합환승센터", "KTX/일반철도+도시철도1호선+시외/고속버스"],
  ["대전복합터미널", "복합환승센터", "시외/고속버스+도시철도2호선(트램)"],
  ["유성복합터미널", "복합환승센터", "시외버스+광역BRT+도시철도2호선(트램) 예정"],
  ["정부청사역", "도심환승센터", "도시철도1호선"],
  ["유성온천역", "도심환승센터", "도시철도1호선"],
  ["서대전네거리역", "도심환승센터", "도시철도1호선"],
  ["대동역", "도심환승센터", "도시철도1호선"],
  ["오정역", "도심환승센터", "도시철도2호선(트램) 예정"],
  ["용두역", "도심환승센터", "충청권 광역철도 1단계 신설역(미개통)"],
  ["서대전역", "도심환승센터", "충청권 광역철도+도시철도2호선(트램) 예정"],
  ["도마역", "도심환승센터", "충청권 광역철도 신설역(미개통)"],
  ["반석역", "광역환승센터", "도시철도1호선+유성~세종 BRT"],
  ["신탄진역", "광역환승센터", "일반철도(KTX 포함)+충청권 광역철도"],
  ["진잠네거리역", "광역환승센터", "도시철도2호선(트램) 예정"],
  ["판암역", "광역환승센터", "도시철도1호선"],
];

function kakaoSearch(query) {
  const url = `https://dapi.kakao.com/v2/local/search/keyword.json?query=${encodeURIComponent(query)}&size=3`;
  const out = execFileSync("curl", ["-s", "-m", "15", url, "-H", `Authorization: KakaoAK ${key}`], { encoding: "utf8" });
  return JSON.parse(out);
}

function buildStationLookup(filePath) {
  const data = JSON.parse(fs.readFileSync(filePath, "utf8"));
  const map = new Map();
  for (const f of data.features) {
    const name = f.properties?.name;
    if (!name) continue;
    map.set(name, f.geometry.coordinates);
    // "오정(한남대)"처럼 부가설명 붙은 이름은 괄호 앞부분만으로도 찾게 별명 등록
    const bare = name.replace(/[(（].*$/, "").trim();
    if (bare && !map.has(bare)) map.set(bare, f.geometry.coordinates);
  }
  return map;
}

// 역명이 기존 데이터와 정확히 안 맞는 것들(트램 역은 "역" 자를 안 붙임 등)
const NAME_ALIASES = {
  정부청사역: ["정부청사역", "정부청사"],
  서대전역: ["서대전역"],
  진잠네거리역: ["진잠네거리"],
  오정역: ["오정"],
  // 도마역은 충청권 광역철도 신설역(미개통) - 정확한 위치 미정이라, 같은
  // 생활권인 트램 "도마네거리" 역 좌표를 근사치로 쓴다(approxOf로 표시).
  도마역: { approxOf: "도마네거리" },
};

// 미개통 신설역이라 "대전 <역명>"으로 검색하면 엉뚱한 기존 역이 걸릴 수
// 있어서(Kakao가 이름 비슷한 걸 돌려줌), 동 단위로 검색어를 바꿔 근사
// 위치로만 쓴다(정확한 역사 위치 아님을 note에 남김).
const QUERY_OVERRIDE = {
  용두역: "대전 중구 용두동",
};

function main() {
  console.log("환승센터 지오코딩 시작");
  const subway = buildStationLookup(SUBWAY_PATH);
  const tram = buildStationLookup(TRAM_PATH);
  // build_terminal_access_survey.py(KTDB 2021 여객교통시설물 이용실태조사)가
  // 확실히 매칭되는 지점만 만들어둔 실측 접근수단 비율 - 없으면 undefined로 둠
  const accessSurveyByName = fs.existsSync(ACCESS_SURVEY_PATH)
    ? JSON.parse(fs.readFileSync(ACCESS_SURVEY_PATH, "utf8")).centers
    : {};

  const features = [];
  for (const [name, stage, note] of CENTERS) {
    const aliasEntry = NAME_ALIASES[name];
    let coords = null;
    let source = null;
    let approx = false;

    if (aliasEntry && aliasEntry.approxOf) {
      const refName = aliasEntry.approxOf;
      coords = subway.get(refName) || tram.get(refName);
      if (coords) { source = `근사치: 트램/지하철 "${refName}" 역 좌표`; approx = true; }
    } else {
      const aliases = aliasEntry || [name];
      for (const alias of aliases) {
        if (subway.has(alias)) { coords = subway.get(alias); source = "도시철도1호선 역 좌표"; break; }
        if (tram.has(alias)) { coords = tram.get(alias); source = "트램(2호선) 역 좌표"; break; }
      }
    }

    if (!coords) {
      const query = QUERY_OVERRIDE[name] || `대전 ${name}`;
      let res;
      try {
        res = kakaoSearch(query);
      } catch (e) {
        console.log(`  ${name}: 요청 실패(${e.message})`);
        continue;
      }
      const doc = res.documents?.[0];
      if (!doc) {
        console.log(`  ${name}: 검색결과 없음(미개통 역이라 지도에 없을 수 있음 - 좌표 없이 건너뜀)`);
        continue;
      }
      // 미개통 역 이름 그대로 검색한 경우, 결과 이름이 똑같지 않으면
      // 엉뚱한 역으로 잘못 매칭됐을 위험이 있어 거부한다(추측 안 함).
      if (!QUERY_OVERRIDE[name] && doc.place_name !== name) {
        console.log(`  ${name}: 검색결과("${doc.place_name}")가 이름이 달라 신뢰 못 함 - 좌표 없이 건너뜀`);
        continue;
      }
      coords = [Number(doc.x), Number(doc.y)];
      source = QUERY_OVERRIDE[name] ? `근사치: Kakao 동 단위 검색(${doc.place_name})` : `Kakao 키워드검색(${doc.place_name})`;
      approx = Boolean(QUERY_OVERRIDE[name]);
    }

    const accessSurvey = accessSurveyByName[name];
    features.push({
      type: "Feature",
      geometry: { type: "Point", coordinates: coords },
      properties: { name, stage, note, coordSource: source, approx, accessSurvey },
    });
    console.log(`  ${name}(${stage}) -> [${coords[0].toFixed(5)}, ${coords[1].toFixed(5)}] (${source})${approx ? " [근사치]" : ""}`);
  }

  console.log(`\n성공: ${features.length}/${CENTERS.length}`);

  fs.mkdirSync(path.dirname(OUTPUT_PATH), { recursive: true });
  fs.writeFileSync(
    OUTPUT_PATH,
    JSON.stringify({
      type: "FeatureCollection",
      name: "daejeon_transfer_centers",
      generatedAt: new Date().toISOString(),
      source: "2030 대전광역시 도시교통정비 기본계획(수정), 대전광역시, 2024.12, 7-2-1절 환승센터 구축 계획",
      note: "복합/도심/광역 3단계. 기존 지하철·트램 역과 이름이 겹치면 그 좌표 재사용, 나머지는 Kakao 키워드검색. 아직 미개통 역(용두역, 도마역 등)은 지오코딩 안 되면 빠짐.",
      features,
    })
  );
  console.log(`저장: ${OUTPUT_PATH}`);
}

main();

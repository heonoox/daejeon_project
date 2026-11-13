/**
 * 대전 OD 데이터(cf3be238-daejeon_od_20261010_20261023.csv)의 172개 법정동
 * 중심 좌표를 Kakao 주소검색(법정동은 POI가 아니라 "주소" 카테고리라
 * 키워드검색보다 주소검색이 더 잘 맞음)으로 지오코딩한다.
 */
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const ROOT_DIR = __dirname;
const DONGS_PATH = "/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/daejeon_dongs.csv";
const OUTPUT_PATH = path.join(ROOT_DIR, "public/data/population/daejeon_dong_centroids.json");

const key = fs.readFileSync(path.join(ROOT_DIR, ".env"), "utf8").match(/KAKAO_REST_API_KEY=(.+)/)[1].trim();

function kakaoAddressSearch(query) {
  const url = `https://dapi.kakao.com/v2/local/search/address.json?query=${encodeURIComponent(query)}&size=3`;
  const out = execFileSync("curl", ["-s", "-m", "15", url, "-H", `Authorization: KakaoAK ${key}`], { encoding: "utf8" });
  return JSON.parse(out);
}

function main() {
  const rows = fs
    .readFileSync(DONGS_PATH, "utf8")
    .split(/\r?\n/)
    .filter(Boolean)
    .map((l) => l.split(","));

  console.log(`${rows.length}개 동 지오코딩 시작`);
  const result = {};
  const failed = [];

  for (const [gu, dong] of rows) {
    const query = `대전 ${gu} ${dong}`;
    let res;
    try {
      res = kakaoAddressSearch(query);
    } catch (e) {
      failed.push(`${gu} ${dong}: ${e.message}`);
      continue;
    }
    const doc = res.documents?.[0];
    if (!doc) {
      failed.push(`${gu} ${dong}: 검색결과 없음`);
      continue;
    }
    result[`${gu}|${dong}`] = { gu, dong, lng: Number(doc.x), lat: Number(doc.y), matchedAddress: doc.address_name };
  }

  console.log(`성공: ${Object.keys(result).length}/${rows.length}`);
  if (failed.length) {
    console.log("실패:");
    failed.forEach((f) => console.log("  " + f));
  }

  fs.mkdirSync(path.dirname(OUTPUT_PATH), { recursive: true });
  fs.writeFileSync(
    OUTPUT_PATH,
    JSON.stringify({ generatedAt: new Date().toISOString(), source: "Kakao 주소검색(법정동 중심)", dongs: result }, null, 0)
  );
  console.log(`저장: ${OUTPUT_PATH}`);
}

main();

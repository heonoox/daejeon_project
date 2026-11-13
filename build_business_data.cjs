
const fs = require("fs");
const path = require("path");

// 대전 집계구 사업체/종사자수(SGIS 2024, 11차 대분류 산업분류, 공공데이터포털).
// 경계는 새로 안 받고 daejeon_population_oa.geojson의 geometry를 oaCode로 그대로
// 재사용한다(같은 2024년 집계구 코드 체계, 집계구 수도 3,050개로 정확히 일치 확인됨).

const ROOT_DIR = __dirname;
const TOTAL_EMPLOYEE_CSV = path.join(ROOT_DIR, "raw_business_2024/total_employee_count.csv");
const TOTAL_BUSINESS_CSV = path.join(ROOT_DIR, "raw_business_2024/total_business_count.csv");
const POPULATION_GEOJSON = path.join(ROOT_DIR, "public/data/population/daejeon_population_oa.geojson");
const OUTPUT_PATH = path.join(ROOT_DIR, "public/data/population/daejeon_business_oa.geojson");

function parseTotals(csvPath, fieldCode) {
  const byOa = new Map();
  for (const line of fs.readFileSync(csvPath, "utf8").split(/\r?\n/)) {
    if (!line) continue;
    const [, oaCode, code, rawValue] = line.split(",");
    if (code !== fieldCode) continue;
    if (rawValue === "N/A") continue; // 총괄 필드엔 N/A 없음을 확인했지만 방어적으로 둠
    byOa.set(oaCode, Number(rawValue) || 0);
  }
  return byOa;
}

function main() {
  console.log("집계구 사업체/종사자수 데이터 생성 시작");

  const employeeByOa = parseTotals(TOTAL_EMPLOYEE_CSV, "to_em_020");
  const businessByOa = parseTotals(TOTAL_BUSINESS_CSV, "to_fa_010");

  const population = JSON.parse(fs.readFileSync(POPULATION_GEOJSON, "utf8"));

  let totalEmployees = 0;
  let totalBusinesses = 0;
  let matched = 0;

  const features = population.features.map((feature) => {
    const oaCode = feature.properties.oaCode;
    const employeeCount = employeeByOa.get(oaCode) ?? null;
    const businessCount = businessByOa.get(oaCode) ?? null;

    if (employeeCount != null || businessCount != null) matched++;
    if (employeeCount != null) totalEmployees += employeeCount;
    if (businessCount != null) totalBusinesses += businessCount;

    return {
      ...feature,
      properties: {
        oaCode,
        employeeCount,
        businessCount,
        employeesPerBusiness:
          businessCount > 0 && employeeCount != null ? Number((employeeCount / businessCount).toFixed(1)) : null,
      },
    };
  });

  console.log(`집계구 수: ${population.features.length.toLocaleString()}개`);
  console.log(`사업체/종사자 데이터 있는 집계구: ${matched.toLocaleString()}개`);
  console.log(`대전 총 종사자수: ${totalEmployees.toLocaleString()}명`);
  console.log(`대전 총 사업체수: ${totalBusinesses.toLocaleString()}개`);

  fs.mkdirSync(path.dirname(OUTPUT_PATH), { recursive: true });
  fs.writeFileSync(
    OUTPUT_PATH,
    JSON.stringify({
      type: "FeatureCollection",
      name: "daejeon_business_by_oa",
      generatedAt: new Date().toISOString(),
      source: "2024년 산업분류별(11차 대분류) 사업체/종사자 현황 - 집계구, 공공데이터포털(SGIS)",
      note: "총괄사업체수(to_fa_010)/총괄종사자수(to_em_020) 필드만 사용(업종별 세분류는 안 씀). 경계는 daejeon_population_oa.geojson과 공유.",
      features,
    })
  );
  console.log(`저장: ${OUTPUT_PATH}`);
}

main();

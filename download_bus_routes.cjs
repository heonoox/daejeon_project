
const fs = require("fs");
const path = require("path");
const { XMLParser } = require("fast-xml-parser");

// ========================================
// 설정
// ========================================
//
// 데이터명: 대전광역시_노선정보조회 (getRouteInfoAll)
// 주의: 이 세션에서 테스트했을 때 "전체 조회" 계열 함수가 대전시 쪽에서
// HTTP_ERROR(gateway 04)를 반환했다. routeId 단건 조회(getRouteInfo)는
// 정상 동작했으니, 이 함수가 계속 실패하면 대전시/데이터포털 쪽 문제다.

const BASE_URL =
  "https://apis.data.go.kr/6300000/busRouteInfo/getRouteInfoAll";

const DELAY_MS = 200;
const MAX_RETRIES = 3;

const ROOT_DIR = __dirname;
const ENV_PATH = path.join(ROOT_DIR, ".env");

const OUTPUT_DIR = path.join(ROOT_DIR, "public", "data", "bus");
const OUTPUT_JSON = path.join(OUTPUT_DIR, "bus_routes.json");
const RAW_SAMPLE_JSON = path.join(OUTPUT_DIR, "bus_routes_raw_sample.json");

// ========================================
// .env 읽기
// ========================================

function loadEnv() {
  if (!fs.existsSync(ENV_PATH)) {
    throw new Error(".env 파일을 찾을 수 없습니다.");
  }

  const content = fs.readFileSync(ENV_PATH, "utf8");
  const env = {};

  for (const line of content.split(/\r?\n/)) {
    const trimmed = line.trim();

    if (!trimmed || trimmed.startsWith("#")) {
      continue;
    }

    const separator = trimmed.indexOf("=");

    if (separator === -1) {
      continue;
    }

    const key = trimmed.slice(0, separator).trim();
    let value = trimmed.slice(separator + 1).trim();
    value = value.replace(/^["']|["']$/g, "");

    env[key] = value;
  }

  return env;
}

const env = loadEnv();
const SERVICE_KEY = env.DATA_GO_KR_SERVICE_KEY;

if (!SERVICE_KEY) {
  throw new Error(".env에 DATA_GO_KR_SERVICE_KEY를 설정해 주세요.");
}

// ========================================
// XML 파서
// ========================================

const parser = new XMLParser({
  ignoreAttributes: true,
  parseTagValue: true,
  trimValues: true,
  isArray: (name) => name === "itemList",
});

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

// ========================================
// API 요청
// ========================================
//
// 응답 포맷은 data.go.kr의 ServiceResult/msgHeader/headerCd 스타일로
// 가정했다 (같은 계정의 다른 함수에서 확인됨). headerCd가 "0"이 아니면
// 오류, 전체 게이트웨이 장애면 OpenAPI_ServiceResponse 형태로 온다.

async function requestPage(pageNo) {
  // busreginfo/busRouteInfo 계열은 pageNo/numOfRows가 아니라 reqPage만
  // 받는다 (download_bus_registrations.cjs에서 실제로 동작 확인됨).
  const params = new URLSearchParams({
    serviceKey: SERVICE_KEY,
    reqPage: String(pageNo),
  });

  const url = `${BASE_URL}?${params.toString()}`;

  for (let attempt = 1; attempt <= MAX_RETRIES; attempt++) {
    try {
      console.log(`페이지 ${pageNo} 요청 중... (${attempt}/${MAX_RETRIES})`);

      const response = await fetch(url, {
        method: "GET",
        headers: { Accept: "application/xml, text/xml" },
      });

      const xml = await response.text();

      if (!response.ok) {
        throw new Error(`HTTP 오류: ${response.status} ${response.statusText}`);
      }

      const parsed = parser.parse(xml);

      if (parsed.OpenAPI_ServiceResponse) {
        const header = parsed.OpenAPI_ServiceResponse.cmmMsgHeader || {};

        throw new Error(
          `게이트웨이 오류(${header.returnReasonCode}): ${header.returnAuthMsg}. ` +
            "대전시 쪽 '전체 조회' 함수 자체가 막혀있을 가능성이 높음."
        );
      }

      const result = parsed.ServiceResult;

      if (!result) {
        throw new Error("응답에서 ServiceResult를 찾을 수 없습니다.");
      }

      const header = result.msgHeader || {};
      const headerCd = String(header.headerCd ?? "");

      if (headerCd !== "0") {
        throw new Error(
          `API 오류(headerCd=${headerCd}): ${header.headerMsg || "메시지 없음"}`
        );
      }

      const items = result.msgBody?.itemList || [];

      if (pageNo === 1) {
        fs.mkdirSync(OUTPUT_DIR, { recursive: true });
        fs.writeFileSync(
          RAW_SAMPLE_JSON,
          JSON.stringify(result, null, 2),
          "utf8"
        );
      }

      return {
        items,
        currentPage: Number(header.currentPage) || pageNo,
        totalPages: Number(header.itemPageCnt) || 1,
        itemCnt: Number(header.itemCnt) || items.length,
      };
    } catch (error) {
      console.error(`페이지 ${pageNo} 요청 실패: ${error.message}`);

      if (attempt === MAX_RETRIES) throw error;

      await sleep(1000 * attempt);
    }
  }
}

// ========================================
// 메인
// ========================================

async function main() {
  console.log("대전 버스 노선정보 수집 시작");

  const allItems = [];
  let pageNo = 1;
  let totalPages = 1;

  do {
    const page = await requestPage(pageNo);

    allItems.push(...page.items);
    totalPages = page.totalPages;

    console.log(
      `페이지 ${page.currentPage}/${totalPages} 완료, 누적 ${allItems.length}건`
    );

    pageNo++;

    if (pageNo <= totalPages) await sleep(DELAY_MS);
  } while (pageNo <= totalPages);

  fs.mkdirSync(OUTPUT_DIR, { recursive: true });

  fs.writeFileSync(
    OUTPUT_JSON,
    JSON.stringify(
      {
        collectedAt: new Date().toISOString(),
        totalCount: allItems.length,
        records: allItems,
      },
      null,
      2
    ),
    "utf8"
  );

  console.log(`\n수집 완료: ${allItems.length}건`);
  console.log(`저장 위치: ${OUTPUT_JSON}`);
  console.log(
    `\n필드명이 예상과 다르면 ${RAW_SAMPLE_JSON}의 1페이지 원본 구조를 확인하세요.`
  );
}

main().catch((error) => {
  console.error("\n수집 실패:");
  console.error(error);

  process.exitCode = 1;
});

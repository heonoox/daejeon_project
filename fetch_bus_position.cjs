const fs = require("fs");
const path = require("path");
const { XMLParser } = require("fast-xml-parser");

// ========================================
// 설정
// ========================================
//
// 데이터명: 대전광역시_버스 위치정보 조회 (getBusPosByRtid)
// 노선 하나의 버스 위치를 주기적으로 호출해서 JSONL 파일에 한 줄씩 누적한다.
// (한 줄 = 한 번 호출한 시점의 스냅샷)
//
// 사용법: node fetch_bus_position.cjs <노선ID, 예: 30300001> [간격(초), 기본 900]
// 종료: Ctrl+C
//
// 개발계정 일일 트래픽이 100건이라 기본 간격 900초(하루 96회)로 잡았다.
// 응답 헤더 X-RateLimit-Remaining이 0이 되면 스스로 멈춘다.

const routeId = process.argv[2];
const intervalSec = Number(process.argv[3] || 900);

if (!routeId || !(intervalSec > 0)) {
  console.error("사용법: node fetch_bus_position.cjs <노선ID> [간격(초)]");
  process.exitCode = 1;
  return;
}

const BASE_URL = "https://apis.data.go.kr/6300000/busposinfo/getBusPosByRtid";

const ROOT_DIR = __dirname;
const ENV_PATH = path.join(ROOT_DIR, ".env");

const OUTPUT_DIR = path.join(ROOT_DIR, "public", "data", "bus", "realtime");
const OUTPUT_PATH = path.join(OUTPUT_DIR, `bus_pos_${routeId}.jsonl`);

// ========================================
// .env 읽기
// ========================================

function loadEnv() {
  if (!fs.existsSync(ENV_PATH)) {
    throw new Error(".env 파일을 찾을 수 없습니다.");
  }

  const env = {};

  for (const line of fs.readFileSync(ENV_PATH, "utf8").split(/\r?\n/)) {
    const trimmed = line.trim();
    const separator = trimmed.indexOf("=");

    if (!trimmed || trimmed.startsWith("#") || separator === -1) {
      continue;
    }

    env[trimmed.slice(0, separator).trim()] = trimmed
      .slice(separator + 1)
      .trim()
      .replace(/^["']|["']$/g, "");
  }

  return env;
}

const SERVICE_KEY = loadEnv().DATA_GO_KR_SERVICE_KEY;

if (!SERVICE_KEY) {
  throw new Error(".env에 DATA_GO_KR_SERVICE_KEY를 설정해 주세요.");
}

const parser = new XMLParser({
  ignoreAttributes: true,
  parseTagValue: true,
  trimValues: true,
  isArray: (name) => name === "itemList",
});

// 한 번 호출해서 버스 목록과 남은 호출 수를 돌려준다.
async function fetchOnce() {
  const params = new URLSearchParams({
    serviceKey: SERVICE_KEY,
    busRouteId: routeId,
  });

  const response = await fetch(`${BASE_URL}?${params.toString()}`, {
    headers: { Accept: "application/xml, text/xml" },
  });

  const xml = await response.text();
  const remaining = response.headers.get("x-ratelimit-remaining");

  if (!response.ok) {
    throw new Error(`HTTP 오류: ${response.status} ${response.statusText}`);
  }

  const parsed = parser.parse(xml);

  if (parsed.OpenAPI_ServiceResponse) {
    const header = parsed.OpenAPI_ServiceResponse.cmmMsgHeader || {};
    throw new Error(
      `게이트웨이 오류(${header.returnReasonCode}): ${header.returnAuthMsg}`
    );
  }

  const header = parsed.ServiceResult?.msgHeader || {};

  if (String(header.headerCd ?? "") !== "0") {
    throw new Error(
      `API 오류(headerCd=${header.headerCd}): ${header.headerMsg || "메시지 없음"}`
    );
  }

  return {
    items: parsed.ServiceResult.msgBody?.itemList || [],
    remaining: remaining === null ? null : Number(remaining),
  };
}

async function tick() {
  try {
    const { items, remaining } = await fetchOnce();

    fs.appendFileSync(
      OUTPUT_PATH,
      JSON.stringify({ routeId, fetchedAt: new Date().toISOString(), items }) +
        "\n",
      "utf8"
    );

    console.log(
      `[${new Date().toLocaleString("ko-KR")}] 버스 ${items.length}대 저장 (오늘 남은 호출: ${remaining ?? "?"})`
    );

    if (remaining === 0) {
      console.log("일일 호출 한도 소진 - 종료합니다.");
      process.exit(0);
    }
  } catch (error) {
    // 일시적 오류로 수집 전체가 멈추지 않도록 기록만 하고 다음 주기에 재시도
    console.error(`[${new Date().toLocaleString("ko-KR")}] 조회 실패:`, error.message);
  }
}

fs.mkdirSync(OUTPUT_DIR, { recursive: true });
console.log(`노선 ${routeId}를 ${intervalSec}초마다 수집 → ${OUTPUT_PATH}`);
tick();
setInterval(tick, intervalSec * 1000);

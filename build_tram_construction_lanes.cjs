/**
 * 트램 공구별(1~14공구) 차로 변화 정보 정리.
 *
 * 출처: 대전광역시 트램 공식 홈페이지 "공구별 공사정보"
 * (https://www.daejeon.go.kr/djTram/getConstInfo.do?zone=N&menuSeq=7699, N=1~14)
 * - 사용자가 14개 공구 페이지 본문을 그대로 붙여넣어줌(2026-11-14 조회 기준).
 *
 * 각 공구 페이지의 "공사현황(통제구간·통제기간)"에 나오는 "왕복 N차로 중
 * M차로 통제"는 통제기간이 명시된 "공사 중 임시 통제"라서, 트램 개통 후
 * 영구 차로수와 같다고 볼 수 없음. 반면 "주요 공사 내용"에 적힌 교량·
 * 지하화 단면(B=폭, 트램 N차로+일반 N차로)이나 "차로수 유지" 같은 서술은
 * 최종(영구) 구성을 말하는 것으로 봄.
 *
 * laneStatus 분류:
 *  - "maintained": 도로 확장 등으로 기존 일반차로수를 유지한다고 명시(감소 없음)
 *  - "tram_dedicated_tunnel": 트램 전용 지하화 구간 - 기존 지상 도로는 그대로
 *    둔 채 트램만 따로 터널을 파는 것으로 보여 일반차로엔 영향이 거의 없다고 봄
 *  - "final_general_lanes_known": 교량을 "트램 N차로 + 일반 N차로"로 다시
 *    짓는다고 명시 - 최종 일반차로수는 알지만, 공사 전 그 다리의 차로수가
 *    OSM에 태그돼 있지 않아 감소분은 알 수 없음
 *  - "confirmed_reduction": "12차로→10차로"처럼 공사 전/후 차로수가 직접
 *    명시된 경우
 *  - "estimate_needed": 위 네 가지에 해당하지 않는 나머지 전부(14개 공구 중
 *    대부분) - 임시통제 정보만 있고 최종 차로수는 불명, 트램이 편도 1차로씩
 *    (왕복 2차로) 영구 전용궤도로 점유한다는 국내 트램 설계 관행을 기본
 *    가정으로 둠(2017 KDI 보고서 "노면전차는 완전공용" 전제와 같은 맥락)
 */
const fs = require("fs");
const path = require("path");

const ROOT = __dirname;

const ZONES = [
  {
    zone: 1,
    section: "(지선) 연축지구~대덕경찰서",
    lengthKm: 2.3,
    stationIds: [244, 243, 242],
    laneStatus: "estimate_needed",
    note: "동부여성가족원~영진로얄아파트 등 3개 구간 모두 임시통제만 명시(3차로 중 1개 등)",
  },
  {
    zone: 2,
    section: "(지선) 대덕경찰서~한전 대전본부, (본선) 한전 대전본부~중리삼거리",
    lengthKm: 2.3,
    stationIds: [241, 212],
    laneStatus: "estimate_needed",
    note: "하나로병원(왕복7중1), 중리네거리 한밭대로(왕복11중3)·계족로(왕복7중3) 모두 임시통제",
  },
  {
    zone: 3,
    section: "중리삼거리~수정타운아파트",
    lengthKm: 2.6,
    stationIds: [213, 214, 215],
    laneStatus: "estimate_needed",
    note: "농수산오거리(왕복7중1), 증산도교육문화회관~중리지구대(왕복10중3~4) 임시통제",
  },
  {
    zone: 4,
    section: "수정타운아파트~둔산경찰서",
    lengthKm: 1.9,
    stationIds: [216, 217, 218],
    laneStatus: "maintained",
    note: "가로변 녹지공간 활용해 도로 확장(2차로) → 한밭대로 현행과 같이 차로수 유지(명시)",
  },
  {
    zone: 5,
    section: "둔산경찰서~국립중앙과학관",
    lengthKm: 2.0,
    stationIds: [219, 220, 221],
    laneStatus: "estimate_needed",
    note: "탄동천교(트램전용교량, 기존 도로와 분리돼 일반차로 영향 없음)만 확정, 선사유적네거리~대덕대교네거리(왕복8중3~4)는 임시통제",
  },
  {
    zone: 6,
    section: "국립중앙과학관~다솔아파트",
    lengthKm: 3.3,
    stationIds: [222, 223],
    laneStatus: "estimate_needed",
    note: "도로정비 3~4차로/4차로 서술이 최종인지 불명확, 카이스트교·금강유역환경청 구간은 임시통제(편도3중1)",
  },
  {
    zone: 7,
    section: "다솔아파트~상대지하차도",
    lengthKm: 2.6,
    stationIds: [224, 225, 226, 227],
    laneStatus: "confirmed_reduction",
    confirmedReductionLanes: 2,
    note: "도안5단지네거리~상대지하차도 구간 '중앙차로 2차선 부분통제(12차로→10차로)'로 전/후 차로수 직접 명시. 온천교(왕복10중4)는 임시통제",
  },
  {
    zone: 8,
    section: "상대지하차도~봉우재네거리",
    lengthKm: 4.3,
    stationIds: [228, 229, 230, 231, 232],
    laneStatus: "estimate_needed",
    note: "공사현황(통제) 정보 자체가 없음",
  },
  {
    zone: 9,
    section: "(본선) 봉우재네거리~가수원교, (지선) 관저네거리~진잠네거리",
    lengthKm: 3.4,
    stationIds: [233, 234, 235, 245],
    laneStatus: "estimate_needed",
    note: "구봉중삼거리~진잠네거리(왕복8~9중2), 느리울네거리~가수원네거리(왕복9~10중2) 모두 임시통제",
  },
  {
    zone: 10,
    section: "가수원교~서부교육지원청",
    lengthKm: 2.1,
    stationIds: [236, 237],
    laneStatus: "tram_dedicated_tunnel",
    note: "불티고개 지하화 L=560m, B=10m(트램 2차로) - 트램 전용 터널. 정림삼거리~도마삼거리(양방향4차로)는 임시통제",
  },
  {
    zone: 11,
    section: "서부교육지원청~버드내네거리",
    lengthKm: 1.0,
    stationIds: [238],
    laneStatus: "final_general_lanes_known",
    finalGeneralLanes: 6,
    note: "유등교 재가설 L=170m, B=42m(트램 2차로+일반 6차로) - 최종 일반차로 6개는 확정, 기존 대비 감소분은 OSM에 유등교 lanes 태그가 없어 불명",
  },
  {
    zone: 12,
    section: "버드내네거리~보문교",
    lengthKm: 4.7,
    stationIds: [239, 240, 201, 202, 203, 204],
    laneStatus: "tram_dedicated_tunnel",
    note: "서대전육교 지하화(B=36~46m, 트램2차로+일반6차로)·테미고개 지하화(B=10m, 트램2차로) 모두 트램 전용 신설 구조물",
  },
  {
    zone: 13,
    section: "보문교~우송대학교",
    lengthKm: 4.1,
    stationIds: [205, 206, 207, 208, 209],
    laneStatus: "tram_dedicated_tunnel",
    note: "대전역 지하차도 종점부(B=10m, 트램2차로)·대동교 개축(B=29m, 트램2차로+일반4차로) 모두 트램 전용/명시된 최종 단면",
  },
  {
    zone: 14,
    section: "우송대학교~한전 대전본부",
    lengthKm: 2.2,
    stationIds: [210, 211],
    laneStatus: "tram_dedicated_tunnel",
    note: "자양고개 지하화 L=335m, B=10m(트램 2차로) - 트램 전용 신설 구조물. 우송삼거리~가양네거리(왕복4중1)는 임시통제",
  },
];

// 역세권 모델(build_tram_ridership.cjs)에서 바로 쓸 수 있도록 역 단위로 펼침.
// estimate_needed/final_general_lanes_known처럼 기존 차로수를 모르는 경우
// lanesReducedEstimate는 null - 호출 쪽에서 "편도 1차로(왕복 2차로)" 등
// 자체 가정을 적용하도록 열어둠.
function buildStationIndex() {
  const byStationId = {};
  for (const z of ZONES) {
    for (const stationId of z.stationIds) {
      byStationId[stationId] = {
        zone: z.zone,
        laneStatus: z.laneStatus,
        confirmedReductionLanes: z.confirmedReductionLanes ?? null,
        finalGeneralLanes: z.finalGeneralLanes ?? null,
      };
    }
  }
  return byStationId;
}

function main() {
  const byStationId = buildStationIndex();
  const statusCounts = {};
  for (const z of ZONES) statusCounts[z.laneStatus] = (statusCounts[z.laneStatus] || 0) + z.stationIds.length;

  const out = {
    source: "https://www.daejeon.go.kr/djTram/getConstInfo.do?menuSeq=7699 (1~14공구, 2026-11-14 조회)",
    note: "laneStatus 분류 기준은 파일 상단 주석 참고. estimate_needed/final_general_lanes_known는 공사 전 차로수가 불명확함.",
    laneStatusStationCounts: statusCounts,
    zones: ZONES,
    byStationId,
  };

  const outPath = path.join(ROOT, "public/data/tram/tram_construction_lanes.json");
  fs.writeFileSync(outPath, JSON.stringify(out, null, 2));
  console.log(`저장: ${outPath}`);
  console.log("역 개수:", Object.keys(byStationId).length, "(전체 45개여야 함)");
  console.log("laneStatus별 역 수:", statusCounts);
}

main();

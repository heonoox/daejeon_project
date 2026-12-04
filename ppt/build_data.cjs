// 사용 데이터 1장: 원본 → 파생 → 정적·동적 분석.  실행: NODE_PATH=<pptxgenjs> node ppt/build_data.cjs
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/e93c29a1-ce0d-4b8c-a47c-a07f8457ffd8_8930bb7a-4f1a-4d3e-9921-e978842a9bf0/pptx/scripts/apply_theme.js");

const OUT = process.argv[2] || "ppt/03_사용데이터.pptx";
const THEME = {  // build_plan.cjs와 같은 테마
  name: "RingSpoke Daejeon", headFontFace: "Malgun Gothic", bodyFontFace: "Malgun Gothic",
  colors: { dk1: "1B2430", lt1: "FFFFFF", dk2: "12355B", lt2: "EEF3F7", accent1: "1F6F8B", accent2: "F28C28", accent3: "7A8A99",
            accent4: "C0392B", accent5: "2E8B57", accent6: "9BB7C9", hlink: "1F6F8B", folHlink: "12355B" },
};
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "링앤스포크 대전 - 사용 데이터";
const C = pres.SchemeColor;
const T = (s, text, o) => s.addText(text, Object.assign({ isTextBox: true, margin: 0, fontSize: 13, color: C.text1, valign: "top" }, o));
const box = (s, x, y, w, h, fill, line) => s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: line || { type: "none" } });

const s = pres.addSlide();
s.background = { color: C.background1 };
T(s, "같은 데이터로 정적·동적 분석을 했다", { x: 0.5, y: 0.3, w: 12.3, h: 0.6, fontSize: 26, bold: true, color: C.text2, valign: "middle" });
T(s, "원본 24종 → 파생 데이터 → 정적·동적에 똑같이 넣어 교차검증   (● 사용, ○ 검증·비교에만)", { x: 0.5, y: 0.9, w: 12.3, h: 0.35, fontSize: 14, color: C.accent3 });

const L = [  // [데이터, 출처, 정적, 동적]
  ["집계구 인구·65세 이상", "통계청 SGIS 2024", "●", "●"],
  ["집계구 종사자", "통계청 SGIS 2024", "●", "●"],
  ["행정동 경계", "국가데이터처, admdongkor", "●", "●"],
  ["병원 58·복지관 101·전통시장 55곳", "건강보험심사평가원, 대전시", "●", "●"],
  ["버스 노선·정류장·배차", "공공데이터포털 버스노선정보", "●", "●"],
  ["버스 정류장 승하차·환승 (평일 14일)", "대전교통포털", "●", "●"],
  ["버스 차내 재차인원", "대전교통포털", "●", "○"],
  ["버스 정류장 구간 속도 (15분)", "대전교통포털", "●", "○"],
  ["버스 등록정보 (1,879대)", "공공데이터포털", "●", ""],
  ["버스 운행 시각", "KTDB GTFS (2025.3)", "", "●"],
  ["지하철 역·열차 시각표·역간 시간", "조사서, KRIC, 대전역 안내판", "●", "●"],
  ["지하철 역별 승하차 (304일)", "대전교통공사", "●", "●"],
];
const R = [
  ["지하철 연령별(노인) 승차", "대전교통포털", "", "●"],
  ["트램 정거장·노선·배차 8분·22 km/h", "직접 제작, 대전시·기본계획", "●", "●"],
  ["도로망·보도·철도 선형", "OpenStreetMap", "●", "●"],
  ["표준노드링크 (차로)", "국가교통정보센터", "●", ""],
  ["VDS 구간 교통량·속도", "대전시 VDS (2022)", "○", "●"],
  ["교차로 67곳 교통량", "2025 대전 교통현황조사", "", "●"],
  ["승용차 하루 대수", "대전 교통빅데이터(tportal)", "", "●"],
  ["승용차 OD·교통존", "KTDB 2024", "", "●"],
  ["신호 현시", "UTIC 신호 개방 데이터", "", "●"],
  ["제한속도", "안전속도 5030", "", "●"],
  ["간선도로·버스 속도 (2017)", "대전시 교통량 조사", "", "○"],
  ["하루 통행·수단 분담", "2030 도시교통정비 기본계획", "", "○"],
];
const hdr = ["데이터", "출처", "정적", "동적"].map((t, j) => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.text2 }, align: j > 1 ? "center" : "left" } }));
const rows = (D) => [hdr, ...D.map((r, i) => r.map((t, j) => ({ text: t, options: { fill: { color: i % 2 ? C.background1 : C.background2 }, align: j > 1 ? "center" : "left", color: j > 1 ? C.accent1 : C.text1, bold: j > 1 } })))];
const opt = (x) => ({ x, y: 1.4, w: 6.05, colW: [2.75, 2.2, 0.55, 0.55], rowH: 0.3, fontSize: 10.5, fontFace: "Malgun Gothic", margin: [0, 0.06, 0, 0.06], valign: "middle", border: { type: "none" } });
s.addTable(rows(L), opt(0.5));
s.addTable(rows(R), opt(6.78));

// 파생 데이터
box(s, 0.5, 5.4, 12.33, 1.3, C.background1, { color: C.accent2, width: 1.25 });
T(s, "파생 데이터\n(우리가 계산 →\n정적·동적 둘 다)", { x: 0.65, y: 5.45, w: 1.75, h: 1.2, fontSize: 12.5, bold: true, color: C.accent2, valign: "middle" });
const der = [["89,813명/일", "트램 이용 예상"], ["노선 안 OD", "승하차로 추정한 승객 출발·도착"], ["1,030대", "노선별 버스 대수 (1,094 − 예비 64)"],
             ["57·474·305명", "정원 (버스·지하철·트램)"], ["노인 비율", "동·역·시간대별 노약자 판정"], ["대상 3개 동", "고령·철도 접근으로 선정"]];
der.forEach(([big, sm], i) => {
  const x = 2.5 + i * 1.71;
  T(s, big, { x, y: 5.58, w: 1.65, h: 0.45, fontSize: 15, bold: true, color: C.text2, valign: "bottom" });
  T(s, sm, { x, y: 6.08, w: 1.62, h: 0.65, fontSize: 10, color: C.text1 });
});
T(s, "링앤스포크 대전 · 8조 팔팔한도시", { x: 0.5, y: 7.05, w: 6, h: 0.3, fontSize: 10, color: C.accent3 });

s.addNotes("분석에는 원본 데이터 24종을 썼습니다. 인구와 종사자는 통계청 SGIS, 병원·복지관·시장은 건강보험심사평가원과 대전시, 버스는 노선 정보와 대전교통포털의 정류장 승하차·재차인원·구간 속도, 지하철은 역별 승하차와 노인 승차, 트램은 대전시 발표 노선과 배차입니다. 오른쪽 아래 승용차 대수와 OD, 교통량, 신호는 도로 정체를 보기 위해 SUMO에만 넣었습니다. 이 원본으로 트램 이용 예상 8만 9천여 명, 노선 안 승객 출발·도착, 노선별 버스 1,030대, 노인 비율을 계산했고 정원은 버스 57, 지하철 474, 트램 305명으로 통일했습니다. 이 파생 데이터를 정적 분석과 SUMO에 똑같이 넣었기 때문에 두 결과를 교차검증할 수 있습니다.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

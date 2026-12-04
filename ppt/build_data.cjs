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
const arrow = (s, x, y) => s.addShape(pres.ShapeType.rightArrow, { x, y, w: 0.3, h: 0.3, fill: { color: C.accent3 }, line: { type: "none" } });

const s = pres.addSlide();
s.background = { color: C.background1 };
T(s, "같은 데이터로 정적·동적 분석을 했다", { x: 0.6, y: 0.35, w: 12, h: 0.7, fontSize: 26, bold: true, color: C.text2, valign: "middle" });
T(s, "실측 원본 → 우리가 계산한 파생 데이터 → 두 분석에 똑같이 넣어 교차검증", { x: 0.6, y: 1.0, w: 12, h: 0.35, fontSize: 15, color: C.accent3 });

// ① 원본
const X1 = 0.6, W1 = 4.4, Y0 = 1.6;
T(s, "원본 데이터", { x: X1, y: Y0, w: W1, h: 0.35, fontSize: 15, bold: true, color: C.accent1 });
const raw = [
  ["버스", "노선·정류장·배차 (버스노선정보 API)\n정류장 승하차·차내 재차 (대전교통포털, 평일 14일)"],
  ["지하철", "역별 승하차 304일 · 연령별(노인) 승차"],
  ["트램", "정거장 45개 · 노선·배차 (대전시 발표자료)"],
  ["인구·지도", "집계구 인구·65세 이상 (SGIS 2024) · 도로망 (OSM)"],
];
raw.forEach(([h, b], i) => {
  const y = Y0 + 0.45 + i * 0.95;
  box(s, X1, y, W1, 0.82, C.background2);
  T(s, h, { x: X1 + 0.15, y: y + 0.1, w: 1.0, h: 0.62, fontSize: 14, bold: true, color: C.text2, valign: "middle" });
  T(s, b, { x: X1 + 1.15, y: y + 0.1, w: W1 - 1.3, h: 0.62, fontSize: 11.5, valign: "middle", lineSpacingMultiple: 1.05 });
});
arrow(s, 5.1, 3.5);

// ② 파생
const X2 = 5.55, W2 = 3.4;
T(s, "파생 데이터 (우리가 계산)", { x: X2, y: Y0, w: W2, h: 0.35, fontSize: 15, bold: true, color: C.accent2 });
const der = [
  ["89,813명/일", "트램 이용 예상 (지하철 원단위 × 역세권 인구 × 현실화 0.58)"],
  ["노선 안 OD", "승하차로 추정한 승객 출발·도착 → 트램 전환 가능 승객"],
  ["1,030대", "노선별 버스 대수 추정 (1,094 − 예비 64)"],
  ["57 · 474 · 305명", "정원 (버스 · 지하철 · 트램, 팀 확정)"],
];
der.forEach(([big, b], i) => {
  const y = Y0 + 0.45 + i * 0.95;
  box(s, X2, y, W2, 0.82, C.background1, { color: C.accent2, width: 1.25 });
  T(s, big, { x: X2 + 0.15, y: y + 0.08, w: W2 - 0.3, h: 0.36, fontSize: 16, bold: true, color: C.accent2 });
  T(s, b, { x: X2 + 0.15, y: y + 0.42, w: W2 - 0.3, h: 0.36, fontSize: 10.5, color: C.text1 });
});
arrow(s, 9.05, 3.5);

// ③ 두 분석
const X3 = 9.5, W3 = 3.23;
box(s, X3, Y0 + 0.45, W3, 1.75, C.accent1);
T(s, "정적 분석", { x: X3 + 0.2, y: Y0 + 0.58, w: W3 - 0.4, h: 0.4, fontSize: 17, bold: true, color: C.background1 });
T(s, "감차 노선·배차, 혼잡, 정원 초과 시 다음 버스·근처 노선·트램", { x: X3 + 0.2, y: Y0 + 1.05, w: W3 - 0.4, h: 1.1, fontSize: 12, color: C.background1, lineSpacingMultiple: 1.1 });
box(s, X3, Y0 + 2.35, W3, 1.77, C.text2);
T(s, "동적 분석 (SUMO)", { x: X3 + 0.2, y: Y0 + 2.48, w: W3 - 0.4, h: 0.4, fontSize: 17, bold: true, color: C.background1 });
T(s, "같은 승객·시간표·정원으로 하루 운행 → 기다림, 환승, 도로 정체", { x: X3 + 0.2, y: Y0 + 2.95, w: W3 - 0.4, h: 1.1, fontSize: 12, color: C.background1, lineSpacingMultiple: 1.1 });

// 동적 전용
box(s, 0.6, 5.95, 12.13, 0.85, C.background2);
T(s, "동적 분석에만 더한 것", { x: 0.8, y: 6.05, w: 2.6, h: 0.65, fontSize: 13, bold: true, color: C.text2, valign: "middle" });
T(s, "버스 출발 시각 (KTDB GTFS) · 열차 시각표 (KRIC) · 승용차 대수 (tportal) · 승용차 OD (KTDB 2024) · 구간 교통량·속도 (VDS) · 교차로 67곳 교통량 (2025 교통현황조사) · 신호 현시 (UTIC) · 안전속도 5030",
  { x: 3.4, y: 6.05, w: 9.15, h: 0.65, fontSize: 11.5, valign: "middle", lineSpacingMultiple: 1.05 });
T(s, "링앤스포크 대전 · 8조 팔팔한도시", { x: 0.6, y: 7.05, w: 6, h: 0.3, fontSize: 10, color: C.accent3 });

s.addNotes("우리 분석은 실측 원본 데이터에서 시작합니다. 버스는 노선·배차와 대전교통포털의 정류장 승하차, 차내 재차인원을, 지하철은 역별 승하차와 노인 승차 비율을, 트램은 정거장과 대전시 발표 배차를, 인구는 SGIS 집계구 65세 이상 인구를 썼습니다. 이걸로 트램 하루 이용 예상 8만 9천여 명, 노선 안 승객 출발·도착, 노선별 버스 대수 1,030대를 계산했고, 정원은 버스 57명, 지하철 474명, 트램 305명으로 통일했습니다. 이 데이터를 정적 분석과 SUMO 동적 분석에 똑같이 넣었기 때문에 두 결과를 서로 비교해 검증할 수 있습니다. 동적 분석에는 도로 정체를 보기 위해 승용차 대수와 교통량, 신호 데이터를 더했습니다.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

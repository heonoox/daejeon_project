const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/e93c29a1-ce0d-4b8c-a47c-a07f8457ffd8_8930bb7a-4f1a-4d3e-9921-e978842a9bf0/pptx/scripts/apply_theme.js");

const OUT = process.argv[2] || "deck.pptx";
const THEME = {
  name: "RingSpoke Daejeon",
  headFontFace: "Malgun Gothic",
  bodyFontFace: "Malgun Gothic",
  colors: {
    dk1: "1B2430", lt1: "FFFFFF", dk2: "12355B", lt2: "EEF3F7",
    accent1: "1F6F8B", accent2: "F28C28", accent3: "7A8A99",
    accent4: "C0392B", accent5: "2E8B57", accent6: "9BB7C9",
    hlink: "1F6F8B", folHlink: "12355B",
  },
};
const H = THEME.colors; // hex, for hex-only options (charts)

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "링앤스포크 대전";
pres.author = "8조 팔팔한도시";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.0, w: 11.7, h: 1.4, fontSize: 44, bold: true, color: C.background1, valign: "middle", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.5, w: 11.7, h: 1.2, fontSize: 20, color: C.accent6, valign: "top", align: "left" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 10.1, h: 0.9, fontSize: 26, bold: true, color: C.text2, valign: "middle", align: "left" }, text: "" } },
    { text: { text: "링앤스포크 대전 · 8조 팔팔한도시", options: { x: 0.6, y: 7.05, w: 6, h: 0.3, fontSize: 10, color: C.accent3 } } },
  ],
  slideNumber: { x: 12.2, y: 7.05, w: 0.6, h: 0.3, fontSize: 10, color: C.accent3, align: "right" },
});

const T = (slide, text, o) => slide.addText(text, Object.assign({ isTextBox: true, margin: 0, fontSize: 14, color: C.text1, valign: "top" }, o));

function method(slide, body, source) {
  slide.addShape(pres.ShapeType.roundRect, { objectName: "method-box", x: 0.6, y: 5.35, w: 12.13, h: 1.55, rectRadius: 0.08, fill: { color: C.background2 }, line: { type: "none" } });
  T(slide, "어떻게 계산했나", { x: 0.85, y: 5.45, w: 4, h: 0.3, fontSize: 13, bold: true, color: C.accent1 });
  T(slide, body, { x: 0.85, y: 5.8, w: 11.65, h: 0.8, fontSize: 12, lineSpacingMultiple: 1.1 });
  if (source) T(slide, "출처: " + source, { x: 0.85, y: 6.6, w: 11.65, h: 0.25, fontSize: 10, color: C.accent3 });
}
function stat(slide, x, y, w, big, label, color, size) {
  T(slide, big, { x, y, w, h: 0.75, fontSize: size || 38, bold: true, color: color || C.accent1, valign: "bottom" });
  T(slide, label, { x, y: y + 0.8, w, h: 0.6, fontSize: 13, color: C.text1 });
}
function card(slide, x, y, w, h, head, body, opts = {}) {
  slide.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, fill: { color: opts.fill || C.background2 }, line: opts.dashed ? { color: C.accent3, width: 1.25, dashType: "dash" } : { type: "none" } });
  T(slide, head, { x: x + 0.2, y: y + 0.15, w: w - 0.4, h: 0.4, fontSize: 15, bold: true, color: opts.headColor || C.text2 });
  T(slide, body, { x: x + 0.2, y: y + 0.6, w: w - 0.4, h: h - 0.7, fontSize: 13, lineSpacingMultiple: 1.1 });
}
function circleNum(slide, x, y, n, color) {
  slide.addText(String(n), { isTextBox: true, x, y, w: 0.5, h: 0.5, shape: pres.ShapeType.ellipse, fill: { color: color || C.accent1 }, color: C.background1, bold: true, fontSize: 14, align: "center", valign: "middle", margin: 0 });
}
const chartBase = (title) => ({
  showTitle: true, title, titleFontSize: 13, titleColor: H.dk2, titleFontFace: "+mn-lt",
  catAxisLabelColor: H.dk1, valAxisLabelColor: H.accent3, catAxisLabelFontSize: 12, valAxisLabelFontSize: 10,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt",
  valGridLine: { color: "DDE3E8", size: 0.5 }, catGridLine: { style: "none" },
  showValue: true, dataLabelFontSize: 11, dataLabelColor: H.dk1,
});
const add = (master, section) => pres.addSlide({ masterName: master, sectionTitle: section });

// ---------- 1. 표지 ----------
pres.addSection({ title: "도입" });
let s = add("DARK", "도입");
s.addText("링앤스포크 대전", { placeholder: "title" });
s.addText("트램 개통에 맞춘 노약자 지선 버스\n실제 시간표·인구 데이터로 본 효과", { placeholder: "body" });
T(s, "스마트시티 문제해결 · 8조 팔팔한도시 · 김지환 도현종 임서윤 정헌욱 · 2026.12.09", { x: 0.8, y: 6.3, w: 11.7, h: 0.4, fontSize: 14, color: C.background1 });
s.addNotes("링(Ring) = 트램 2호선 순환선, 스포크(Spoke) = 동네와 트램역을 잇는 지선. 주제: 트램과 겹치는 버스(102·605번)를 줄이고, 그 버스로 고령 인구가 많은 동네와 트램역을 잇는 지선을 만드는 개편안과 효과 검증.");

// ---------- 목차 ----------
s = add("CONTENT", "도입");
s.addText("목차", { placeholder: "title" });
const toc = [
  ["01", "문제 제기", "트램과 겹치는 버스 102·605 · 노인이 많은 동은 트램역에서 멀다", "3–4", true],
  ["02", "개편안", "102·605 감차 → 남는 13대로 지선 3개 · 시나리오 ①②③", "5", true],
  ["03", "사용 데이터", "인구·시설 · 버스·지하철·트램 시간표 · 실측 속도·승객", "6", true],
  ["04", "진행 방향", "정적 → 한계 → SUMO → 교차검증, 지표별로 무엇을 재나", "7", true],
  ["05", "정적 분석", "트램 이용객 · 노인 병원·복지관·시장까지 시간 · 82개 동 형평성", "8–10", true],
  ["06", "정적 분석 한계", "대기·환승·혼잡·정체·선택을 모른다 (질문 H1~H5)", "11", true],
  ["07", "동적 SUMO 시뮬레이션", "가상 대전 구축과 실측 검증", "추가 예정", false],
  ["08", "결과", "노인 이동·환승 대기 · 102·605와 트램 혼잡 · 도로", "추가 예정", false],
  ["09", "교차검증", "같은 질문, 정적 vs SUMO 3쌍", "추가 예정", false],
  ["10", "결론 및 한계", "같은 버스, 다른 구조 · 한계와 제언", "추가 예정", false],
];
toc.forEach(([n, h, b, pg, on], i) => {
  const y = 1.3 + i * 0.555;
  T(s, n, { x: 0.8, y, w: 0.8, h: 0.48, fontSize: 20, bold: true, color: on ? C.accent2 : C.accent6, valign: "middle" });
  T(s, h, { x: 1.6, y, w: 3.6, h: 0.48, fontSize: 17, bold: true, color: on ? C.text2 : C.accent6, valign: "middle" });
  T(s, b, { x: 5.2, y, w: 6.2, h: 0.48, fontSize: 13, color: on ? C.text1 : C.accent6, valign: "middle" });
  T(s, pg, { x: 11.4, y, w: 1.33, h: 0.48, fontSize: 12, color: on ? C.accent1 : C.accent6, align: "right", valign: "middle" });
  if (i < toc.length - 1) s.addShape(pres.ShapeType.line, { x: 0.8, y: y + 0.515, w: 11.93, h: 0, line: { color: "E1E6EA", width: 0.75 } });
});
s.addNotes("노인 중심 흐름: 왜(01) → 무엇을 바꾸나(02) → 무엇으로(03) → 어떻게(04) → 정적 분석(05) → 정적이 모르는 것(06) → SUMO(07) → 결과(08) → 두 방법 비교(09) → 결론(10). 07~10은 SUMO 결과가 나오면 추가.");

// ---------- 2. 이론 ----------
s = add("CONTENT", "도입");
s.addText("대중교통은 약자에게 기회를 주지만, 모든 길을 갈 수는 없다", { placeholder: "title" });
const meanings = [
  ["사회경제적 약자에게 기회", "차가 없는 노인도 병원·복지관·시장에 닿게 한다"],
  ["효과의 균등 분배", "교통 개선의 효과를 사회 구성원에게 고르게 나눈다"],
  ["경제활동 참여 확대", "갈 수 있는 곳이 늘면 사회·경제 활동 참여가 늘어난다"],
  ["도시 토지공간 절약", "승용차 도로·주차 공간을 줄인다"],
];
meanings.forEach(([h, b], i) => {
  const y = 1.55 + i * 0.95;
  circleNum(s, 0.7, y + 0.05, i + 1);
  T(s, h, { x: 1.4, y, w: 5.6, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
  T(s, b, { x: 1.4, y: y + 0.42, w: 5.6, h: 0.4, fontSize: 13 });
});
s.addShape(pres.ShapeType.roundRect, { x: 7.4, y: 1.55, w: 5.33, h: 3.75, rectRadius: 0.1, fill: { color: C.text2 }, line: { type: "none" } });
T(s, "그러나", { x: 7.7, y: 1.75, w: 4.8, h: 0.4, fontSize: 15, bold: true, color: C.accent2 });
T(s, "모든 이동 경로를 대중교통으로 잇는 것은 비용 때문에 현실적으로 불가능하다", { x: 7.7, y: 2.2, w: 4.8, h: 0.9, fontSize: 15, color: C.background1 });
T(s, "그래서", { x: 7.7, y: 3.2, w: 4.8, h: 0.4, fontSize: 15, bold: true, color: C.accent2 });
T(s, "도심집약적·위계적 구조\n간선(트램) + 지선(피더 버스)\n= 링앤스포크", { x: 7.7, y: 3.65, w: 4.8, h: 1.4, fontSize: 18, bold: true, color: C.background1 });
T(s, "출처: 김지수 강사, 「어떤 도시가 이동이 편리한 도시인가」 강의 내용 정리", { x: 0.6, y: 5.6, w: 12, h: 0.3, fontSize: 11, color: C.accent3 });
s.addNotes("강사님 요약: 이동이 편리한 도시는 경제적 기회가 다양한 도시. 대중교통은 경제 참여 계층을 확대. 교통망의 공급보다 도시 구조가 더 중요하고, 도심집약적·위계적 도시구조가 필요. 우리 프로젝트는 새 도로·새 버스 없이 기존 버스를 재배치해 위계 구조를 만드는 안이다.");

// ---------- 3. 대전 도시구조 ----------
s = add("CONTENT", "도입");
s.addText("트램은 노인 절반을 덮지만, 나머지 절반은 여전히 역에서 멀다", { placeholder: "title" });
stat(s, 0.6, 1.4, 5.6, "21% → 50%", "철도역 692 m 안에 사는 인구 (지하철만 → 트램 포함)");
stat(s, 0.6, 3.05, 5.6, "노인 49%", "트램이 개통해도 철도역 692 m 밖에 사는 노인 비율 → 지선이 필요한 사람들", C.accent2);
s.addChart(pres.ChartType.bar, [{ name: "65세 이상 비율(%)", labels: ["산성동", "내동", "진잠동", "대전 평균"], values: [27.9, 20.5, 18.4, 17.8] }],
  Object.assign(chartBase("트램에서 먼 고령 동 3곳 — 65세 이상 비율 (%)"), { x: 6.6, y: 1.35, w: 6.1, h: 3.85, barDir: "col", chartColors: [H.accent1], showLegend: false, valAxisMinVal: 0, valAxisMaxVal: 30, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0" }));
method(s, "SGIS 2024 집계구 인구(총인구·65세 이상). 역세권 = 지하철·트램 역 반경 692 m 안 집계구 인구 ÷ 전체(노인도 같은 방식, 트램 포함 시 51.1% → 밖 48.9%). 노인 비율 = 동별 65세 이상 ÷ 총인구. 대상 동 = 트램에서 멀고 노인 비율이 높은 동(2번 파트 선정).", "통계청 SGIS 2024, 정적분석2 5장 D");
s.addNotes("트램이 들어오면 철도역 도보권(692 m)이 인구 기준 21.4% → 49.7%로 넓어지고 노인은 51.1%. 즉 트램은 노인에게 불리한 노선이 아니다. 문제는 나머지 절반, 특히 외곽 고령 동.");

// ---------- 4. 개편안 ----------
pres.addSection({ title: "해법" });
s = add("CONTENT", "해법");
s.addText("트램과 겹치는 버스를 줄여, 그 버스로 지선을 만든다", { placeholder: "title" });
card(s, 0.6, 1.45, 3.4, 1.6, "102번  8분 → 12분", "트램 근처 정류장 59%\n연속 겹침 8.5 km\n남는 버스 약 8대");
card(s, 0.6, 3.25, 3.4, 1.6, "605번  11분 → 16분", "트램 근처 정류장 61%\n연속 겹침 7.1 km\n남는 버스 약 5대");
s.addShape(pres.ShapeType.rightArrow, { x: 4.15, y: 2.85, w: 0.7, h: 0.6, fill: { color: C.accent3 }, line: { type: "none" } });
s.addText([{ text: "13대", options: { fontSize: 34, bold: true, breakLine: true } }, { text: "남는 버스", options: { fontSize: 13 } }],
  { isTextBox: true, x: 5.0, y: 2.25, w: 1.8, h: 1.8, shape: pres.ShapeType.ellipse, fill: { color: C.accent2 }, color: C.background1, align: "center", valign: "middle", margin: 0 });
s.addShape(pres.ShapeType.rightArrow, { x: 6.95, y: 2.85, w: 0.7, h: 0.6, fill: { color: C.accent3 }, line: { type: "none" } });
const hdr = (t) => ({ text: t, options: { bold: true, color: H.lt1, fill: { color: H.dk2 } } });
s.addTable([
  [hdr("지선"), hdr("정류장"), hdr("종점(트램)"), hdr("길이"), hdr("배차"), hdr("버스")],
  ["내동", "6곳", "도마네거리", "5.3 km", "16분", "4대"],
  ["산성동", "6곳", "버드내네거리", "10.3 km", "24분", "4대"],
  ["진잠동", "4곳", "관저네거리", "9.4 km", "24분", "4대"],
  [{ text: "합계", options: { bold: true } }, "", "", "", "", { text: "12대", options: { bold: true } }],
], { x: 7.8, y: 1.6, w: 4.93, colW: [0.85, 0.75, 1.23, 0.8, 0.65, 0.65], fontSize: 12, fontFace: "Malgun Gothic", color: H.dk1, border: { type: "solid", pt: 0.5, color: "D5DCE2" }, rowH: 0.42, align: "center", valign: "middle" });
T(s, "새 버스 구입 없음 · 노선은 없애지 않고 배차만 조정", { x: 7.8, y: 3.95, w: 4.93, h: 0.4, fontSize: 14, bold: true, color: C.accent5 });
method(s, "필요 버스 = 한 바퀴 시간 ÷ 배차. 지선 배차 16·24분은 트램 본선 첨두 배차 8분(2호선 기본계획)의 2·3배라 시간표를 맞추기 쉽다. 트램 근처 = 정류장에서 트램 선형까지 300 m 이내. 102·605 = 140여 개 노선의 트램 겹침을 검증한 뒤 가장 많이 겹치는 두 노선 선정.", "중간 회의록(11/24) 4-1·4-2, 대전 버스노선정보 API, 대전도시철도 2호선 기본계획(변경, 2024.05)");
s.addNotes("주의: 트램 근처 기준이 회의록(300 m, 102번 59%·605번 61%)과 팀 파일(692 m, 102번 약 52%·605번 45~62%)이 다르다. 발표 전에 하나로 통일할 것.");

// ---------- 5-1. 사용한 데이터 ----------
pres.addSection({ title: "데이터와 진행 방향" });
s = add("CONTENT", "데이터와 진행 방향");
s.addText("사용한 데이터 — 공공·실측 자료, 가정은 따로 표시", { placeholder: "title" });
s.addTable([
  [hdr("데이터"), hdr("무엇에 썼나"), hdr("출처"), hdr("기준")],
  ["집계구 인구·65세 이상", "노인 출발지, 고령 동 선정, 역세권 인구", "통계청 SGIS 성연령별인구", "2024"],
  ["집계구 종사자 수", "트램 수요 계산 (역세권 종사자)", "통계청 SGIS 사업체 현황", "2024"],
  ["버스 노선·정류장·배차", "대중교통망, 대기시간(배차 ÷ 2)", "공공데이터포털 대전 버스노선정보 API", "2026"],
  ["버스 정류장 구간 속도", "버스 탑승시간 (125개 노선)", "대전교통포털 버스통행속도(정류장별)", "평일 08·18시"],
  ["버스 정류장별 승차", "트램 수요의 버스 중첩 승객", "대전교통포털 정류장별 승하차", "2026.10 평일"],
  ["지하철 역·역간 시간·시각표", "지하철 탑승·대기, 트램 수요 원단위", "KRIC 레일포털, 대전교통공사 역별 승차", "2026"],
  ["트램 정거장·노선·배차·속도", "트램 45개 역, 8분 배차, 22.06 km/h", "대전시 2호선 기본계획(변경), 트램 발표자료", "2024.05"],
  ["병원·복지관·전통시장", "노인 목적지: 병원급 58·복지관 101·시장 55곳", "건강보험심사평가원, 대전시 복지시설·전통시장 현황", "2022~2026"],
  ["국내 경전철 예측·실적", "트램 수요 현실화 계수 0.5785", "언론 보도, 신림선 공식 홈페이지", "2024~2026"],
  ["102·605 감차, 지선 시간표", "시나리오 ②③ 입력", "팀 1번 파트 (11/24 회의록, 11/29 시간표)", "—"],
], { x: 0.6, y: 1.4, w: 12.13, colW: [2.75, 3.6, 4.2, 1.58], fontSize: 11, fontFace: "Malgun Gothic", color: H.dk1, border: { type: "solid", pt: 0.5, color: "D5DCE2" }, rowH: 0.37, valign: "middle" });
T(s, "가정: 걷기 일반 1.2 m/s · 노약자 0.9 m/s, 실제 걷는 거리 = 직선 × 1.3, 정류장까지 최대 1,000 m, 환승 걷기 최대 300 m, 대기 = 배차의 절반", { x: 0.6, y: 5.75, w: 12.1, h: 0.6, fontSize: 13, bold: true, color: C.accent1 });
T(s, "파일 경로와 API 이름은 부록 2", { x: 0.6, y: 6.45, w: 12.1, h: 0.3, fontSize: 11, color: C.accent3 });
s.addNotes("모든 결과는 이 데이터와 가정에서 나온다. 실측이 아닌 것은 세 가지: 트램 수요(개통 전이라 추정), 걷기 속도·우회 계수(일반적인 값), 지선 시간표(팀 설계안).");

// ---------- 5. 진행 방법 ----------
s = add("CONTENT", "데이터와 진행 방향");
s.addText("진행 방향 — 정적으로 가능성을 찾고, SUMO로 실제 움직임을 확인한다", { placeholder: "title" });
const flow = [["정적 분석", "시간표대로 다니면\n노인이 몇 분에 닿나"], ["한계", "대기·환승·혼잡·\n정체·선택을 모른다"], ["SUMO 시뮬레이션", "사람·버스·차가\n실제로 움직이면"], ["교차검증", "두 결과가 같은\n방향인가"]];
flow.forEach(([h, b], i) => {
  const x = 0.6 + i * 3.1;
  s.addText(h, { isTextBox: true, x, y: 1.5, w: 2.9, h: 0.75, shape: pres.ShapeType.chevron, fill: { color: i === 1 ? C.accent2 : C.accent1 }, color: C.background1, fontSize: 15, bold: true, align: "center", valign: "middle", margin: 0 });
  T(s, b, { x: x + 0.2, y: 2.35, w: 2.6, h: 0.75, fontSize: 13, align: "center" });
});
const scen = [["① 현재", "트램 2호선 개통\n+ 지금 버스 노선·배차"], ["② 지선 + 감차", "102·605 감차\n+ 지선 3개"], ["③ ② + 시간 맞춤", "지선이 트램 출발\n3분 전에 도착"]];
scen.forEach(([h, b], i) => card(s, 0.6 + i * 4.1, 3.35, 3.85, 1.55, h, b, { headColor: C.accent1 }));
T(s, "세 시나리오 모두 같은 인구·시설·시간표·속도를 쓰고 버스 정책만 바꾼다 → 결과 차이 = 버스 정책의 효과", { x: 0.6, y: 5.2, w: 12.1, h: 0.4, fontSize: 13, color: C.accent3 });
s.addNotes("시나리오 정의는 중간 회의록(11/24)과 같다. 트램은 아직 개통 전이라 ①에도 트램 2호선이 포함된다. 정적 분석 = 시간표와 실측 속도로 '갈 수 있는 시간'을 계산하는 방법. 혼잡·정체·정시성은 반영되지 않는다(13장 한계).");

// ---------- 6. 트램 수요 ----------
pres.addSection({ title: "정적 분석 결과" });
s = add("CONTENT", "정적 분석 결과");
s.addText("트램 하루 약 9만 명 — 국내 경전철 실적만큼 낮춰 잡았다", { placeholder: "title" });
T(s, "89,813", { x: 0.6, y: 1.5, w: 5, h: 1.0, fontSize: 60, bold: true, color: C.accent2, valign: "bottom" });
T(s, "명/일 · 트램 2호선 45개 역 합계(현실적 추정)", { x: 0.6, y: 2.55, w: 5, h: 0.4, fontSize: 14 });
T(s, "낙관적 추정은 공식 예측과 1.8% 차이로 거의 같았다. 그러나 국내 경전철은 실제 이용이 개통 전 예측의 약 58%였기 때문에 그만큼 낮췄다.", { x: 0.6, y: 3.15, w: 5.2, h: 1.6, fontSize: 14, lineSpacingMultiple: 1.15 });
s.addChart(pres.ChartType.bar, [{ name: "명/일", labels: ["낙관적 추정", "2호선 공식 예측(EMME4)", "현실적 추정 (× 0.5785)"], values: [155258, 158074, 89813] }],
  Object.assign(chartBase("하루 이용객 (명)"), { x: 6.2, y: 1.35, w: 6.5, h: 3.85, barDir: "bar", chartColors: [H.accent6, H.accent6, H.accent2], showLegend: false, dataLabelPosition: "outEnd", dataLabelFormatCode: "#,##0", valAxisHidden: true, valGridLine: { style: "none" } }));
method(s, "① 지하철 1호선 22개 역의 '역세권 인구 + 종사자 대비 실측 승차' 비율을 트램 45개 역에 적용  ② 역 300 m 안 버스정류장 매개중심성으로 최대 +30%  ③ 트램과 겹치는 버스가 역 주변에서 태우는 실측 승차 — ①②와 ③ 중 큰 값만 사용(중복 집계 방지)  ④ 국내 경전철 성공 사례 실제/예측 비율 평균 0.5785(우이신설선 58%, 신림선 57.7%)를 곱함.", "build_tram_ridership.cjs, TRAM_RIDERSHIP_METHODOLOGY.md, 대전도시철도 2호선 기본계획(변경, 2024.05)");
s.addNotes("검증된 수요예측이 아니라 공학적 근사치. 실패 사례(용인 22%, 부산김해 27%)는 데이터가 틀려서가 아니라 '정착에 성공한 트램' 시나리오에 맞지 않아 제외했다. 4건 평균(약 41%)을 쓰면 약 6만 4천 명. 대광위 최소기준(하루 4만 명)은 넘는다.");

// ---------- 7. 노인 생활시설 ----------
s = add("CONTENT", "정적 분석 결과");
s.addText("산성동·진잠동 노인은 병원·복지관·시장이 모두 가까워진다", { placeholder: "title" });
const fl = ["산성 병원", "산성 복지관", "산성 시장", "진잠 병원", "진잠 복지관", "진잠 시장", "내동 병원", "내동 복지관", "내동 시장"];
s.addChart(pres.ChartType.bar, [
  { name: "① 현재", labels: fl, values: [31.7, 25.9, 20.5, 26.1, 32.6, 34.4, 21.1, 13.0, 16.2] },
  { name: "③ 지선 + 감차 + 시간 맞춤", labels: fl, values: [29.6, 24.6, 18.1, 23.7, 30.3, 31.7, 21.5, 13.0, 16.2] },
], Object.assign(chartBase("노인이 가장 가까운 시설까지 걸리는 시간 (분)"), { x: 0.6, y: 1.35, w: 7.4, h: 3.9, barDir: "col", barGrouping: "clustered", chartColors: [H.accent6, H.accent2], showLegend: true, legendPos: "b", legendFontSize: 11, legendFontFace: "+mn-lt", valAxisMinVal: 0, valAxisMaxVal: 40, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 8, catAxisLabelFontSize: 10 }));
stat(s, 8.4, 1.35, 4.3, "1.3~2.7분 ↓", "산성동·진잠동, 시설 6곳 모두 단축 (5~12%)", C.accent2, 30);
stat(s, 8.4, 2.65, 4.3, "②만으로 대부분", "지선 + 감차만 해도 대부분 줄고, 시간 맞춤(③)은 최대 0.4분 더", undefined, 30);
stat(s, 8.4, 3.95, 4.3, "내동 거의 그대로", "지금도 직행 버스가 있음. 병원은 +0.4분 (102·605 감차)", C.accent3, 30);
method(s, "배차 기반 최단경로(걷기 + 대기 + 탑승 + 환승). 출발 = 동 안 800 m 격자를 노인 인구로 가중, 도착 = 가장 가까운 시설(병원급 이상 58곳, 노인·종합사회복지관 101곳, 전통시장 55곳). 노인 걷기 0.9 m/s, 실제 거리 = 직선 × 1.3, 대기 = 배차의 절반. 버스 = 교통포털 08시 구간 실측 속도, 지하철 = 공식 역간 시간, 트램 = 22.06 km/h.", "정적분석2 4장 B, 건강보험심사평가원·대전시 복지시설·전통시장 현황");
s.addNotes("②(지선 + 감차)만 해도 산성동 병원 31.7→30.0분, 진잠동 26.1→23.7분처럼 대부분 줄어든다. 동네 의원·경로당은 넣지 않았다(넣으면 모든 동에서 시간이 짧아지고 차이는 더 작아진다). 출근 시간도 산성동 −3.4분, 진잠동 −2.9분 줄지만 노인 중심 발표라 생활시설을 앞세운다.");

// ---------- 형평성 (생활시설) ----------
s = add("CONTENT", "정적 분석 결과");
s.addText("대전 노인 전체로는 사실상 그대로, 빨라지는 곳은 노인이 많은 외곽 동", { placeholder: "title" });
s.addTable([
  [hdr("시설"), hdr("① 대전 노인 평균"), hdr("③ 평균"), hdr("빨라진 동"), hdr("느려진 동"), hdr("그대로")],
  ["병원급 이상", "20.28분", "20.25분", "2", "10", "70"],
  ["복지관", "16.65분", "16.61분", "2", "4", "76"],
  ["전통시장", "19.33분", "19.29분", "2", "13", "67"],
], { x: 0.6, y: 1.45, w: 7.3, colW: [1.5, 1.6, 1.1, 1.0, 1.0, 1.1], fontSize: 12, fontFace: "Malgun Gothic", color: H.dk1, border: { type: "solid", pt: 0.5, color: "D5DCE2" }, rowH: 0.4, align: "center", valign: "middle" });
T(s, "82개 동 기준. 그대로 = 변화 3초 이내. 빨라진 2곳 = 산성동·진잠동", { x: 0.6, y: 3.12, w: 7.3, h: 0.3, fontSize: 11, color: C.accent3 });
s.addTable([
  [hdr("병원까지"), hdr("지금 (①)"), hdr("개편안 변화 (①→③)")],
  ["노인 비율 상위 25% 동", "28.8분", { text: "−0.10분", options: { color: H.accent5, bold: true } }],
  ["노인 비율 하위 25% 동", "20.0분", { text: "+0.06분", options: { color: H.accent4, bold: true } }],
], { x: 0.6, y: 3.6, w: 7.3, colW: [2.9, 1.9, 2.5], fontSize: 12, fontFace: "Malgun Gothic", color: H.dk1, border: { type: "solid", pt: 0.5, color: "D5DCE2" }, rowH: 0.4, align: "center", valign: "middle" });
stat(s, 8.3, 1.35, 4.4, "약 2초 ↓", "대전 노인 평균, 병원·복지관·시장 모두 (−0.03~−0.04분)", C.accent1, 30);
stat(s, 8.3, 2.65, 4.4, "약 9분 더 멀다", "노인이 많은 동은 지금도 병원까지. 개편안은 그쪽으로 조금 기운다", C.accent2, 30);
stat(s, 8.3, 3.95, 4.4, "최대 +1.9분", "느려진 동: 갈마1동 병원, 용전동 복지관 +1.8분 (102·605 노선 동)", C.accent4, 30);
method(s, "82개 동을 800 m 칸으로 나누고, 노인(0.9 m/s)이 가장 가까운 병원급 이상·노인/종합사회복지관·전통시장까지 대중교통 + 걷기로 걸리는 시간을 ① → ③으로 계산(08시 시간표). 칸의 노인 인구로 가중해 동 평균, 대전 평균을 냄. 노인 비율 상위·하위 25% = 82개 동을 65세 이상 비율로 나눈 네 묶음의 양 끝.", "정적분석2 C-3 (static_equity_fac.py → static_equity_fac.json)");
s.addNotes("일자리 기준으로는 75개 동이 조금씩 손해였지만, 노인은 가까운 병원·시장 하나만 가면 되므로 102·605 배차가 늘어도 대부분 다른 노선이나 걷기로 가는 시간이 그대로다. 102·605가 지나는 갈마1동·용전동·학하동의 손해(1~2분)는 숨기지 않고 보여준다.");

// ---------- 정적 분석 한계 ----------
s = add("CONTENT", "정적 분석 결과");
s.addText("정적 분석은 '시간표대로 다니면'을 가정한다 — 그래서 모르는 것", { placeholder: "title" });
const hs = [
  ["H1  대기", "대기 = 배차의 절반으로 고정", "버스가 늦거나 몰려 오면?"],
  ["H2  환승", "지선 → 트램 대기는 이론값 (③은 3분)", "실제로 몇 분 기다리나?"],
  ["H3  혼잡", "정원 개념 없음", "감차한 102·605가 꽉 차 못 타는 사람은?"],
  ["H4  정체", "속도 = 08시 평균 실측으로 고정", "도로가 막히면 지선이 늦어지나?"],
  ["H5  선택", "가장 빠른 경로를 탄다고 가정", "노인이 실제로 지선을 고르나?"],
];
hs.forEach(([h, a, q], i) => {
  const x = 0.6 + i * 2.47;
  s.addShape(pres.ShapeType.roundRect, { x, y: 1.5, w: 2.3, h: 3.4, rectRadius: 0.08, fill: { color: C.background2 }, line: { type: "none" } });
  T(s, h, { x: x + 0.2, y: 1.65, w: 1.9, h: 0.45, fontSize: 17, bold: true, color: C.accent1 });
  T(s, "정적 분석", { x: x + 0.2, y: 2.25, w: 1.9, h: 0.3, fontSize: 11, color: C.accent3 });
  T(s, a, { x: x + 0.2, y: 2.55, w: 1.9, h: 0.9, fontSize: 13 });
  T(s, "알고 싶은 것", { x: x + 0.2, y: 3.5, w: 1.9, h: 0.3, fontSize: 11, color: C.accent3 });
  T(s, q, { x: x + 0.2, y: 3.8, w: 1.9, h: 1.0, fontSize: 13, bold: true, color: C.accent2 });
});
s.addShape(pres.ShapeType.roundRect, { x: 0.6, y: 5.3, w: 12.13, h: 1.0, rectRadius: 0.08, fill: { color: C.text2 }, line: { type: "none" } });
T(s, "→ 사람·버스·승용차가 실제로 움직이는 가상 대전(SUMO)으로 다섯 질문을 확인한다", { x: 0.9, y: 5.3, w: 11.6, h: 1.0, fontSize: 18, bold: true, color: C.background1, valign: "middle" });
s.addNotes("정적 분석의 결과(1.3~2.7분 단축)는 '시간표대로 다니면'이라는 조건이 붙은 숫자다. 이 조건이 깨지는 다섯 가지를 SUMO로 확인한다. 다음 장부터 SUMO.");

// ---------- 부록 ----------
pres.addSection({ title: "부록" });
const tbl = (rows, o) => Object.assign({ x: 0.6, y: 1.45, w: 12.13, fontSize: 12, fontFace: "Malgun Gothic", color: H.dk1, border: { type: "solid", pt: 0.5, color: "D5DCE2" }, rowH: 0.42, valign: "middle" }, o);

s = add("CONTENT", "부록");
s.addText("부록 1. 트램 수요 — 국내 경전철 실제/예측 비율", { placeholder: "title" });
s.addTable([
  [hdr("노선"), hdr("개통 전 예측(명/일)"), hdr("실제(명/일)"), hdr("실제/예측"), hdr("사용 여부")],
  ["우이신설선", "약 13만", "약 7만 5,000 (2024)", "58%", "사용 (성공 사례)"],
  ["신림선", "약 13만", "약 7~8만 (2026 초)", "57.7%", "사용 (성공 사례)"],
  ["부산김해경전철", "17만", "4만 5,821", "약 27%", "제외 (시나리오 불일치)"],
  ["용인경전철", "16만", "3만 4,700 (11년차)", "약 22%", "제외 (시나리오 불일치)"],
], tbl([], { colW: [2.2, 2.4, 2.9, 1.6, 3.03] }));
T(s, "현실화 계수 = (58 + 57.7) ÷ 2 = 57.85%   →   낙관적 15만 5,258명 × 0.5785 = 8만 9,817명/일 (역별로 계산 후 합하면 8만 9,813)\n4건 평균(약 41%)을 쓰면 약 6만 4천 명. 대광위 최소기준(하루 4만 명)은 어느 경우든 넘는다.\n공식 예측(EMME4) 15만 8,074명은 참고만 하고 맞춰 보정하지 않았다.", { x: 0.6, y: 3.85, w: 12.1, h: 1.4, fontSize: 14, lineSpacingMultiple: 1.2 });
T(s, "출처: 중앙일보(우이신설), 신림선 공식 홈페이지, build_tram_ridership.cjs", { x: 0.6, y: 6.6, w: 12, h: 0.3, fontSize: 10, color: C.accent3 });

s = add("CONTENT", "부록");
s.addText("부록 2. 데이터 출처 상세 — 파일과 원본", { placeholder: "title" });
s.addTable([
  [hdr("데이터"), hdr("원본 (기관 · 서비스)"), hdr("저장소 파일")],
  ["인구·65세 이상", "통계청 SGIS 성연령별인구 (집계구, 2024)", "public/data/population/daejeon_population_oa.geojson"],
  ["종사자 수", "통계청 SGIS 사업체 현황 (집계구, 2024)", "public/data/population/daejeon_business_oa.geojson"],
  ["행정동 경계", "행정동 경계 + SGIS 집계", "public/data/population/daejeon_elderly_dong_gu.json"],
  ["버스 정류장·노선·배차", "공공데이터포털 대전광역시_버스노선정보 API (getStaionByRouteAll, getRouteInfoAll)", "public/data/bus/bus_stops.geojson, bus_route_stops.json, bus_route_list.json"],
  ["버스 구간 속도", "대전교통포털 버스통행속도(정류장별), 15분 단위", "public/data/bus/route_segment_speed.json"],
  ["지하철", "KRIC 레일포털 역 정보·열차 시각표", "public/data/subway/daejeon_subway_stations.geojson, subway_timetable_official.json"],
  ["트램", "정거장 위치 OSM, 배차·속도 대전시 발표, 2호선 기본계획(변경, 2024.05)", "public/data/tram/daejeon_tram_stations.geojson, final/SUBWAY_TRAM_DATA_SOURCES.md"],
  ["트램 수요 추정", "위 데이터 + 국내 경전철 실적 (계산 스크립트)", "build_tram_ridership.cjs, final/TRAM_RIDERSHIP_METHODOLOGY.md"],
  ["병원", "건강보험심사평가원 병원정보서비스 (병원급 이상만 사용)", "public/data/medical/daejeon_hospitals.geojson"],
  ["복지관", "대전시 사회복지시설 목록, 좌표 = 카카오 주소 변환", "public/data/welfare/daejeon_welfare_centers.geojson"],
  ["전통시장", "공공데이터포털 대전광역시_전통시장 현황 (2022.06)", "public/data/facilities/daejeon_markets.geojson"],
], tbl([], { rowH: 0.4, fontSize: 10, colW: [2.2, 5.0, 4.93] }));
T(s, "계산 스크립트: sim_reports/scripts/static_analysis.py · 결과: sim_reports/static_commute.json (claude/optimistic-euler-gia3ob 브랜치)", { x: 0.6, y: 6.55, w: 12.1, h: 0.3, fontSize: 10, color: C.accent3 });

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

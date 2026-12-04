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

function badge(slide, kind) {
  const m = { done: ["확정", C.accent5], update: ["갱신 예정", C.accent2], wait: ["SUMO 결과 대기", C.accent3] }[kind];
  slide.addText(m[0], { isTextBox: true, objectName: "status", x: 10.85, y: 0.55, w: 1.9, h: 0.42, shape: pres.ShapeType.roundRect, rectRadius: 0.21, fill: { color: m[1] }, color: C.background1, fontSize: 12, bold: true, align: "center", valign: "middle", margin: 0 });
}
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
s.addText("트램 개통에 맞춘 노약자 지선 버스\n정적 분석과 SUMO 시뮬레이션으로 본 효과", { placeholder: "body" });
T(s, "스마트시티 문제해결 · 8조 팔팔한도시 · 김지환 도현종 임서윤 정헌욱 · 2026.12.09", { x: 0.8, y: 6.3, w: 11.7, h: 0.4, fontSize: 14, color: C.background1 });
s.addNotes("링(Ring) = 트램 2호선 순환선, 스포크(Spoke) = 동네와 트램역을 잇는 지선. 주제: 트램과 겹치는 버스(102·605번)를 줄이고, 그 버스로 고령 인구가 많은 동네와 트램역을 잇는 지선을 만드는 개편안과 효과 검증.");

// ---------- 2. 이론 ----------
s = add("CONTENT", "도입");
s.addText("대중교통은 약자에게 기회를 주지만, 모든 길을 갈 수는 없다", { placeholder: "title" });
badge(s, "done");
const meanings = [
  ["사회경제적 약자에게 기회", "차가 없는 사람도 일자리·병원·시장에 닿게 한다"],
  ["효과의 균등 분배", "교통 개선의 효과를 사회 구성원에게 고르게 나눈다"],
  ["경제활동 참여 확대", "닿을 수 있는 일자리가 늘면 참여 인원이 늘어난다"],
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
s.addText("일자리는 도심에 모이고, 트램은 시민 절반을 덮지만 외곽 고령 동은 남는다", { placeholder: "title" });
badge(s, "done");
stat(s, 0.6, 1.4, 5.6, "24.2%", "대전 일자리 중 상위 5개 동(둔산2·온천2·관평·신성·탄방)에 모인 비율. 82개 동 중 6%의 동");
stat(s, 0.6, 3.05, 5.6, "21% → 50%", "철도역 692 m 안에 사는 인구 (지하철만 → 트램 포함). 노인은 51%", C.accent2);
s.addChart(pres.ChartType.bar, [{ name: "65세 이상 비율(%)", labels: ["산성동", "내동", "진잠동", "대전 평균"], values: [27.9, 20.5, 18.4, 17.8] }],
  Object.assign(chartBase("트램에서 먼 고령 동 3곳 — 65세 이상 비율 (%)"), { x: 6.6, y: 1.35, w: 6.1, h: 3.85, barDir: "col", chartColors: [H.accent1], showLegend: false, valAxisMinVal: 0, valAxisMaxVal: 30, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0" }));
method(s, "SGIS 2024 집계구 인구·종사자(대전 종사자 69만 797명). 일자리 집중 = 동별 종사자 상위 5개 합(16만 7,330명) ÷ 전체. 역세권 = 역 반경 692 m 안 집계구 인구 ÷ 전체 인구. 노인 비율 = 동별 65세 이상 ÷ 총인구. 대상 동 = 트램에서 멀고 노인 비율이 높은 동(2번 파트 선정).", "통계청 SGIS 2024, 정적분석2 2장·5장");
s.addNotes("트램이 들어오면 철도역 도보권(692 m)이 인구 기준 21.4% → 49.7%로 넓어지고 노인은 51.1%. 즉 트램은 노인에게 불리한 노선이 아니다. 문제는 나머지 절반, 특히 외곽 고령 동.");

// ---------- 4. 개편안 ----------
pres.addSection({ title: "해법" });
s = add("CONTENT", "해법");
s.addText("트램과 겹치는 버스를 줄여, 그 버스로 지선을 만든다", { placeholder: "title" });
badge(s, "done");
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

// ---------- 5. 진행 방법 ----------
s = add("CONTENT", "해법");
s.addText("정적으로 가능성을 찾고, SUMO로 실제 움직임을 확인했다", { placeholder: "title" });
badge(s, "done");
const flow = [["정적 분석", "갈 수 있는 범위\n(시간표·거리·인구)"], ["한계", "대기·혼잡·정체를\n모른다"], ["SUMO 시뮬레이션", "실제로 움직이면\n(사람·버스·차)"], ["교차검증", "두 결과가 같은\n방향인가"]];
flow.forEach(([h, b], i) => {
  const x = 0.6 + i * 3.1;
  s.addText(h, { isTextBox: true, x, y: 1.5, w: 2.9, h: 0.75, shape: pres.ShapeType.chevron, fill: { color: i === 1 ? C.accent2 : C.accent1 }, color: C.background1, fontSize: 15, bold: true, align: "center", valign: "middle", margin: 0 });
  T(s, b, { x: x + 0.2, y: 2.35, w: 2.6, h: 0.75, fontSize: 13, align: "center" });
});
const scen = [["① 현재", "트램 2호선 개통\n+ 지금 버스 노선·배차"], ["② 지선 + 감차", "102·605 감차\n+ 지선 3개"], ["③ ② + 시간 맞춤", "지선이 트램 출발\n3분 전에 도착"]];
scen.forEach(([h, b], i) => card(s, 0.6 + i * 4.1, 3.35, 3.85, 1.55, h, b, { headColor: C.accent1 }));
T(s, "세 시나리오 모두 같은 도로·신호·승용차·승객을 쓰고 버스 정책만 바꾼다 → 결과 차이 = 버스 정책의 효과   (④ 허브는 시간이 남으면 부록)", { x: 0.6, y: 5.2, w: 12.1, h: 0.6, fontSize: 13, color: C.accent3 });
s.addNotes("시나리오 정의는 중간 회의록(11/24)과 같다. 허브는 별도 주제가 아니라 지선 종점을 고르는 근거로만 사용.");

// ---------- 6. 트램 수요 ----------
pres.addSection({ title: "1막 정적 분석" });
s = add("CONTENT", "1막 정적 분석");
s.addText("트램 하루 약 9만 명 — 국내 경전철 실적만큼 낮춰 잡았다", { placeholder: "title" });
badge(s, "done");
T(s, "89,813", { x: 0.6, y: 1.5, w: 5, h: 1.0, fontSize: 60, bold: true, color: C.accent2, valign: "bottom" });
T(s, "명/일 · 트램 2호선 45개 역 합계(현실적 추정)", { x: 0.6, y: 2.55, w: 5, h: 0.4, fontSize: 14 });
T(s, "낙관적 추정은 공식 예측과 1.8% 차이로 거의 같았다. 그러나 국내 경전철은 실제 이용이 개통 전 예측의 약 58%였기 때문에 그만큼 낮췄다.", { x: 0.6, y: 3.15, w: 5.2, h: 1.6, fontSize: 14, lineSpacingMultiple: 1.15 });
s.addChart(pres.ChartType.bar, [{ name: "명/일", labels: ["낙관적 추정", "2호선 공식 예측(EMME4)", "현실적 추정 (× 0.5785)"], values: [155258, 158074, 89813] }],
  Object.assign(chartBase("하루 이용객 (명)"), { x: 6.2, y: 1.35, w: 6.5, h: 3.85, barDir: "bar", chartColors: [H.accent6, H.accent6, H.accent2], showLegend: false, dataLabelPosition: "outEnd", dataLabelFormatCode: "#,##0", valAxisHidden: true, valGridLine: { style: "none" } }));
method(s, "① 지하철 1호선 22개 역의 '역세권 인구 + 종사자 대비 실측 승차' 비율을 트램 45개 역에 적용  ② 역 300 m 안 버스정류장 매개중심성으로 최대 +30%  ③ 트램과 겹치는 버스가 역 주변에서 태우는 실측 승차 — ①②와 ③ 중 큰 값만 사용(중복 집계 방지)  ④ 국내 경전철 성공 사례 실제/예측 비율 평균 0.5785(우이신설선 58%, 신림선 57.7%)를 곱함.", "build_tram_ridership.cjs, TRAM_RIDERSHIP_METHODOLOGY.md, 대전도시철도 2호선 기본계획(변경, 2024.05)");
s.addNotes("검증된 수요예측이 아니라 공학적 근사치. 실패 사례(용인 22%, 부산김해 27%)는 데이터가 틀려서가 아니라 '정착에 성공한 트램' 시나리오에 맞지 않아 제외했다. 4건 평균(약 41%)을 쓰면 약 6만 4천 명. 대광위 최소기준(하루 4만 명)은 넘는다.");

// ---------- 7. 노약자 기회 ----------
s = add("CONTENT", "1막 정적 분석");
s.addText("노약자는 같은 동에서도 기회가 적고, 지선 + 시간 맞춤이 그 차이를 줄인다", { placeholder: "title" });
badge(s, "done");
s.addChart(pres.ChartType.bar, [
  { name: "① 현재", labels: ["산성동", "진잠동", "내동"], values: [75.4, 77.5, 51.5] },
  { name: "② 지선 + 감차", labels: ["산성동", "진잠동", "내동"], values: [72.3, 74.9, 51.9] },
  { name: "③ ② + 시간 맞춤", labels: ["산성동", "진잠동", "내동"], values: [72.0, 74.6, 51.9] },
], Object.assign(chartBase("노약자 출근 시간 (분, 일자리 상위 5개 동 평균)"), { x: 0.6, y: 1.35, w: 6.6, h: 3.9, barDir: "col", barGrouping: "clustered", chartColors: [H.accent6, H.accent1, H.accent2], showLegend: true, legendPos: "b", legendFontSize: 11, legendFontFace: "+mn-lt", valAxisMinVal: 0, valAxisMaxVal: 90, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 9 }));
stat(s, 7.6, 1.35, 5.1, "9~33% 적음", "같은 동 노약자가 60분 안에 닿는 일자리 (일반인 대비)");
stat(s, 7.6, 2.65, 5.1, "1.3~2.7분 ↓", "산성동·진잠동 노약자, 병원·복지관·시장까지 (③, 5~12%)", C.accent2);
stat(s, 7.6, 3.95, 5.1, "②만으로는 ≈ 0", "시간 맞춤(③)까지 해야 효과가 플러스", C.accent3);
method(s, "배차 기반 최단경로(걷기 + 대기 + 탑승 + 환승). 대기 = 배차간격의 절반. 버스 = 교통포털 08시 정류장 구간 실측 속도, 지하철 = 공식 역간 시간, 트램 = 표정속도 22.06 km/h. 노약자 걷기 0.9 m/s(일반 1.2), 실제 거리 = 직선 × 1.3. 출발 = 동 안 400 m 칸을 노인 인구로 가중, 도착 = 종사자 상위 5개 동. 시설 = 병원급 이상 58곳·복지관 101곳·전통시장 55곳.", "정적분석1(출퇴근), 정적분석2 3·4장");
s.addNotes("출근 ①→③: 산성동 −3.4분, 진잠동 −2.9분, 내동 +0.4분. 퇴근: −3.6 / −3.3 / +0.1분. 내동은 지금도 둔산·탄방 직행 버스가 있어 효과가 없다. 60분 안 일자리는 산성동·진잠동 노약자 +1,400~1,800개(+0.6%)로 작고, 비율로는 생활시설 효과가 더 크다.");

// ---------- 8. 형평성 ----------
s = add("CONTENT", "1막 정적 분석");
s.addText("대가는 102·605가 지나는 동이 조금씩 나눠 진다", { placeholder: "title" });
badge(s, "done");
const dongs = ["갈마1동", "학하동", "홍도동", "삼성동", "성남동", "내동", "진잠동", "산성동"];
const dv = [-12974, -11551, -5051, -4866, -4687, 88, 1212, 3466];
s.addChart(pres.ChartType.bar, [
  { name: "늘어남", labels: dongs, values: dv.map((v) => (v > 0 ? v : 0)) },
  { name: "줄어듦", labels: dongs, values: dv.map((v) => (v < 0 ? v : 0)) },
], Object.assign(chartBase("노약자 60분 안 일자리 변화 (① → ③, 개)"), { x: 0.6, y: 1.35, w: 7.2, h: 3.9, barDir: "bar", barGrouping: "stacked", chartColors: [H.accent5, H.accent4], showLegend: false, dataLabelPosition: "inEnd", dataLabelColor: H.lt1, dataLabelFormatCode: "+#,##0;-#,##0;;", dataLabelFontSize: 10, catAxisLabelPos: "low" }));
stat(s, 8.2, 1.35, 4.5, "−0.29%", "대전 노인 전체 평균 (노인 수 가중)", C.accent4);
stat(s, 8.2, 2.65, 4.5, "3개 vs 75개", "82개 동 중 늘어난 동 vs 줄어든 동 (줄어든 폭 중앙값 −0.18%)");
T(s, "개선안: 102번 감차 폭을 8→10분으로 줄이거나 갈마1동·학하동 구간 배차를 유지하면 손실 대부분을 없앨 수 있다", { x: 8.2, y: 4.1, w: 4.5, h: 1.1, fontSize: 13, color: C.accent5, bold: true });
method(s, "82개 동 전부 같은 경로 계산으로 노약자 60분 안 일자리를 ① → ③으로 구하고, 동별 노인 인구로 가중 평균(대전 노인 전체 41만 7,838 → 41만 6,633개). 가장 많이 줄어든 5개 동은 모두 102·605 노선이 지나는 동이다.", "정적분석2 5장 C");
s.addNotes("강사님 '효과 균등분배' 관점에서는 약점이므로 숨기지 않는다. 3개 동의 이익을 102·605 노선 동들이 조금씩 나눠 부담하는 구조. 노인 비율 상위 25% 동과 하위 25% 동의 손실은 비슷하다(−1,069 vs −1,510).");

// ---------- 9. 다리 + SUMO 구축 ----------
pres.addSection({ title: "2막 SUMO" });
s = add("CONTENT", "2막 SUMO");
s.addText("정적 분석이 모르는 것 — 그래서 가상 대전을 만들었다", { placeholder: "title" });
badge(s, "done");
const qs = ["노약자는 실제로 몇 분 빨라지나", "지선 → 트램 갈아탈 때 얼마나 기다리나", "감차로 102·605가 미어터지나", "도로가 막히면 지선이 늦어지나", "손해 보는 사람은 실제로 얼마나"];
T(s, "정적 분석이 답하지 못하는 질문", { x: 0.6, y: 1.4, w: 5.5, h: 0.4, fontSize: 15, bold: true, color: C.accent2 });
qs.forEach((q, i) => { circleNum(s, 0.6, 1.9 + i * 0.66, "H" + (i + 1), C.accent2); T(s, q, { x: 1.25, y: 1.98 + i * 0.66, w: 5, h: 0.4, fontSize: 14 }); });
const grid = [["6,528회", "하루 운행: 버스 5,633 · 트램 658 · 지하철 237"], ["53만 4,096명", "대중교통 이용자 (노약자 10만 2,639명, 19.2%)"], ["71만 2,362대", "승용차 (05~23시 69만 2,125 + 00~04시 2만 236)"], ["1,439곳", "실제 대전 신호 주기를 넣은 교차로"]];
grid.forEach(([b, l], i) => stat(s, 6.7 + (i % 2) * 3.05, 1.35 + Math.floor(i / 2) * 1.95, 2.9, b, l, i % 2 ? C.accent2 : C.accent1, 28));
s.addShape(pres.ShapeType.line, { x: 6.45, y: 1.45, w: 0, h: 3.7, line: { color: "D5DCE2", width: 1 } });
method(s, "도로망 = OSM + 140여 개 노선 정류장·경로를 한 노선씩 검수. 승객 = 교통포털 정류장·시간대별 승하차 실측(버스 45만 1,864) + 지하철 역별 실측(11만 2,580) + 트램 추정(8만 9,813), 환승 기록으로 한 사람으로 이음. 노약자 경로 = 실제 시간표로 '도착 시각 + 환승 1회당 10분'이 가장 작은 경로(실측과 68.4% 일치). 승용차 = 교통카드 OD × 승용차 분담률 × 탑승인원(팀 계산), 출발·도착은 KTDB 2024 OD.", "시뮬레이션_방법_설명.md, 노약자_경로선택모델.md, PPT_장표별_수치와_근거.md");
s.addNotes("53만 명은 보행자가 아니라 대중교통 이용자. 대상 3개 동 노약자 4,748명(산성동 1,975, 진잠동 1,936, 내동 837)은 집 앞 도로에서 걸어서 정류장으로 간다. 나머지는 정류장에서 출발. 승용차 대수 표기(69만 vs 약 71만)는 팀과 맞출 것.");

// ---------- 10. 검증 ----------
s = add("CONTENT", "2막 SUMO");
s.addText("실제 대전 신호를 넣어 현실에 가깝게 맞췄다", { placeholder: "title" });
badge(s, "update");
s.addChart(pres.ChartType.bar, [
  { name: "VDS 실측", labels: ["00시", "05시", "06시"], values: [25.6, 28.6, 28.3] },
  { name: "46만 대 · 기존 신호", labels: ["00시", "05시", "06시"], values: [46.5, 45.6, 42.8] },
  { name: "69만 대 · 실제 신호", labels: ["00시", "05시", "06시"], values: [42.5, 41.9, 38.9] },
], Object.assign(chartBase("VDS 133구간 평균 속도 (km/h)"), { x: 0.6, y: 1.35, w: 6.4, h: 3.9, barDir: "col", barGrouping: "clustered", chartColors: [H.dk2, H.accent6, H.accent2], showLegend: true, legendPos: "b", legendFontSize: 11, legendFontFace: "+mn-lt", valAxisMinVal: 0, valAxisMaxVal: 50, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 9 }));
card(s, 7.3, 1.35, 5.43, 1.2, "차를 늘려도 속도가 그대로", "46만 → 69만 대에서 거의 같음 → 원인은 차량 수가 아니라 신호");
card(s, 7.3, 2.7, 5.43, 1.2, "실제 신호 주기로 교체", "감응식(차 없으면 20~30초) → UTIC 고정 주기(03시 130초, 08시 160초)");
card(s, 7.3, 4.05, 5.43, 1.2, "102번 운행시간", "SUMO 편도 78~100분 vs 공식 89분 (46만 대 기준, 다시 측정 예정)");
method(s, "VDS 133구간(2022 평일 13일 평균)의 시간대별 속도와, 같은 구간에 연결된 SUMO 도로의 15분 기록(통과 거리 ÷ 머문 시간)을 같은 시간끼리 비교. 신호 = UTIC 신호 개방 데이터 평일 계획 1,449곳 중 1,439곳을 SUMO 신호와 40 m 안에서 짝지어 시간대별 주기·옵셋 적용, 나머지 313곳은 시간대별 중앙값 주기.", "대전시 VDS, UTIC 신호 개방 데이터, 대전 버스노선정보 API(102번 89분)");
s.addNotes("확정 기준(07~10시 결과): 1) 출근 시간 VDS 속도가 새벽 대비 실측처럼 약 30% 떨어지는지 2) 꽉 막혀 안 풀리는 곳이 없는지 3) 102번 운행시간이 89분 범위인지. 07~09시 실측 24.6/20.2/20.2 km/h, 46만 대·기존 신호 41.7/41.4/41.4 km/h. 출근 2시간 동안 건너뛴 차는 0.7%로, 교차로 59곳에서만 생김.");

// ---------- 11. 결과: 노약자 ----------
pres.addSection({ title: "3막 결과" });
s = add("CONTENT", "3막 결과");
s.addText("노약자: 실제로 얼마나 빨라지고, 얼마나 기다리나", { placeholder: "title" });
badge(s, "wait");
const r11 = [["H1  집 → 도착 통행시간", "3개 동 노약자 4,748명, ① vs ② vs ③", "정적 기준: 출근 산성동 −3.4분 · 진잠동 −2.9분 · 내동 +0.4분"],
  ["H2  지선 → 트램 환승 대기", "② vs ③ 대기시간 분포", "정적 기준: 팀 시간표 출근 ② 6분 → ③ 3분"],
  ["지선을 고른 노약자 수", "경로 선택 모델이 지선을 고른 사람, 실제 탄 사람", "정적 기준: 혜택 노인 1만 2,951명 (팀 GIS)"]];
r11.forEach(([h, a, b], i) => card(s, 0.6 + i * 4.1, 1.45, 3.85, 3.6, h, a + "\n\n" + b + "\n\n[ SUMO 결과 ]", { fill: C.background1, dashed: true }));
method(s, "SUMO 승객별 운행 기록(tripinfo). 3개 동 노약자는 집 앞 도로에서 걸어서 출발(평균 약 510 m)하므로 걷기·대기·탑승·환승이 모두 들어 있다. 경로는 시간표 기반 경로 선택 모델이 고르므로, 지선이 빠르면 지선을 탄다.", "SUMO ①②③ 24시간 실행 결과 (진행 예정)");
s.addNotes("결과가 나오면 숫자 하나를 크게(예: '산성동 노약자 출근 ○분 단축') 보여 주는 장으로 바꾼다. 정적 값과 같은 방향인지 함께 표시.");

// ---------- 12. 결과: 버스·트램·도로 ----------
s = add("CONTENT", "3막 결과");
s.addText("버스·트램은 버티고, 도로는 거의 그대로인가", { placeholder: "title" });
badge(s, "wait");
const r12 = [["H3  102·605 혼잡", "정류장별 최대 재차, 못 탄 사람", "정적: 102번 58→약 59명, 605번 48→약 49명 (정원 57: 104%·86%)"],
  ["트램 정원", "구간별 최대 재차", "정적: 보정 약 1,270명/시 (수송능력 2,440 = 8회×305, 보정 전 2,823)"],
  ["H4  지선 지연 · 도로", "지선 운행시간 분포, 승용차 속도", "SUMO에서만 볼 수 있는 값"],
  ["H5  형평성", "102·605 이용자 통행시간 ① vs ③", "정적: 대전 노인 −0.29%, 학하동 −4.2%"]];
r12.forEach(([h, a, b], i) => card(s, 0.6 + i * 3.08, 1.45, 2.9, 3.6, h, a + "\n\n" + b + "\n\n[ SUMO 결과 ]", { fill: C.background1, dashed: true }));
method(s, "SUMO 정류장 기록(stop output: 정류장마다 타고 내린 사람, 차 안 인원)과 차량 운행 기록. 차량 정원 버스 57명·트램 305명·지하철 474명. 세 시나리오 모두 같은 도로·신호·승용차·승객. 화면 녹화 20초: 출근 시간 지선 버스가 트램역에 도착하고 노약자가 갈아타는 장면.", "SUMO ①②③ 24시간 실행 결과 (진행 예정)");
s.addNotes("트램 정원 1,270명/시는 보정값이라 각주 필수: 승객 파일로 계산한 버스 탑승이 실측의 약 2배로 나와 같은 비율로 낮춘 값. 최악의 경우 본선 배차 8→6분이면 수송능력 3,050명/시(10회 × 305명).");

// ---------- 13. 결론 ----------
pres.addSection({ title: "마무리" });
s = add("DARK", "마무리");
T(s, "같은 버스로 구조만 바꿔도, 차 없는 노약자의 기회가 늘어난다", { x: 0.8, y: 0.6, w: 11.7, h: 1.1, fontSize: 32, bold: true, color: C.background1 });
const cols = [["교차검증", "정적 vs SUMO 3쌍\n· 노약자 통행시간\n· 102·605 재차\n· 지선을 고른 노약자 수\n같은 방향이면 결론이 탄탄해진다"],
  ["한계", "· 트램은 개통 전 예측치\n· 승용차는 팀 추정(화물·택시·통과 차량 제외)\n· 대중교통은 승용차보다 2~5배 느리다"],
  ["제언", "· 102번 감차 폭 조정으로 손실 완화\n· 지선·트램 시간 연계를 운영 규칙으로\n· 트램역 중심 고밀 개발, 자율주행 지선 셔틀"]];
cols.forEach(([h, b], i) => {
  const x = 0.8 + i * 3.95;
  T(s, h, { x, y: 2.0, w: 3.6, h: 0.45, fontSize: 18, bold: true, color: C.accent2 });
  T(s, b, { x, y: 2.55, w: 3.6, h: 2.6, fontSize: 14, color: C.background1, lineSpacingMultiple: 1.2 });
});
T(s, "목표는 승용차 대체가 아니라, 차 없는 노약자가 닿는 범위를 넓히는 것 — 교통망 공급보다 도시 구조", { x: 0.8, y: 5.6, w: 11.7, h: 0.8, fontSize: 18, bold: true, color: C.accent6 });
s.addNotes("강사님 요약으로 마무리: 교통망의 공급보다 도시 구조가 중요하고, 도심집약적·위계적 도시구조가 필요하다. 승용차 대비 배율(2~5배)은 46만 대 시뮬레이션 기준이라 69만 대 결과로 다시 계산할 것.");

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
T(s, "현실화 계수 = (58 + 57.7) ÷ 2 = 57.85%   →   낙관적 15만 5,258명 × 0.5785 = 8만 9,817명/일 (SUMO 입력 8만 9,813)\n4건 평균(약 41%)을 쓰면 약 6만 4천 명. 대광위 최소기준(하루 4만 명)은 어느 경우든 넘는다.\n공식 예측(EMME4) 15만 8,074명은 참고만 하고 맞춰 보정하지 않았다.", { x: 0.6, y: 3.85, w: 12.1, h: 1.4, fontSize: 14, lineSpacingMultiple: 1.2 });
T(s, "출처: 중앙일보(우이신설), 신림선 공식 홈페이지, build_tram_ridership.cjs", { x: 0.6, y: 6.6, w: 12, h: 0.3, fontSize: 10, color: C.accent3 });

s = add("CONTENT", "부록");
s.addText("부록 2. 노약자 경로 선택 모델 — 교통카드 실측과 비교", { placeholder: "title" });
s.addTable([
  [hdr("구분"), hdr("인원"), hdr("비율")],
  ["실측과 같은 노선", "61,280", "59.7%"],
  ["하차 정류장은 같고 병행 노선만 다름", "8,917", "8.7%"],
  ["환승 횟수는 같지만 타거나 내리는 정류장이 다름", "15,122", "14.7%"],
  ["환승이 줄어듦", "10,148", "9.9%"],
  ["환승이 늘어남", "7,172", "7.0%"],
], tbl([], { w: 7.2, colW: [4.6, 1.3, 1.3] }));
card(s, 8.1, 1.45, 4.63, 3.75, "고르는 규칙", "· 대상: 노약자 승객 10만 2,639명 (경로 찾음 10만 2,621명)\n· 실제 시간표로 도착 시각 계산 + 환승 1회당 10분 벌점이 가장 작은 경로\n· 걷기 0.9 m/s, 환승 걷기 최대 300 m\n· 사실상 같은 경로 68.4%, 1번 탑승 인원 실측 83,629 vs 모델 85,409");
T(s, "한계: 계획 시각 기준이라 혼잡은 반영되지 않음. 환승 벌점 10분과 걷는 거리 상한은 가정(보통 5~15분 사용). 출처: 노약자_경로선택모델.md", { x: 0.6, y: 5.5, w: 12, h: 0.6, fontSize: 12, color: C.accent3 });

s = add("CONTENT", "부록");
s.addText("부록 3. 승용차 대수 — 46만에서 69만으로 바꾼 이유", { placeholder: "title" });
s.addTable([
  [hdr("기준"), hdr("하루 대수"), hdr("판단"), hdr("이유")],
  ["대전 교통 빅데이터 플랫폼", "46만 1,882", "처음 사용", "VDS 지점 교통량이 실측의 약 1/5, 출근 속도가 실측의 2배"],
  ["팀 계산 (교통카드 OD × 승용차 분담률 × 탑승인원)", "69만 2,125 ~ 76만 1,750", "채택 (낮은 값)", "팀 전체가 같은 숫자 사용. 출근 피크 1시간 약 6만 대"],
  ["VDS 지점 교통량에 맞춤", "약 138만", "제외", "지점 통과량이라 같은 차가 여러 번 세어짐"],
], tbl([], { colW: [3.6, 2.2, 1.7, 4.63] }));
T(s, "00~04시는 팀 표에 없어 기존 값 2만 236대를 남김 → 합계 71만 2,362대.\n출발·도착 위치와 경로는 KTDB 2024 주수단 OD 기반 수요에서 같은 시간대 차를 뽑아 시간대별 목표 대수에 맞춤.\n확인 필요: 팀 시간대 분포에서 15~16시가 퇴근 시간만큼 많은 이유(출처).", { x: 0.6, y: 3.6, w: 12.1, h: 1.5, fontSize: 14, lineSpacingMultiple: 1.2 });

s = add("CONTENT", "부록");
s.addText("부록 4. 신호 — 실제 대전 신호 주기 적용", { placeholder: "title" });
s.addTable([
  [hdr(""), hdr("03시"), hdr("08시")],
  ["실제 대전 (UTIC 평일 계획, 1,449곳)", "중앙값 130초", "중앙값 160초 (최대 240초)"],
  ["기존 SUMO (감응식)", "차 없으면 약 20~30초", "최대로 늘려도 중앙값 110초"],
  ["바꾼 SUMO (고정식)", "130초", "160초"],
], tbl([], { w: 9, colW: [4, 2.2, 2.8] }));
T(s, "· SUMO 신호 1,752개 중 1,439개를 실제 교차로와 40 m 안에서 짝지어 시간대별 주기·옵셋을 넣음. 나머지 313개는 시간대별 중앙값 주기\n· 녹색 순서는 그대로, 길이만 실제 주기에 맞게 늘림. 횡단보도형 283곳은 실제 보행 현시 길이\n· 한계: 녹색 사이 비율은 기존 SUMO 비율, 옵셋 기준 현시가 실제와 같다는 보장은 없음", { x: 0.6, y: 3.45, w: 12.1, h: 1.7, fontSize: 14, lineSpacingMultiple: 1.2 });
T(s, "출처: UTIC 신호 개방 데이터(tsihub.utic.go.kr), scripts/build_tls_real.py", { x: 0.6, y: 6.6, w: 12, h: 0.3, fontSize: 10, color: C.accent3 });

s = add("CONTENT", "부록");
s.addText("부록 5. 트램 정원과 버스 혼잡 — 보정 과정", { placeholder: "title" });
s.addTable([
  [hdr("항목 (08시)"), hdr("① 현재"), hdr("②·③"), hdr("기준")],
  ["트램 본선 하행 최대 구간 (승객 파일 그대로)", "2,386명/시", "2,823명/시 (141%)", "수송능력 2,440명/시 (8분 배차, 305명)"],
  ["트램 같은 구간 (보정 후)", "약 1,070명/시", "약 1,270명/시", "6분 배차 시 3,050명/시"],
  ["102번 한 대당 최대 탑승", "58명", "약 59명", "정원 57명 (104%)"],
  ["605번 한 대당 최대 탑승", "48명", "약 49명", "정원 57명 (86%)"],
], tbl([], { colW: [4.3, 2.2, 2.6, 3.03] }));
T(s, "보정 이유: 같은 방식으로 계산한 버스 탑승이 실측의 약 2배로 나와, 트램도 같은 비율로 낮춤. 보정 전 값을 반드시 같이 표시.\n102·605는 배차가 1.5배로 늘어도 가장 붐비는 구간 승객의 약 30%가 트램으로 옮겨 한 대당 혼잡이 거의 그대로. 단, 절반만 옮기면 102번 약 74명으로 정원 초과.", { x: 0.6, y: 3.85, w: 12.1, h: 1.4, fontSize: 14, lineSpacingMultiple: 1.2 });
T(s, "출처: 정적분석_출퇴근_혼잡_트램정원.md", { x: 0.6, y: 6.6, w: 12, h: 0.3, fontSize: 10, color: C.accent3 });

s = add("CONTENT", "부록");
s.addText("부록 6. 승용차와 비교, 토지공간", { placeholder: "title" });
s.addTable([
  [hdr("출발 → 도착"), hdr("승용차(분)"), hdr("대중교통 노약자 ③(분)"), hdr("배율")],
  ["내동 → 둔산2동", "7.5", "34", "4.5배"],
  ["내동 → 탄방동", "7.1", "34", "4.8배"],
  ["진잠동 → 둔산2동", "17.9", "60", "3.4배"],
  ["진잠동 → 온천2동", "20.9", "64", "3.1배"],
  ["산성동 → 둔산2동", "25.9", "52", "2.0배"],
], tbl([], { w: 7.2, colW: [2.6, 1.4, 2.2, 1.0] }));
card(s, 8.1, 1.45, 4.63, 2.6, "토지공간", "출근자 1,000명이 대중교통으로 바꾸면 도심 주차 약 2만 800 m²(축구장 약 3개)가 필요 없어진다\n(가정: 1대 1.2명, 주차 1면 + 통로 25 m²)");
T(s, "승용차 시간은 46만 대 시뮬레이션(v45rr) 08~09시 출발 차량의 이동시간 중앙값. 주차·걷기가 빠져 있고 시뮬레이션 속도가 실측보다 빨라 실제 배율은 이보다 작을 가능성이 크다. 69만 대 결과로 다시 계산 필요.", { x: 0.6, y: 4.4, w: 12.1, h: 0.9, fontSize: 13, color: C.accent3 });

s = add("CONTENT", "부록");
s.addText("부록 7. 데이터 출처", { placeholder: "title" });
s.addTable([
  [hdr("데이터"), hdr("출처"), hdr("기간")],
  ["도로망·철도·역", "OpenStreetMap", "2026.11"],
  ["버스 노선·정류장·배차 / 운행 시각", "공공데이터포털 대전 버스노선정보 API / KTDB GTFS", "2026 / 2025.03"],
  ["버스 승하차·환승·재차, 정류장 구간 속도", "대전교통포털", "2026.10 평일"],
  ["지하철 시각표·승하차·연령별 승차", "KRIC, 역별 CSV, 대전교통포털", "2026"],
  ["트램 노선·배차·속도 / 수요", "대전시 발표, 2호선 기본계획(변경, 2024.05) / 자체 추정", "2026"],
  ["인구·65세 이상, 동별 종사자", "통계청 SGIS 집계구", "2024"],
  ["생활시설 (병원·복지관·전통시장)", "공공데이터", "—"],
  ["승용차 출발지·도착지 / 하루 대수", "KTDB 2024 주수단·목적 OD / 팀 계산", "2024"],
  ["VDS 구간 교통량·속도 / 신호 주기", "대전시 VDS / UTIC 신호 개방 데이터", "2022 평일 13일 / —"],
], tbl([], { rowH: 0.4, fontSize: 11.5, colW: [4.1, 5.6, 2.43] }));

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

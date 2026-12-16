// 비교 2장: 정적 vs ① (SUMO 믿을 수 있나) → ① vs ② (개편 효과, 정적 예측 칸). 숫자: 질문답변 119, ppt/동적분석_2안_합본.md
// 실행: NODE_PATH=<pptxgenjs> node ppt/build_compare_3way.cjs
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/e93c29a1-ce0d-4b8c-a47c-a07f8457ffd8_8930bb7a-4f1a-4d3e-9921-e978842a9bf0/pptx/scripts/apply_theme.js");

const OUT = process.argv[2] || "ppt/09_비교_정적_1안_2안.pptx";
const THEME = {  // build_plan.cjs와 같은 테마
  name: "RingSpoke Daejeon", headFontFace: "Malgun Gothic", bodyFontFace: "Malgun Gothic",
  colors: { dk1: "1B2430", lt1: "FFFFFF", dk2: "12355B", lt2: "EEF3F7", accent1: "1F6F8B", accent2: "F28C28", accent3: "7A8A99",
            accent4: "C0392B", accent5: "2E8B57", accent6: "9BB7C9", hlink: "1F6F8B", folHlink: "12355B" },
};
const H = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "링앤스포크 대전 - 정적 · ① · ② 비교";
pres.author = "8조 팔팔한도시";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 11.4, h: 0.7, fontSize: 28, bold: true, color: C.text2, valign: "middle", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.5, y: 1.0, w: 11.4, h: 0.4, fontSize: 15, color: C.accent3, valign: "top", align: "left" }, text: "" } },
    { text: { text: "링앤스포크 대전 · 8조 팔팔한도시 · 정적 · ① · ② 비교", options: { x: 0.5, y: 7.05, w: 6, h: 0.3, fontSize: 10, color: C.accent3 } } },
  ],
  slideNumber: { x: 12.3, y: 7.05, w: 0.5, h: 0.3, fontSize: 10, color: C.accent3 },
});

const T = (s, text, o) => s.addText(text, Object.assign({ isTextBox: true, margin: 0, fontSize: 14, color: C.text1, valign: "top" }, o));
const card = (s, x, y, w, h, fill) => s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.1, fill: { color: fill || C.background2 }, line: { type: "none" } });
const dot = (s, x, y, n, fill) => {  // 번호 원: 모든 슬라이드에서 같은 모양
  s.addShape(pres.ShapeType.ellipse, { x, y, w: 0.42, h: 0.42, fill: { color: fill || C.accent1 }, line: { type: "none" } });
  T(s, String(n), { x, y, w: 0.42, h: 0.42, fontSize: 14, bold: true, color: C.background1, align: "center", valign: "middle" });
};
const arrow = (s, x, y, w) => s.addShape(pres.ShapeType.rightArrow, { x, y, w: w || 0.4, h: 0.35, fill: { color: C.accent6 }, line: { type: "none" } });
const chartBase = () => ({  // 차트 라벨 모양 통일
  catAxisLabelColor: H.dk1, valAxisLabelColor: H.accent3, catAxisLabelFontSize: 12, valAxisLabelFontSize: 10,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", titleFontFace: "+mn-lt",
  valGridLine: { color: "DDE3E8", size: 0.5 }, catGridLine: { style: "none" },
  showValue: true, dataLabelFontSize: 11, dataLabelColor: H.dk1, titleFontSize: 13, titleColor: H.dk2, showTitle: true,
});
const slide = (title, sub) => {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "동적 분석" });
  s.addText(title, { placeholder: "title" });
  s.addText(sub, { placeholder: "body" });
  return s;
};
pres.addSection({ title: "동적 분석" });
const HRS = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => String(a + i).padStart(2, "0"));
const band = (s, head, text, y) => {
  s.addShape(pres.ShapeType.roundRect, { x: 0.5, y: y || 6.0, w: 12.3, h: 0.8, rectRadius: 0.1, fill: { color: C.text2 }, line: { type: "none" } });
  T(s, [{ text: head + "  ", options: { bold: true, color: C.accent2 } }, { text, options: { color: C.background1 } }], { x: 0.8, y: y || 6.0, w: 11.7, h: 0.8, fontSize: 16, valign: "middle" });
};
const big = (s, x, y, w, num, label, col) => {
  card(s, x, y, w, 1.45);
  T(s, num, { x: x + 0.25, y: y + 0.12, w: w - 0.4, h: 0.7, fontSize: 32, bold: true, color: col || C.accent1, valign: "middle" });
  T(s, label, { x: x + 0.25, y: y + 0.82, w: w - 0.4, h: 0.55, fontSize: 13, color: C.text1 });
};
// 표 공통 모양
const TH = (t) => ({ text: t, options: { bold: true, color: H.lt1, fill: { color: H.dk2 }, align: "center", valign: "middle" } });
const TD = (t, o) => ({ text: t, options: Object.assign({ valign: "middle" }, o || {}) });
const table = (s, rows, o) => s.addTable(rows, Object.assign({ x: 0.5, y: 1.6, w: 12.3, fontSize: 13, fontFace: "Malgun Gothic", color: H.dk1, border: { type: "solid", pt: 0.5, color: "C9D3DC" }, fill: { color: H.lt1 }, rowH: 0.42 }, o));
const GOOD = H.accent5, BAD = H.accent4, MID = H.accent2;
const OK = { color: GOOD, bold: true }, LOW = { color: MID, bold: true }, NO = { color: BAD, bold: true };

// 1. 정적 vs ①
{
  const s = slide("정적 분석 vs ①: SUMO를 믿어도 되나", "① = 지금 노선을 SUMO로 하루(04~25시) 돌린 결과 · 승객 53만 명(교통카드)");
  table(s, [
    [TH("정적 분석 가정"), TH("SUMO ① 결과"), TH("판정")],
    [TD("버스는 실측 속도로 달린다"), TD("버스 구간 속도가 실측의 0.99~1.20배"), TD("실측과 일치", OK)],
    [TD("승객이 버스마다 고르게 나눠 탄다"), TD("정원 57명 꽉 찬 운행 하루 1,491회 (출퇴근에 몰림)"), TD("정적이 작게 봄", LOW)],
    [TD("그 시간 승객은 그 시간에 탄다"), TD("06~08시엔 수요의 0.77배만 탐 (19~22시로 밀림)"), TD("정적이 작게 봄", LOW)],
    [TD("버스가 시간표대로 온다"), TD("3대 중 1대는 10분 넘게 늦음"), TD("경향으로만", { color: H.accent3, bold: true })],
  ], { y: 1.7, colW: [4.0, 5.6, 2.7], rowH: 0.75, fontSize: 15 });
  band(s, "결과", "속도는 SUMO가 실측과 맞다 → 정적이 못 본 만차 · 기다림은 SUMO로 ①과 ②를 비교해 확인한다", 5.9);
  s.addNotes("먼저 SUMO를 믿어도 되는지 봤습니다. 지금 노선을 그대로 넣은 ①에서 버스 구간 속도가 실측의 0.99에서 1.20배로 맞았습니다. 반면 정적 분석은 승객이 버스마다 고르게 나눠 타고 제시간에 탄다고 가정했는데, SUMO에서는 출퇴근에 꽉 찬 버스가 하루 1,491회 나왔고, 아침 6시부터 8시에는 수요의 0.77배만 타고 나머지는 늦은 시간으로 밀렸습니다. 버스 3대 중 1대는 10분 넘게 늦었는데, 이건 경향으로만 봅니다. 정리하면 속도는 SUMO가 맞으니, 정적 분석이 작게 본 만차와 기다림은 SUMO 안에서 ①과 ②를 비교해 확인하겠습니다.");
}

// 2. ① vs ② (+정적 예측)
{
  const s = slide("① → ②: 개편으로 좋아졌나", "같은 하루 · 승객 53만 명 · 도로, 노선만 바꿈  ·  운행 6,528 → 7,025회 (감차 −47 · 지선 +544), 새 버스 0대");
  table(s, [
    [TH(""), TH("정적 분석 예측"), TH("SUMO ① → ②"), TH("판정")],
    [TD("노인이 트램에 닿음", { bold: true }), TD("트램에 처음 닿는 노인 878명"), TD("노약자 트램 승차 석교 8 → 421회 · 산성 28 → 198회"), TD("좋아짐 확인", OK)],
    [TD("지선 이용", { bold: true }), TD("하루 6,276회 (최대값)"), TD("하루 1,754명 (노약자 899명) · 1대 최대 24명 · 만차 0"), TD("방향 맞음, 크기는 작음", OK)],
    [TD("트램역 이용", { bold: true }), TD("보문산공원 +3,379"), TD("하루 +280 · +76 · +18 (보문산공원 · 버드내네거리 · 유천역)"), TD("방향 맞음", OK)],
    [TD("대전 전체", { bold: true }), TD("영향 없음"), TD("버스 승객 −0.04% · 만차 1,491 → 1,519회 · 차 속도 ±2 km/h"), TD("그대로", OK)],
    [TD("감차 노선", { bold: true }), TD("못 타는 사람 0.8%"), TD("기다리다 다른 길 찾은 사람 862 → 1,280명 (106번 퇴근에 몰림)"), TD("정적이 못 봄\n→ 106번 보완", NO)],
  ], { y: 1.7, colW: [1.8, 3.0, 5.3, 2.2], rowH: 0.6, fontSize: 13 });
  band(s, "결과", "노인의 트램 이용은 늘고 대전 전체는 그대로였다 — 대가는 106번 퇴근 시간", 5.9);
  s.addNotes("이제 같은 SUMO 안에서 ①과 ②를 비교합니다. 같은 하루, 같은 승객, 같은 도로에서 노선만 바꿨으니 차이가 곧 개편 효과입니다. 정적 분석이 예측한 것과 나란히 놓았습니다. 첫째, 석교동 노약자의 트램 승차가 하루 8회에서 421회, 산성동은 28회에서 198회로 늘었습니다. 둘째, 지선은 하루 1,754명이 탔고 그중 노약자가 899명입니다. 정적 분석의 6,276회보다 작은데, 정적은 새로 생길 수요까지 넣은 최대값이고 SUMO는 지금 다니는 사람이 길만 바꾼 값이라 실제는 그 사이입니다. 그래도 1대 최대 24명으로 만차는 없었습니다. 셋째, 트램역 이용도 보문산공원 하루 280명 늘어 방향이 맞습니다. 넷째, 대전 전체 버스 승객과 만차, 도로 속도는 거의 그대로였습니다. 다만 정적 분석이 못 본 비용이 있습니다. 감차 노선에서 기다리다 다른 길을 찾은 사람이 862명에서 1,280명으로 늘었고 106번 퇴근 시간에 몰렸습니다. 그래서 106번 퇴근 시간 보완을 함께 제안합니다.");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

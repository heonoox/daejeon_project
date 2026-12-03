const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/e93c29a1-ce0d-4b8c-a47c-a07f8457ffd8_8930bb7a-4f1a-4d3e-9921-e978842a9bf0/pptx/scripts/apply_theme.js");

const OUT = process.argv[2] || "ppt/01_문제제기.pptx";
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

pres.addSection({ title: "문제 제기" });

const bullet = (s, items, o) => T(s, items.map(([h, b], i) => [
  { text: h, options: { bold: true, color: C.accent1, breakLine: true } },
  { text: b, options: { breakLine: i < items.length - 1, paraSpaceAfter: 10 } },
]).flat(), Object.assign({ fontSize: 15, lineSpacingMultiple: 1.15 }, o));
let s;

// ---------- 문제 제기 (1장) ----------
// 숫자: ppt/rail_reach.py -> ppt/rail_reach_result.json (대전 전체, 1호선 + 트램, 15분)
const R = require("./rail_reach_result.json")["1호선+트램_15분"];
const gap = (R["시민_걷기버스"] - R["노인_걷기버스"]).toFixed(1);
s = add("CONTENT", "문제 제기");
s.addText("트램이 생겨도, 노인 절반은 철도역까지 15분 안에 못 간다", { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "걷기만", labels: ["시민", "65세 이상"], values: [R["시민_걷기"], R["노인_걷기"]] },
  { name: "걷기 + 버스 한 번", labels: ["시민", "65세 이상"], values: [R["시민_걷기버스"], R["노인_걷기버스"]] },
], Object.assign(chartBase("1호선·트램역까지 15분 안에 닿는 비율 (%)"), {
  x: 0.6, y: 1.35, w: 6.0, h: 4.35, barDir: "col", barGapWidthPct: 60,
  chartColors: [H.accent6, H.accent1], valAxisMaxVal: 80, valAxisMinVal: 0, valAxisMajorUnit: 20,
  dataLabelFormatCode: "0.0", showLegend: true, legendPos: "b", legendFontSize: 12, legendFontFace: "+mn-lt",
}));
bullet(s, [
  ["트램이 생기면", "대전에 순환 간선이 생기고 철도역이 가까워진다."],
  ["그래도 노인은", `걷거나 버스를 한 번 타서 15분 안에 철도역에 닿는 노인은 ${R["노인_걷기버스"]}%. 시민(${R["시민_걷기버스"]}%)보다 ${gap}%p 낮다. 걸음이 느려 같은 시간에 덜 간다.`],
  ["그런데 버스는", "트램 이전에 짜인 그대로다. 일부는 트램과 같은 길을 달리고, 버스를 새로 사기는 어렵다."],
], { x: 6.95, y: 1.35, w: 5.78, h: 4.35 });
T(s, "계산: SGIS 2024 집계구(3,050개) 인구. 1호선 22·트램 45개 역. 걷기 = 직선 × 1.3 ÷ 속도(시민 1.0, 65세 이상 0.7 m/s). 버스 = 배차 ÷ 2 대기 + 14.4 km/h 탑승, 갈아타지 않음.", { x: 0.6, y: 5.75, w: 12.13, h: 0.3, fontSize: 10, color: C.accent3 });
s.addShape(pres.ShapeType.roundRect, { x: 0.6, y: 6.1, w: 12.13, h: 0.75, rectRadius: 0.08, fill: { color: C.text2 }, line: { type: "none" } });
T(s, "질문: 트램과 겹치는 버스를 줄여, 그 버스로 노인 동네와 트램역을 이으면 — 새 버스 없이 노인의 이동이 나아질까?", { x: 0.9, y: 6.1, w: 11.6, h: 0.75, fontSize: 16, bold: true, color: C.background1, valign: "middle" });
s.addNotes(`트램 2호선이 생기면 대전에 순환 간선이 생기고 철도역이 가까워집니다. 그런데 1호선과 트램을 합쳐도, 걷거나 버스를 한 번 타서 15분 안에 철도역에 닿는 노인은 ${R["노인_걷기버스"]}%, 절반뿐입니다. 시민보다 ${gap}%p 낮습니다. 걸음이 느려 같은 시간에 덜 가기 때문입니다. 한편 버스 노선은 트램 이전 그대로라 일부는 트램과 같은 길을 달리고, 버스를 새로 사기는 어렵습니다. 그래서 겹치는 버스를 노인 동네와 트램역을 잇는 데 쓰면 어떨까, 이것이 저희 질문입니다.`);

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

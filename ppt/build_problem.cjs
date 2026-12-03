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
// 숫자: ppt/station_walk.py -> ppt/station_walk_result.json (대전 전체)
const R = require("./station_walk_result.json")["대전"];
s = add("CONTENT", "문제 제기");
s.addText("트램이 생겨도 노인 4명 중 3명은 정거장이 멀다", { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "1호선만", labels: ["전체 시민 (15분 = 900 m)", "65세 이상 (15분 = 630 m)"], values: [R["전체_1호선"], R["노인_1호선"]] },
  { name: "1호선 + 트램", labels: ["전체 시민 (15분 = 900 m)", "65세 이상 (15분 = 630 m)"], values: [R["전체_트램포함"], R["노인_트램포함"]] },
], Object.assign(chartBase("정거장까지 걸어서 15분 안에 사는 비율 (%)"), {
  x: 0.6, y: 1.35, w: 6.0, h: 4.35, barDir: "col", barGapWidthPct: 60,
  chartColors: [H.accent6, H.accent1], valAxisMaxVal: 60, valAxisMinVal: 0, valAxisMajorUnit: 20,
  dataLabelFormatCode: "0.0", showLegend: true, legendPos: "b", legendFontSize: 12, legendFontFace: "+mn-lt",
}));
bullet(s, [
  ["트램이 생기면", `역까지 걸어서 15분 안에 사는 시민이 ${R["전체_1호선"]}% → ${R["전체_트램포함"]}%로 늘어난다. 그래도 10명 중 6명은 걸어서 못 간다.`],
  ["노인은 더 어렵다", `같은 15분에 630 m밖에 못 걸어 ${R["노인_트램포함"]}%에 그친다. 노인도 900 m를 걷는다면 ${R["노인900_트램포함"]}% — 사는 곳이 아니라 느린 걸음 때문이다.`],
  ["그런데 버스는", "트램 이전에 짜인 그대로다. 일부는 트램과 같은 길을 달리고, 버스를 새로 사기는 어렵다."],
], { x: 6.95, y: 1.35, w: 5.78, h: 4.35 });
T(s, "계산: SGIS 2024 집계구(3,050개) 인구, 1호선 22개·트램 45개 정거장에서 OSM 도로를 따라 걷는 거리. 걷는 속도 시민 1.0 m/s, 65세 이상 0.7 m/s.", { x: 0.6, y: 5.75, w: 12.13, h: 0.3, fontSize: 10, color: C.accent3 });
s.addShape(pres.ShapeType.roundRect, { x: 0.6, y: 6.1, w: 12.13, h: 0.75, rectRadius: 0.08, fill: { color: C.text2 }, line: { type: "none" } });
T(s, "질문: 트램과 겹치는 버스를 줄여, 그 버스로 노인 동네와 트램역을 이으면 — 새 버스 없이 노인의 이동이 나아질까?", { x: 0.9, y: 6.1, w: 11.6, h: 0.75, fontSize: 16, bold: true, color: C.background1, valign: "middle" });
s.addNotes(`트램 2호선이 생기면 정거장까지 걸어서 15분 안에 사는 시민은 ${R["전체_1호선"]}%에서 ${R["전체_트램포함"]}%로 늘어납니다. 그래도 10명 중 6명은 걸어서 갈 수 없습니다. 노인은 더 어렵습니다. 같은 15분에 630미터밖에 못 걸어서, 트램이 생겨도 ${R["노인_트램포함"]}%, 4명 중 1명뿐입니다. 노인이 역에서 먼 곳에 사는 게 아니라, 걸음이 느려서입니다. 그런데 버스 노선은 트램 이전 그대로라 일부는 트램과 같은 길을 달립니다. 버스를 새로 살 수는 없으니, 겹치는 버스를 노인 동네와 트램역을 잇는 데 쓰면 어떨까 — 이것이 저희 질문입니다.`);

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

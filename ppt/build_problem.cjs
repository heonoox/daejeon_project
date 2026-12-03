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
const house = (s, x, y, c) => s.addShape(pres.ShapeType.pentagon, { x, y, w: 0.32, h: 0.3, rotate: 270, fill: { color: c }, line: { type: "none" } });
let s;

// ---------- 문제 제기 1: 같은 길 ----------
s = add("CONTENT", "문제 제기");
s.addText("트램이 들어와도 버스가 그대로라면, 같은 길을 두 번 달린다", { placeholder: "title" });
// 그림: 트램선과 나란히 달리는 버스선
s.addShape(pres.ShapeType.roundRect, { x: 0.6, y: 1.4, w: 5.9, h: 4.3, rectRadius: 0.1, fill: { color: C.background2 }, line: { type: "none" } });
s.addShape(pres.ShapeType.line, { x: 1.0, y: 2.9, w: 5.1, h: 0, line: { color: C.text2, width: 9 } });
[1.3, 2.5, 3.7, 4.9].forEach((x) => s.addShape(pres.ShapeType.ellipse, { x, y: 2.72, w: 0.36, h: 0.36, fill: { color: C.background1 }, line: { color: C.text2, width: 3 } }));
T(s, "트램 2호선", { x: 1.0, y: 2.2, w: 3, h: 0.4, fontSize: 15, bold: true, color: C.text2 });
s.addShape(pres.ShapeType.line, { x: 1.0, y: 3.55, w: 5.1, h: 0, line: { color: C.accent1, width: 3, dashType: "dash" } });
T(s, "기존 버스 노선", { x: 1.0, y: 3.7, w: 3, h: 0.4, fontSize: 15, bold: true, color: C.accent1 });
T(s, "같은 길, 같은 승객을 버스와 트램이 나눠 태운다", { x: 1.0, y: 4.5, w: 5.1, h: 0.8, fontSize: 14, color: C.text1, align: "center" });
bullet(s, [
  ["바뀌는 상황", "트램 2호선 개통 예정. 본선 33.9 km 순환, 정거장 45곳. 대전 대중교통에 간선이 생긴다."],
  ["문제", "지금 버스 노선은 트램이 없을 때 짜였다. 트램이 생겨도 그대로 두면, 트램과 같은 길을 달리는 버스가 생긴다."],
  ["그래서", "한정된 버스가 이미 트램이 다니는 곳에 쓰이고, 버스가 더 필요한 곳에는 돌아가지 못한다."],
], { x: 6.9, y: 1.4, w: 5.83, h: 4.3 });
T(s, "출처: 대전시 트램 사업개요(daejeon.go.kr/djTram), 대전도시철도 2호선 기본계획(변경, 2024.05)", { x: 0.6, y: 6.55, w: 12.1, h: 0.3, fontSize: 10, color: C.accent3 });
s.addNotes("트램 2호선이 개통하면 대전 대중교통에 굵은 간선이 생깁니다. 그런데 지금 버스 노선은 트램이 없을 때 짜인 것이라, 그대로 두면 트램과 같은 길을 달리는 버스가 생깁니다. 버스는 한정돼 있는데, 그 버스가 이미 트램이 다니는 곳에 쓰이는 겁니다.");

// ---------- 문제 제기 2: 역에서 먼 노인 ----------
s = add("CONTENT", "문제 제기");
s.addText("트램은 역 근처만 태운다 — 역에서 먼 노인은 남는다", { placeholder: "title" });
s.addShape(pres.ShapeType.roundRect, { x: 0.6, y: 1.4, w: 5.9, h: 4.3, rectRadius: 0.1, fill: { color: C.background2 }, line: { type: "none" } });
s.addShape(pres.ShapeType.ellipse, { x: 0.95, y: 2.0, w: 2.6, h: 2.6, fill: { color: C.accent6, transparency: 55 }, line: { color: C.accent1, width: 1.5, dashType: "dash" } });
s.addShape(pres.ShapeType.ellipse, { x: 2.07, y: 3.12, w: 0.36, h: 0.36, fill: { color: C.background1 }, line: { color: C.text2, width: 3 } });
T(s, "트램역", { x: 1.75, y: 3.5, w: 1.0, h: 0.3, fontSize: 12, bold: true, color: C.text2, align: "center" });
T(s, "걸어서 갈 수 있는 거리", { x: 0.95, y: 4.65, w: 2.6, h: 0.3, fontSize: 11, color: C.accent1, align: "center" });
[[1.5, 2.45], [2.7, 2.35], [1.35, 3.75], [2.85, 3.85]].forEach(([x, y]) => house(s, x, y, C.accent3));
[[4.6, 2.2], [5.1, 2.6], [4.4, 2.95], [5.0, 3.3], [4.7, 3.75], [5.3, 3.95]].forEach(([x, y]) => house(s, x, y, C.accent2));
T(s, "역에서 먼 동네\n(노인)", { x: 4.2, y: 4.35, w: 1.9, h: 0.6, fontSize: 12, bold: true, color: C.accent2, align: "center" });
s.addShape(pres.ShapeType.line, { x: 3.6, y: 3.3, w: 0.7, h: 0, line: { color: C.accent4, width: 2, dashType: "dash", endArrowType: "triangle" } });
T(s, "?", { x: 3.75, y: 2.75, w: 0.4, h: 0.45, fontSize: 22, bold: true, color: C.accent4, align: "center" });
bullet(s, [
  ["트램은 간선", "역까지 걸어올 수 있는 사람만 태운다. 역까지 데려다줄 지선이 있어야 제 역할을 한다(간선 + 지선의 위계, 김지수 강사)."],
  ["노인에게 더 큰 벽", "대전 65세 이상 17.8%(2024). 노인은 걸음이 느리고 운전이 어려워, 역까지 거리가 더 큰 벽이 된다."],
  ["그래서 문제", "트램이라는 큰 개선의 효과가 가장 필요한 사람에게 가장 적게 간다. 그런데 버스를 새로 사기는 어렵다."],
], { x: 6.9, y: 1.4, w: 5.83, h: 4.3 });
s.addShape(pres.ShapeType.roundRect, { x: 0.6, y: 5.95, w: 12.13, h: 0.8, rectRadius: 0.08, fill: { color: C.text2 }, line: { type: "none" } });
T(s, "질문: 트램과 겹치는 버스를 줄여, 그 버스로 노인 동네와 트램역을 이으면 — 새 버스 없이 노인의 이동이 나아질까?", { x: 0.9, y: 5.95, w: 11.6, h: 0.8, fontSize: 16, bold: true, color: C.background1, valign: "middle" });
s.addNotes("트램은 간선이라 역 근처 사람만 태웁니다. 역에서 먼 사람은 역까지 데려다줄 지선이 있어야 합니다. 이 거리는 걸음이 느리고 운전이 어려운 노인에게 더 큰 벽입니다. 결국 트램이라는 큰 개선이 가장 필요한 사람에게 가장 적게 가는 것, 이것이 문제입니다. 버스를 새로 살 수는 없으니, 겹치는 버스를 노인 동네로 돌리면 어떨까 — 이것이 저희 질문입니다.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

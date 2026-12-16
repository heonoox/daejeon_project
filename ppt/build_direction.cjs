const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/e93c29a1-ce0d-4b8c-a47c-a07f8457ffd8_8930bb7a-4f1a-4d3e-9921-e978842a9bf0/pptx/scripts/apply_theme.js");

const OUT = process.argv[2] || "ppt/04_진행방향.pptx";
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

pres.addSection({ title: "진행 방향" });

const bullet = (s, items, o) => T(s, items.map(([h, b], i) => [
  { text: h, options: { bold: true, color: C.accent1, breakLine: true } },
  { text: b, options: { breakLine: i < items.length - 1, paraSpaceAfter: 10 } },
]).flat(), Object.assign({ fontSize: 15, lineSpacingMultiple: 1.15 }, o));
const house = (s, x, y, c) => s.addShape(pres.ShapeType.pentagon, { x, y, w: 0.32, h: 0.3, rotate: 270, fill: { color: c }, line: { type: "none" } });
let s;

// ---------- 진행 방향 ----------
s = add("CONTENT", "진행 방향");
s.addText("진행 방향 — 시간표로 먼저 재고, 실제로 움직여 확인한다", { placeholder: "title" });

// 위: 흐름 4칸
const steps = [
  ["정적 분석", "시간표대로 다니면 노인이 얼마나 빨리 가나?", C.accent1],
  ["정적 분석 한계", "기다림·환승·혼잡·정체는 알 수 없다", C.accent3],
  ["SUMO 시뮬레이션", "사람·버스·차가 실제로 움직이면?", C.accent5],
  ["교차검증", "두 방법의 결과가 같은 방향인가?", C.text2],
];
const BW = 2.75, GAP = 0.38, Y0 = 1.4;
steps.forEach(([h, b, col], i) => {
  const x = 0.6 + i * (BW + GAP);
  s.addShape(pres.ShapeType.roundRect, { x, y: Y0, w: BW, h: 1.45, rectRadius: 0.08, fill: { color: C.background2 }, line: { color: col, width: 2 } });
  circleNum(s, x + 0.15, Y0 + 0.15, i + 1, col);
  T(s, h, { x: x + 0.75, y: Y0 + 0.15, w: BW - 0.9, h: 0.5, fontSize: 15, bold: true, color: col, valign: "middle" });
  T(s, b, { x: x + 0.2, y: Y0 + 0.75, w: BW - 0.4, h: 0.6, fontSize: 12.5 });
  if (i < steps.length - 1) s.addShape(pres.ShapeType.rightArrow, { x: x + BW + 0.06, y: Y0 + 0.57, w: 0.26, h: 0.32, fill: { color: C.accent3 }, line: { type: "none" } });
});

// 아래: 무엇을 재나 (노인 중심)
const hd = (t) => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.text2 }, fontSize: 13, valign: "middle" } });
const cell = (t, o) => ({ text: t, options: Object.assign({ fontSize: 12.5, valign: "middle" }, o) });
const rows = [
  [hd("무엇을 보나"), hd("정적 분석"), hd("SUMO")],
  [cell("노인 이동 시간 (병원·복지관·시장)", { bold: true }), cell("시간표 최단 경로"), cell("승객별 실제 도착 시간")],
  [cell("지선 → 트램 환승 대기", { bold: true }), cell("배차 ÷ 2 (이론값)"), cell("실제로 기다린 시간")],
  [cell("102·605 감차 후 혼잡", { bold: true }), cell("실측 재차 × 배차 비율"), cell("차 안 인원, 못 탄 사람")],
  [cell("82개 동 형평성", { bold: true }), cell("동별 이동 시간 변화"), cell("102·605가 지나는 동의 통행시간")],
];
s.addTable(rows, { x: 0.6, y: 3.15, w: 12.13, colW: [4.33, 3.9, 3.9], rowH: 0.42, border: { type: "solid", color: "DDE3E8", pt: 1 }, fill: { color: C.background1 }, color: C.text1, fontFace: "Malgun Gothic", margin: [0, 0.12, 0, 0.12] });

// 맨 아래: 비교 시나리오 띠
s.addShape(pres.ShapeType.roundRect, { x: 0.6, y: 5.6, w: 12.13, h: 1.05, rectRadius: 0.08, fill: { color: C.text2 }, line: { type: "none" } });
T(s, [
  { text: "세 경우를 비교한다", options: { bold: true, color: C.accent6, breakLine: true, fontSize: 13 } },
  { text: "① 현재 (트램 + 지금 버스)    ② 지선 + 102·605 감차    ③ ② + 시간 맞춤 (지선이 트램 출발 3분 전 도착)", options: { color: C.background1 } },
], { x: 0.9, y: 5.6, w: 11.6, h: 1.05, fontSize: 15, valign: "middle" });

s.addNotes("먼저 시간표대로 다닌다고 보고 노인이 병원·복지관·시장까지 얼마나 빨리 가는지 계산했습니다. 하지만 이것만으로는 실제로 기다리는 시간이나 버스가 꽉 차는지를 알 수 없어서, 사람과 버스, 승용차가 실제로 움직이는 가상 대전을 SUMO로 만들었습니다. 마지막으로 두 방법의 결과가 같은 방향인지 확인했습니다. 비교는 현재, 지선과 감차, 여기에 시간 맞춤까지 더한 세 경우입니다.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

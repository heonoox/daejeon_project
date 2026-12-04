const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/e93c29a1-ce0d-4b8c-a47c-a07f8457ffd8_8930bb7a-4f1a-4d3e-9921-e978842a9bf0/pptx/scripts/apply_theme.js");

const OUT = process.argv[2] || "ppt/02_개편안_진행방향.pptx";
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

pres.addSection({ title: "개편안·진행 방향" });

const bullet = (s, items, o) => T(s, items.map(([h, b], i) => [
  { text: h, options: { bold: true, color: C.accent1, breakLine: true } },
  { text: b, options: { breakLine: i < items.length - 1, paraSpaceAfter: 10 } },
]).flat(), Object.assign({ fontSize: 15, lineSpacingMultiple: 1.15 }, o));
let s;

// ---------- 개편안 + 진행 방향 (1장) ----------
// 수치(감차 노선·배차·대수)는 넣지 않는다: 트램과 겹치는 노선은 정적 분석으로 따로 구해 다시 쓴다
const ORANGE = H.accent2;

s = pres.addSlide({ sectionTitle: "개편안·진행 방향" });
s.background = { color: "FFFFFF" };
s.addShape(pres.ShapeType.rect, { x: 0, y: 0, w: 13.333, h: 0.07, fill: { color: H.dk2 }, line: { type: "none" } });
s.addText("2", { isTextBox: true, x: 0.67, y: 0.42, w: 0.31, h: 0.31, shape: pres.ShapeType.ellipse, fill: { color: C.accent1 }, color: C.background1, bold: true, fontSize: 12, align: "center", valign: "middle", margin: 0 });
T(s, "개편안 · 진행 방향", { x: 1.06, y: 0.42, w: 3, h: 0.31, fontSize: 13, bold: true, color: C.accent1, valign: "middle" });
T(s, [{ text: "트램과 겹치는 버스를 줄여, " }, { text: "노인 동네 지선", options: { color: ORANGE } }, { text: "으로 돌린다" }],
  { x: 0.67, y: 0.85, w: 12, h: 0.6, fontSize: 28, bold: true, color: C.text2, valign: "middle" });

// ===== 위: 개편 방향 (겹치는 노선 감차 → 남는 버스 → 지선) =====
const AY = 1.7;
T(s, "개편 방향 — 새 버스 없이, 있는 버스를 옮긴다", { x: 0.67, y: AY - 0.05, w: 8, h: 0.3, fontSize: 13, bold: true, color: C.accent3 });
const pcard = (x, w, fill, bar, head, lines) => {
  const y = AY + 0.35;
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h: 2.2, rectRadius: 0.1, fill: { color: fill }, line: { type: "none" } });
  if (bar) s.addShape(pres.ShapeType.rect, { x, y: y + 0.12, w: 0.06, h: 1.96, fill: { color: bar }, line: { type: "none" } });
  T(s, head, { x: x + 0.22, y: y + 0.15, w: w - 0.4, h: 0.45, fontSize: 16, bold: true, color: C.text2 });
  T(s, lines.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < lines.length - 1 } })), { x: x + 0.22, y: y + 0.7, w: w - 0.4, h: 1.4, fontSize: 13, valign: "top", paraSpaceAfter: 6 });
};
pcard(0.67, 3.6, C.background2, null, "① 줄인다", ["트램과 겹치는 버스 노선", "배차를 늘려 운행 버스를 줄인다", "대상 노선·배차는 정적 분석으로 정할 예정"]);
s.addShape(pres.ShapeType.rightArrow, { x: 4.37, y: AY + 1.25, w: 0.4, h: 0.4, fill: { color: C.accent3 }, line: { type: "none" } });
s.addShape(pres.ShapeType.ellipse, { x: 4.87, y: AY + 0.55, w: 1.8, h: 1.8, fill: { color: C.text2 }, line: { type: "none" } });
T(s, "② 남는 버스", { x: 4.87, y: AY + 0.95, w: 1.8, h: 0.3, fontSize: 11, color: C.accent6, align: "center" });
T(s, "새 버스 없이", { x: 4.87, y: AY + 1.3, w: 1.8, h: 0.5, fontSize: 18, bold: true, color: C.background1, align: "center", valign: "middle" });
s.addShape(pres.ShapeType.rightArrow, { x: 6.77, y: AY + 1.25, w: 0.4, h: 0.4, fill: { color: C.accent3 }, line: { type: "none" } });
pcard(7.27, 5.4, "FFF4EA", ORANGE, "③ 잇는다 — 노인 동네 → 가까운 트램역 지선", ["버스를 타도 역까지 오래 걸리는 노인 동네에 지선을 놓는다", "지선이 트램 출발에 맞춰 도착하게 시간을 맞춘다", "어느 동네에, 몇 개, 몇 대씩은 정적 분석으로 정할 예정"]);

// 시나리오 띠
const SY = 4.62;
s.addShape(pres.ShapeType.roundRect, { x: 0.67, y: SY, w: 12.0, h: 0.55, rectRadius: 0.08, fill: { color: C.text2 }, line: { type: "none" } });
T(s, [
  { text: "세 경우를 비교할 것   ", options: { bold: true, color: C.accent6 } },
  { text: "① 현재 (트램 + 지금 버스)      ② 지선 + 겹치는 노선 감차      ③ ② + 시간 맞춤 (지선이 트램 출발 전에 도착)", options: { color: C.background1 } },
], { x: 0.92, y: SY, w: 11.6, h: 0.55, fontSize: 13, valign: "middle" });

// ===== 아래: 진행 방향 (4단계) =====
const PY = 5.42;
T(s, "분석 진행 방향 — 정적 분석으로 수치를 얻고, 그 한계는 동적 분석으로 보완한다", { x: 0.67, y: PY, w: 10, h: 0.3, fontSize: 13, bold: true, color: C.accent3 });
// 정적 분석 → (한계) → 동적 분석 → 교차검증 : 각 단계에서 "얻을 수치"를 적는다
const BY = PY + 0.36, BH = 1.3;
const box = (x, w, col, n, title, sub, lines) => {
  s.addShape(pres.ShapeType.roundRect, { x, y: BY, w, h: BH, rectRadius: 0.08, fill: { color: "FFFFFF" }, line: { color: col, width: 1.5 } });
  circleNum(s, x + 0.12, BY + 0.1, n, col);
  T(s, [{ text: title, options: { bold: true, color: col } }, { text: "  " + sub, options: { fontSize: 10, color: C.accent3 } }], { x: x + 0.68, y: BY + 0.1, w: w - 0.75, h: 0.5, fontSize: 13, valign: "middle" });
  if (lines) T(s, lines.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < lines.length - 1 } })), { x: x + 0.12, y: BY + 0.62, w: w - 0.22, h: BH - 0.66, fontSize: 10.5, valign: "top", paraSpaceAfter: 2 });
};
const arrow = (x) => s.addShape(pres.ShapeType.rightArrow, { x, y: BY + 0.52, w: 0.25, h: 0.26, fill: { color: C.accent3 }, line: { type: "none" } });
box(0.67, 4.2, C.accent1, 1, "정적 분석", "시간표 기준 · 얻을 수치", [
  "노인이 1호선·트램역까지 걸리는 시간",
  "버스를 타도 30분 넘는 노인 → 지선 놓을 동네",
  "겹치는 노선 · 감차로 남는 버스 대수",
]);
arrow(4.92);
// 한계 칩: 정적 분석으로는 못 보는 것 → 동적 분석으로 넘김
s.addShape(pres.ShapeType.roundRect, { x: 5.22, y: BY, w: 1.95, h: BH, rectRadius: 0.08, fill: { color: C.background2 }, line: { type: "none" } });
T(s, [{ text: "정적 분석의 한계", options: { bold: true, color: C.accent3, breakLine: true } },
      { text: "기다림·환승 대기", options: { breakLine: true } }, { text: "감차 노선 혼잡", options: { breakLine: true } }, { text: "도로 정체" }],
  { x: 5.27, y: BY, w: 1.85, h: BH, fontSize: 10.5, align: "center", valign: "middle" });
arrow(7.22);
box(7.52, 3.6, C.accent5, 2, "동적 분석", "SUMO · 얻을 수치", [
  "실제 대기·환승 시간 (시간 맞춤 효과)",
  "감차 노선 버스 혼잡 (재차인원)",
  "정체까지 넣은 노인 이동시간",
]);
arrow(11.17);
s.addShape(pres.ShapeType.roundRect, { x: 11.47, y: BY, w: 1.2, h: BH, rectRadius: 0.08, fill: { color: C.text2 }, line: { type: "none" } });
T(s, [{ text: "교차검증", options: { bold: true, fontSize: 13, breakLine: true } }, { text: "두 결과가 같은 방향이면 결론", options: { fontSize: 10, color: C.accent6 } }],
  { x: 11.5, y: BY, w: 1.14, h: BH, color: C.background1, align: "center", valign: "middle" });
T(s, "링앤스포크 대전 · 8조 팔팔한도시", { x: 10.2, y: 7.13, w: 2.46, h: 0.22, fontSize: 8, color: C.accent3, align: "right", valign: "middle" });

s.addNotes(`저희가 하려는 개편 방향입니다. 새 버스를 사지 않고, 있는 버스를 옮기려고 합니다. 먼저 트램과 같은 길을 달리는 버스 노선의 배차를 늘려 운행 버스를 줄이고, 그렇게 남는 버스로 노인 동네에서 가까운 트램역까지 가는 지선을 만들겠습니다. 지선은 트램 출발에 맞춰 도착하도록 시간을 맞추겠습니다. 어느 노선을 얼마나 줄일지, 지선을 어느 동네에 몇 개 놓을지는 정적 분석으로 정하겠습니다. 비교는 지금 그대로, 지선과 감차, 여기에 시간 맞춤까지 한 경우, 세 가지로 하겠습니다.\n분석은 두 단계로 하겠습니다. 먼저 정적 분석으로, 시간표대로 다닌다고 보고 노인이 역까지 걸리는 시간, 버스를 타도 30분이 넘는 노인이 사는 동네, 트램과 겹치는 노선과 감차로 남는 버스 대수를 구하겠습니다. 이 수치로 지선 위치와 효과를 분석하겠습니다. 다만 정적 분석은 시간표 그대로라서, 실제로 기다리고 갈아타는 시간, 감차한 노선이 얼마나 붐비는지, 도로 정체는 알 수 없습니다. 이 한계는 동적 분석으로 보완하겠습니다. SUMO로 사람과 버스, 차가 실제로 움직이는 가상 대전을 만들어 대기·환승 시간과 혼잡을 확인하고, 마지막으로 두 결과가 같은 방향인지 교차검증해서 결론을 내겠습니다.`);

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

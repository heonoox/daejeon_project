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
// 버스 대수 = 왕복 시간(운행시간 x 2) ÷ 배차, 올림 (bus_route_list.json runTimeMin)
const R = Object.fromEntries(require("../public/data/bus/bus_route_list.json").routes.map((r) => [r.routeNo, r]));
const need = (no, hw) => Math.ceil((2 * R[no].runTimeMin) / hw);
const CUT = [["102", 8, 12], ["605", 11, 16]].map(([no, a, b]) => ({ no, a, b, before: need(no, a), after: need(no, b) }));
const SPARE = CUT.reduce((t, c) => t + c.before - c.after, 0);
console.assert(SPARE === 13, "남는 버스 " + SPARE);
const ORANGE = H.accent2;

s = pres.addSlide({ sectionTitle: "개편안·진행 방향" });
s.background = { color: "FFFFFF" };
s.addShape(pres.ShapeType.rect, { x: 0, y: 0, w: 13.333, h: 0.07, fill: { color: H.dk2 }, line: { type: "none" } });
s.addText("2", { isTextBox: true, x: 0.67, y: 0.42, w: 0.31, h: 0.31, shape: pres.ShapeType.ellipse, fill: { color: C.accent1 }, color: C.background1, bold: true, fontSize: 12, align: "center", valign: "middle", margin: 0 });
T(s, "개편안 · 진행 방향", { x: 1.06, y: 0.42, w: 3, h: 0.31, fontSize: 13, bold: true, color: C.accent1, valign: "middle" });
T(s, [{ text: "트램과 겹치는 버스 " }, { text: `${SPARE}대`, options: { color: ORANGE } }, { text: "를 노인 동네 지선으로 돌린다" }],
  { x: 0.67, y: 0.85, w: 12, h: 0.6, fontSize: 28, bold: true, color: C.text2, valign: "middle" });

// ===== 위: 개편안 (감차 → 13대 → 지선 3개) =====
const AY = 1.7, AH = 2.75;
T(s, "개편 방향 — 새 버스 없이, 있는 버스를 옮긴다", { x: 0.67, y: AY - 0.05, w: 8, h: 0.3, fontSize: 13, bold: true, color: C.accent3 });
// 1) 감차
CUT.forEach((c, i) => {
  const y = AY + 0.35 + i * 1.15;
  s.addShape(pres.ShapeType.roundRect, { x: 0.67, y, w: 3.2, h: 1.0, rectRadius: 0.1, fill: { color: C.background2 }, line: { type: "none" } });
  T(s, `${c.no}번`, { x: 0.87, y: y + 0.1, w: 1.2, h: 0.35, fontSize: 16, bold: true, color: C.text2 });
  T(s, [{ text: `배차 ${c.a}분 → ` }, { text: `${c.b}분`, options: { bold: true, color: ORANGE } }], { x: 0.87, y: y + 0.5, w: 2.0, h: 0.35, fontSize: 13 });
  T(s, `${c.before}대 → ${c.after}대`, { x: 2.5, y: y + 0.5, w: 1.25, h: 0.35, fontSize: 12, color: C.accent3, align: "right" });
});
// 2) 남는 버스
s.addShape(pres.ShapeType.rightArrow, { x: 3.97, y: AY + 1.3, w: 0.4, h: 0.4, fill: { color: C.accent3 }, line: { type: "none" } });
s.addShape(pres.ShapeType.ellipse, { x: 4.47, y: AY + 0.62, w: 1.75, h: 1.75, fill: { color: C.text2 }, line: { type: "none" } });
T(s, "남는 버스", { x: 4.47, y: AY + 0.95, w: 1.75, h: 0.3, fontSize: 11, color: C.accent6, align: "center" });
T(s, `${SPARE}대`, { x: 4.47, y: AY + 1.25, w: 1.75, h: 0.6, fontSize: 30, bold: true, color: C.background1, align: "center", valign: "middle" });
T(s, "필요 버스 = 왕복 시간 ÷ 배차 (올림)", { x: 3.97, y: AY + 2.45, w: 2.8, h: 0.25, fontSize: 9, color: C.accent3, align: "center" });
s.addShape(pres.ShapeType.rightArrow, { x: 6.32, y: AY + 1.3, w: 0.4, h: 0.4, fill: { color: C.accent3 }, line: { type: "none" } });
// 3) 지선 3개 — 어느 동네인지는 정적 분석에서 정하므로 여기서는 빈칸(①②③)으로 둔다
[1, 2, 3].forEach((n, i) => {
  const y = AY + 0.35 + i * 0.68;
  s.addShape(pres.ShapeType.roundRect, { x: 6.82, y, w: 5.84, h: 0.56, rectRadius: 0.1, fill: { color: "FFF4EA" }, line: { type: "none" } });
  s.addShape(pres.ShapeType.rect, { x: 6.82, y: y + 0.06, w: 0.06, h: 0.44, fill: { color: ORANGE }, line: { type: "none" } });
  T(s, [{ text: `지선 ${n}`, options: { bold: true, color: C.text2 } }, { text: "   노인 동네 → 가까운 트램역" }], { x: 7.02, y, w: 4.2, h: 0.56, fontSize: 13, valign: "middle" });
  T(s, "4대", { x: 11.3, y, w: 1.25, h: 0.56, fontSize: 13, bold: true, color: ORANGE, align: "right", valign: "middle" });
});
T(s, [{ text: "어느 동네에 놓을지는 " }, { text: "① 정적 분석", options: { bold: true, color: C.accent1 } }, { text: "으로 정할 예정  ·  12대 운행, 1대 예비" }],
  { x: 6.82, y: AY + 2.38, w: 5.84, h: 0.3, fontSize: 10.5, color: C.accent3 });

// 시나리오 띠
const SY = 4.62;
s.addShape(pres.ShapeType.roundRect, { x: 0.67, y: SY, w: 12.0, h: 0.55, rectRadius: 0.08, fill: { color: C.text2 }, line: { type: "none" } });
T(s, [
  { text: "세 경우를 비교할 것   ", options: { bold: true, color: C.accent6 } },
  { text: "① 현재 (트램 + 지금 버스)      ② 지선 + 102·605 감차      ③ ② + 시간 맞춤 (지선이 트램 출발 3분 전 도착)", options: { color: C.background1 } },
], { x: 0.92, y: SY, w: 11.6, h: 0.55, fontSize: 13, valign: "middle" });

// ===== 아래: 진행 방향 (4단계) =====
const PY = 5.42;
T(s, "분석 진행 방향", { x: 0.67, y: PY, w: 4, h: 0.3, fontSize: 13, bold: true, color: C.accent3 });
const STEPS = [
  ["정적 분석", "시간표 기준으로 지선 위치를 정하고 노인 이동시간을 잰다", C.accent1],
  ["한계 확인", "기다림·환승·혼잡은 시간표만으로 알 수 없다", C.accent3],
  ["SUMO 시뮬레이션", "사람·버스·차를 실제처럼 움직여 혼잡까지 본다", C.accent5],
  ["교차검증", "두 결과가 같은 방향인지 비교해 결론을 낸다", C.text2],
];
const BW = 2.75, BG = 0.33;
STEPS.forEach(([h, b, col], i) => {
  const x = 0.67 + i * (BW + BG), y = PY + 0.35;
  s.addShape(pres.ShapeType.roundRect, { x, y, w: BW, h: 1.05, rectRadius: 0.08, fill: { color: "FFFFFF" }, line: { color: col, width: 1.5 } });
  circleNum(s, x + 0.12, y + 0.12, i + 1, col);
  T(s, h, { x: x + 0.7, y: y + 0.12, w: BW - 0.8, h: 0.5, fontSize: 13, bold: true, color: col, valign: "middle" });
  T(s, b, { x: x + 0.15, y: y + 0.64, w: BW - 0.3, h: 0.38, fontSize: 10.5 });
  if (i < STEPS.length - 1) s.addShape(pres.ShapeType.rightArrow, { x: x + BW + 0.05, y: y + 0.4, w: 0.23, h: 0.26, fill: { color: C.accent3 }, line: { type: "none" } });
});
T(s, "링앤스포크 대전 · 8조 팔팔한도시", { x: 10.2, y: 7.13, w: 2.46, h: 0.22, fontSize: 8, color: C.accent3, align: "right", valign: "middle" });

s.addNotes(`저희가 하려는 개편 방향입니다. 새 버스를 사지 않고, 트램과 겹치는 버스를 노인 동네로 옮기려고 합니다. 트램과 가장 많이 겹치는 102번은 배차를 8분에서 12분으로, 605번은 11분에서 16분으로 늘릴 계획입니다. 필요한 버스는 왕복 시간을 배차로 나눠 구하는데, 이렇게 하면 102번은 ${CUT[0].before}대에서 ${CUT[0].after}대로, 605번은 ${CUT[1].before}대에서 ${CUT[1].after}대로 줄어 적게 잡아도 ${SPARE}대가 남습니다. 이 버스로 노인 동네에서 가까운 트램역까지 가는 지선 3개를 4대씩 만들 것이고, 어느 동네에 놓을지는 정적 분석으로 정하겠습니다. 비교는 지금 그대로, 지선과 감차, 여기에 지선이 트램 출발 3분 전에 도착하도록 시간을 맞춘 경우, 세 가지로 하겠습니다. 분석은 먼저 시간표대로 다닌다고 보고 지선 위치와 노인 이동시간을 정적으로 계산하고, 시간표만으로는 기다림과 혼잡을 알 수 없기 때문에 사람과 버스, 차가 실제로 움직이는 가상 대전을 SUMO로 만들어 확인하겠습니다. 마지막으로 두 결과가 같은 방향인지 교차검증해서 결론을 내겠습니다.`);

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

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

// ---------- 문제 제기 (1장, 편집 가능한 도형·글상자로) ----------
// 디자인 원본: ppt/01_문제제기.html (1920x1080 px -> 13.333x7.5 in, 1 px = 1/144 in)
// 숫자: ppt/rail_reach.py -> ppt/rail_reach_result.json / 지도: ppt/make_map_far.py -> ppt/img/map_far30.png
const path = require("path");
const RR = require("./rail_reach_result.json");
const FAR = RR["30분넘는노인"];
const MED = RR["중앙값_분"]["노인_걷기버스"];
const ELD = 260971, DAEDEOK = 34929; // SGIS 2024 대전 노인, 대덕구 노인 (ppt/station_walk_result.json)
const px = (v) => v / 144;
const ORANGE = H.accent2;
const fmt = (n) => n.toLocaleString("en-US");
const top7 = FAR["동별"][6]["누적비율"];
console.assert(FAR["동별"].length === FAR["동수"] && top7 > 60, "rail_reach_result 확인");

s = pres.addSlide({ sectionTitle: "문제 제기" });
s.background = { color: "FFFFFF" };
s.addShape(pres.ShapeType.rect, { x: 0, y: 0, w: 13.333, h: px(10), fill: { color: H.dk2 }, line: { type: "none" } });

// 머리: 장 표시 + 제목
s.addText("1", { isTextBox: true, x: px(96), y: px(72), w: px(44), h: px(44), shape: pres.ShapeType.ellipse, fill: { color: C.accent1 }, color: C.background1, bold: true, fontSize: 12, align: "center", valign: "middle", margin: 0 });
T(s, "문제 제기", { x: px(152), y: px(72), w: 2.5, h: px(44), fontSize: 13, bold: true, color: C.accent1, valign: "middle" });
T(s, [
  { text: "트램이 생겨도, 노인 " }, { text: "3만 명", options: { color: ORANGE } }, { text: "은 역까지 30분이 넘는다" },
], { x: px(96), y: px(128), w: 12, h: px(80), fontSize: 30, bold: true, color: C.text2, valign: "middle" });

// 왼쪽: 큰 숫자
const HX = px(96), HY = px(232), HW = px(430), HH = px(611);
s.addShape(pres.ShapeType.roundRect, { x: HX, y: HY, w: HW, h: HH, rectRadius: 0.17, fill: { color: C.text2 }, line: { type: "none" } });
T(s, "버스를 한 번 타도\n역까지 30분 넘는 노인", { x: HX + 0.25, y: HY + 0.55, w: HW - 0.5, h: 0.6, fontSize: 13, color: C.accent6, lineSpacingMultiple: 1.2 });
T(s, [
  { text: fmt(FAR["합계"]), options: { fontSize: 44, bold: true } }, { text: "명", options: { fontSize: 20, bold: true } },
], { x: HX + 0.15, y: HY + 1.3, w: HW - 0.2, h: 0.9, color: C.background1, valign: "bottom" });
T(s, [
  { text: `대전 노인 ${Math.round(ELD / 10000)}만 명 중 ` }, { text: `9명에 1명`, options: { color: ORANGE, bold: true } },
  { text: "\n대덕구 노인 전체와 맞먹는 규모" },
], { x: HX + 0.25, y: HY + 2.3, w: HW - 0.4, h: 0.6, fontSize: 12, color: "DCE6EE", lineSpacingMultiple: 1.25 });
s.addShape(pres.ShapeType.line, { x: HX + 0.25, y: HY + 3.05, w: HW - 0.5, h: 0, line: { color: "4A6687", width: 0.75 } });
T(s, [
  { text: "82개 동 중 " }, { text: `${FAR["동수"]}개 동`, options: { color: ORANGE, bold: true } }, { text: "에만 있고\n" },
  { text: "7개 동", options: { color: ORANGE, bold: true } }, { text: "에 3분의 2가 몰림" },
], { x: HX + 0.25, y: HY + 3.2, w: HW - 0.35, h: 0.7, fontSize: 12.5, color: "DCE6EE", lineSpacingMultiple: 1.35 });

// 가운데: 지도 + 범례
const MX = px(567), MY = px(232), MW = px(676), MH = px(611);
s.addShape(pres.ShapeType.roundRect, { x: MX, y: MY, w: MW, h: MH, rectRadius: 0.17, fill: { color: "FFFFFF" }, line: { color: "DDE3E8", width: 1.5 } });
T(s, "동별 · 버스를 타도 역까지 30분 넘는 노인", { x: MX + 0.2, y: MY + 0.15, w: MW - 0.4, h: 0.3, fontSize: 12.5, bold: true, color: C.text2 });
T(s, "트램 2호선 개통 후 기준", { x: MX + 0.2, y: MY + 0.45, w: MW - 0.4, h: 0.22, fontSize: 9.5, color: C.accent3 });
const LEG = [["F1F3F5", "0명"], ["FDD9A8", "1~499"], ["F8AE62", "500~1,499"], ["E8832A", "1,500~2,499"], ["B9561A", "2,500명+"]];
let lx = MX + 0.2;
LEG.forEach(([c, t]) => {
  s.addShape(pres.ShapeType.rect, { x: lx, y: MY + 0.76, w: 0.11, h: 0.11, fill: { color: c }, line: { color: "CCCCCC", width: 0.5 } });
  const w = 0.12 + t.length * 0.065;
  T(s, t, { x: lx + 0.14, y: MY + 0.72, w, h: 0.2, fontSize: 8, color: C.accent3, valign: "middle" });
  lx += 0.14 + w + 0.06;
});
s.addShape(pres.ShapeType.line, { x: MX + 0.2, y: MY + 1.03, w: 0.2, h: 0, line: { color: H.dk2, width: 2.5 } });
T(s, "트램", { x: MX + 0.45, y: MY + 0.93, w: 0.4, h: 0.2, fontSize: 8, color: C.accent3, valign: "middle" });
s.addShape(pres.ShapeType.rect, { x: MX + 0.9, y: MY + 0.99, w: 0.07, h: 0.07, fill: { color: "555555" }, line: { type: "none" } });
T(s, "1호선 역", { x: MX + 1.02, y: MY + 0.93, w: 0.7, h: 0.2, fontSize: 8, color: C.accent3, valign: "middle" });
const imgH = MH - 1.35, imgW = imgH * 1039 / 1296; // map_far30.png 비율
s.addImage({ path: path.join(__dirname, "img/map_far30.png"), x: MX + (MW - imgW) / 2, y: MY + 1.2, w: imgW, h: imgH });

// 오른쪽: 상황 → 문제 → 제약 (제약은 3줄: 늘릴 수 없고 / 그대로 두면 겹치고 / 줄이면 손해)
const OV = require("./route_overlap_result.json"); // python3 ppt/route_overlap.py
const LX = px(1284), LW = px(540), GAP = 0.13, RH = [1.0, 1.1];
RH.push(px(611) - RH[0] - RH[1] - 2 * GAP);
const constraint = [
  ["늘리기 어렵다 ", "준공영제라 증차하면 차량·기사·운영 적자를 시가 떠안는다."],
  ["그대로 두면 겹친다 ", `${OV["노선수"]}개 노선 중 ${OV["30%이상"]}개는 정류장 30% 이상이 트램 300 m 안이다.`],
  ["줄이면 손해가 생긴다 ", "겹치는 노선을 줄이면 그 노선 이용자의 대기·혼잡이 늘 수 있다."],
].map(([h, b], i, a) => [
  { text: h, options: { bold: true, color: C.text2 } },
  { text: b, options: { breakLine: i < a.length - 1, paraSpaceAfter: 4 } },
]).flat();
let ry = px(232);
[
  ["상황", `트램이 생기면 노인 대부분은 걷거나 버스 한 번으로 역에 닿는다. 중앙값 ${MED}분.`, C.accent1, C.background2],
  ["문제", "그러나 3만 명은 버스를 타도 30분이 넘는다. 대전 평균이 아니라 특정 동네의 문제다.", ORANGE, "FFF4EA"],
  ["제약 — 늘릴 수도, 그대로 둘 수도 없다", constraint, C.accent3, C.background2],
].forEach(([k, body, col, bg], i) => {
  const h = RH[i], y = ry; ry += h + GAP;
  s.addShape(pres.ShapeType.roundRect, { x: LX, y, w: LW, h, rectRadius: 0.14, fill: { color: bg }, line: { type: "none" } });
  s.addShape(pres.ShapeType.rect, { x: LX, y: y + 0.08, w: 0.06, h: h - 0.16, fill: { color: col }, line: { type: "none" } });
  T(s, k, { x: LX + 0.25, y: y + 0.12, w: LW - 0.4, h: 0.25, fontSize: 11.5, bold: true, color: col });
  T(s, body, { x: LX + 0.25, y: y + 0.4, w: LW - 0.4, h: h - 0.47, fontSize: i === 2 ? 10.5 : 12, color: C.text1, lineSpacingMultiple: 1.15 });
});

// 아래: 질문 띠
const QY = px(871), QH = px(111);
s.addShape(pres.ShapeType.roundRect, { x: px(96), y: QY, w: px(1728), h: QH, rectRadius: 0.15, fill: { color: C.text2 }, line: { type: "none" } });
s.addText("질문", { isTextBox: true, x: px(140), y: QY + (QH - 0.36) / 2, w: 0.7, h: 0.36, shape: pres.ShapeType.roundRect, rectRadius: 0.18, fill: { color: "FFFFFF" }, color: C.text2, bold: true, fontSize: 13, align: "center", valign: "middle", margin: 0 });
T(s, "트램과 겹치는 버스를 줄여 노인 동네와 트램역을 이으면, 새 버스 없이 노인의 이동이 나아질까?", { x: px(270), y: QY, w: px(1520), h: QH, fontSize: 16, bold: true, color: C.background1, valign: "middle" });

// 바닥글
T(s, "계산: SGIS 2024 집계구 인구 · 1호선 22·트램 45개 역 · 노인 걷기 직선×1.3, 0.7 m/s · 버스 한 번(대기 = 배차÷2, 14.4 km/h) · 걷기와 버스 중 빠른 쪽", { x: px(96), y: 7.13, w: 9.5, h: 0.22, fontSize: 8, color: C.accent3, valign: "middle" });
T(s, "링앤스포크 대전 · 8조 팔팔한도시", { x: 10.2, y: 7.13, w: 2.46, h: 0.22, fontSize: 8, color: C.accent3, align: "right", valign: "middle" });

s.addNotes(`트램 2호선이 생기면 대전 노인 대부분은 걷거나 버스를 한 번 타고 15분 안팎이면 1호선이나 트램역에 닿습니다. 평균으로 보면 괜찮습니다. 그런데 버스를 타도 역까지 30분이 넘는 노인이 3만 명 있습니다. 대전 노인 9명에 1명, 대덕구 노인 전체와 맞먹는 규모입니다. 이분들은 82개 동 중 ${FAR["동수"]}개 동에만 있고, 7개 동에 3분의 2가 몰려 있습니다. 대전 평균의 문제가 아니라 특정 동네의 문제입니다. 그렇다면 버스를 더 늘리면 되지 않을까요? 하지만 대전 시내버스는 준공영제로 운영되기 때문에, 버스를 늘리면 차량과 기사, 그리고 운영 적자를 모두 시가 떠안아야 합니다. 그렇다고 지금 노선을 그대로 두기도 어렵습니다. 현재 노선은 트램이 생기기 전에 짜인 것이라, 대전 ${OV["노선수"]}개 노선 중 ${OV["30%이상"]}개는 정류장의 30% 이상이 트램 선로 300미터 안에 있습니다. 그렇다고 겹치는 노선을 한순간에 줄이면, 그 노선을 이용하던 분들의 대기와 혼잡이 늘 수 있어서 함부로 줄이기에도 어려운 실정입니다. 그래서 겹치는 버스를 노인 동네와 트램역을 잇는 데 쓰면 어떨까, 이것이 저희 질문입니다.`);

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

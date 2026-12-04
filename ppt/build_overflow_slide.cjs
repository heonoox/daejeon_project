// 정적 분석 5장 "줄여도 못 타는 사람은 적다" 한 장짜리 pptx (도형으로 그려 미리캔버스에서도 편집 가능)
// 입력: ppt/overflow_plan_result.json   출력: ppt/05_넘침_한장.pptx
// 실행: NODE_PATH=<pptxgenjs 있는 node_modules> node ppt/build_overflow_slide.cjs
const pptxgen = require("pptxgenjs"); const fs = require("fs"); const path = require("path");
const o = JSON.parse(fs.readFileSync(path.join(__dirname, "overflow_plan_result.json"), "utf8"));
const K = ["지금_다음버스만", "감차_다음버스만", "감차_근처노선"];
const v = (no, k) => o[no]["결과"][k]["못탄_횟수"];
const tot = K.map(k => Math.round(Object.keys(o).reduce((s, n) => s + v(n, k), 0)));
const seg = no => K.map(k => Math.round(v(no, k)));
const pas = Math.round(Object.keys(o).reduce((s, n) => s + o[n]["결과"]["감차_근처노선"]["승객"], 0));
if (tot.join() !== "37,638,139") throw new Error("숫자 바뀜: " + tot);
const drop = Math.round(100 * (1 - tot[2] / tot[1]));

const F = "Pretendard", INK = "1D1D1F", MUTED = "6E6E73", BLUE = "2A6BB5", RED = "E5432D";
const pres = new pptxgen(); pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
const s = pres.addSlide(); s.background = { color: "FFFFFF" };
const T = (text, o2) => s.addText(text, Object.assign({ fontFace: F, color: INK, margin: 0 }, o2));

// 머리
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.76, y: 0.5, w: 3.35, h: 0.42, fill: { color: INK }, rectRadius: 0.21, line: { color: INK } });
T("줄인 뒤 못 타는 사람 · 05~12시", { x: 0.76, y: 0.5, w: 3.35, h: 0.42, fontSize: 15, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
T([{ text: "근처 노선을 타면 " }, { text: `${tot[1]}명 → ${tot[2]}명`, options: { color: RED } }], { x: 0.76, y: 1.05, w: 9, h: 0.7, fontSize: 32, bold: true });
T(`네 노선 오전 승객 ${pas.toLocaleString()}명 중 ${(100 * tot[2] / pas).toFixed(1)}% · 트램으로 옮겨 타는 사람 0명으로 계산`, { x: 0.76, y: 1.75, w: 9, h: 0.35, fontSize: 14, color: MUTED });
// 범례
[["605번", "11→13분", BLUE, 9.2], ["706번", "15→17분", RED, 11.0]].forEach(([a, b, c, x]) => {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 0.6, w: 0.17, h: 0.17, fill: { color: c }, line: { color: c }, rectRadius: 0.04 });
  T([{ text: a + " ", options: { bold: true } }, { text: b, options: { color: MUTED, fontSize: 11 } }], { x: x + 0.24, y: 0.5, w: 1.55, h: 0.38, fontSize: 14, valign: "middle" });
});

// 막대 (도형)
const base = 6.2, maxH = 3.2, bw = 1.55, cx = [2.85, 6.67, 10.48];
const k = maxH / Math.max(...tot);
const labs = [["지금", null], ["줄인 뒤", [{ text: "다음 버스만", options: { bold: true } }, { text: " 기다리면" }]],
              ["줄인 뒤", [{ text: "근처 노선까지", options: { bold: true } }, { text: " 타면" }]]];
cx.forEach((c, i) => {
  const x = c - bw / 2; let y = base;
  [["605", BLUE], ["706", RED]].forEach(([no, col]) => {
    const n = seg(no)[i]; const h = Math.max(n * k, 0.02); y -= h;
    s.addShape(pres.shapes.RECTANGLE, { x, y, w: bw, h, fill: { color: col }, line: { color: "FFFFFF", width: 1.5 } });
    if (h > 0.3) T(String(n), { x, y, w: bw, h, fontSize: 17, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
  });
  const hero = i === 2;
  T([{ text: tot[i].toLocaleString() }, { text: "명", options: { fontSize: hero ? 22 : 16 } }],
    { x: c - 1.5, y: y - (hero ? 0.85 : 0.6), w: 3, h: hero ? 0.8 : 0.55, fontSize: hero ? 50 : 32, bold: true, color: hero ? RED : INK, align: "center", valign: "bottom" });
  T(labs[i][0], { x: c - 1.6, y: base + 0.12, w: 3.2, h: 0.32, fontSize: 15, color: "3A3A3C", align: "center", valign: "top" });
  if (labs[i][1]) T(labs[i][1], { x: c - 1.6, y: base + 0.44, w: 3.2, h: 0.32, fontSize: 15, color: "3A3A3C", align: "center", valign: "top" });
});
s.addShape(pres.shapes.LINE, { x: 0.76, y: base, w: 11.8, h: 0, line: { color: "D2D2D7", width: 2 } });
// −78% 화살표
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.95, y: 3.3, w: 1.3, h: 0.5, fill: { color: "FDECEA" }, line: { color: "FDECEA" }, rectRadius: 0.25 });
T(`−${drop}%`, { x: 7.95, y: 3.3, w: 1.3, h: 0.5, fontSize: 22, bold: true, color: "C9301C", align: "center", valign: "middle" });
s.addShape(pres.shapes.LINE, { x: 7.85, y: 4.0, w: 1.5, h: 0, line: { color: RED, width: 3, endArrowType: "triangle" } });
// 아래 설명
T([{ text: "201번(8→9분)·106번(11→13분)은 세 경우 모두 0명", options: { bold: true, color: INK } },
   { text: " · 정원 57명, 노인 0.7 m/s, 근처 200 m 정류장의 비슷한 노선 → 다음 버스 순 · 정원 때문에 남겨진 횟수 누적" }],
  { x: 0.76, y: 6.98, w: 11.8, h: 0.3, fontSize: 11, color: MUTED });
s.addNotes(`버스를 줄이면 정원 57명을 넘는 버스가 생길 수 있습니다. 못 탄 사람은 근처 정류장의 비슷한 노선, 그다음 다음 버스 순으로 탄다고 계산했습니다. 트램으로 옮겨 타는 사람은 0명으로 봤습니다. 201번과 106번은 줄여도 못 타는 사람이 없습니다. 605번과 706번은 다음 버스만 기다리면 ${tot[1]}명이 못 타지만, 근처 노선을 쓰면 ${tot[2]}명, 오전 승객 ${pas.toLocaleString()}명 중 ${(100 * tot[2] / pas).toFixed(1)}%입니다.`);
pres.writeFile({ fileName: path.join(__dirname, "05_넘침_한장.pptx") }).then(f => console.log("wrote", f));

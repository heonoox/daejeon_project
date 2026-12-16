// 미리캔버스 팀 슬라이드 틀(04 정적 분석: 테두리 상자 + 검은 알약 제목 + 빨간 숫자)로 만든 5장 "줄여도 못 타는 사람은 적다"
// 내용: ppt/미리캔버스_5장_넘침.md   입력: ppt/overflow_plan_result.json   출력: ppt/05_넘침_팀틀.pptx
// 실행: NODE_PATH=<pptxgenjs 있는 node_modules> node ppt/build_overflow_team.cjs
const pptxgen = require("pptxgenjs"); const fs = require("fs"); const path = require("path");
const o = JSON.parse(fs.readFileSync(path.join(__dirname, "overflow_plan_result.json"), "utf8"));
const K = ["지금_다음버스만", "감차_다음버스만", "감차_근처노선"];
const v = (no, k) => o[no]["결과"][k]["못탄_횟수"];
const tot = K.map(k => Math.round(Object.keys(o).reduce((s, n) => s + v(n, k), 0)));
const seg = no => K.map(k => Math.round(v(no, k)));
const pas = Math.round(Object.keys(o).reduce((s, n) => s + o[n]["결과"]["감차_근처노선"]["승객"], 0));
if (tot.join() !== "37,638,139") throw new Error("숫자 바뀜: " + tot);
const pct = (100 * tot[2] / pas).toFixed(1);

const F = "Pretendard", INK = "1A1A1A", MUTED = "6E6E73", RED = "E8422E", BLUE = "2A6BB5", LINE = "2B2B2B";
const pres = new pptxgen(); pres.layout = "LAYOUT_WIDE";
const s = pres.addSlide(); s.background = { color: "FFFFFF" };
const T = (t, op) => s.addText(t, Object.assign({ fontFace: F, color: INK, margin: 0 }, op));
const box = (x, y, w, h) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: "FFFFFF" }, line: { color: LINE, width: 2 } });
const pill = (x, y, w, text, fs = 15) => { s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.42, rectRadius: 0.21, fill: { color: LINE }, line: { color: LINE } });
  T(text, { x, y, w, h: 0.42, fontSize: fs, bold: true, color: "FFFFFF", align: "center", valign: "middle" }); };

// 제목·부제 (팀 10장과 같은 자리)
T("04 정적 분석", { x: 0.12, y: 0.1, w: 8, h: 0.8, fontSize: 40, bold: true });
T("버스를 줄여도 못 타는 사람은 적다", { x: 0.2, y: 0.88, w: 8, h: 0.35, fontSize: 15, color: "444444" });

// 왼쪽 큰 상자: 그래프
const L = { x: 0.85, y: 1.45, w: 7.05, h: 4.75 };
box(L.x, L.y, L.w, L.h); pill(L.x + 0.25, L.y + 0.2, L.w - 0.5, "줄인 뒤 못 타는 사람 (05~12시)");
[["605번 (11→13분)", BLUE, L.x + 0.45], ["706번 (15→17분)", RED, L.x + 2.35]].forEach(([t, c, x]) => {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: L.y + 0.83, w: 0.16, h: 0.16, rectRadius: 0.03, fill: { color: c }, line: { color: c } });
  T(t, { x: x + 0.22, y: L.y + 0.74, w: 1.8, h: 0.34, fontSize: 12, valign: "middle" }); });
const base = L.y + 3.95, maxH = 2.3, bw = 1.15, k = maxH / Math.max(...tot);
const cx = [L.x + 1.3, L.x + 3.52, L.x + 5.75];
const lab = [["지금", ""], ["줄인 뒤", "다음 버스만"], ["줄인 뒤", "근처 노선까지"]];
cx.forEach((c, i) => {
  let y = base; const x = c - bw / 2;
  [["605", BLUE], ["706", RED]].forEach(([no, col]) => {
    const n = seg(no)[i], h = Math.max(n * k, 0.02); y -= h;
    s.addShape(pres.shapes.RECTANGLE, { x, y, w: bw, h, fill: { color: col }, line: { color: "FFFFFF", width: 1.5 } });
    if (h > 0.28) T(String(n), { x, y, w: bw, h, fontSize: 14, bold: true, color: "FFFFFF", align: "center", valign: "middle" }); });
  const hero = i === 2;
  T(`${tot[i].toLocaleString()}명`, { x: c - 1.1, y: y - (hero ? 0.6 : 0.45), w: 2.2, h: hero ? 0.55 : 0.4, fontSize: hero ? 30 : 20, bold: true, color: hero ? RED : INK, align: "center", valign: "bottom" });
  T(lab[i][0], { x: c - 1.1, y: base + 0.08, w: 2.2, h: 0.28, fontSize: 12, color: "444444", align: "center" });
  if (lab[i][1]) T(lab[i][1], { x: c - 1.1, y: base + 0.34, w: 2.2, h: 0.28, fontSize: 12, bold: true, align: "center" }); });
s.addShape(pres.shapes.LINE, { x: L.x + 0.3, y: base, w: L.w - 0.6, h: 0, line: { color: "BDBDBD", width: 1.5 } });
s.addShape(pres.shapes.LINE, { x: L.x + 4.25, y: L.y + 2.0, w: 0.75, h: 0, line: { color: RED, width: 2.5, endArrowType: "triangle" } });
T(`−${Math.round(100 * (1 - tot[2] / tot[1]))}%`, { x: L.x + 4.1, y: L.y + 1.55, w: 1.05, h: 0.4, fontSize: 18, bold: true, color: RED, align: "center" });

// 오른쪽 상자 3개
const R = { x: 8.15, w: 4.35 }, half = (R.w - 0.2) / 2;
const card = (x, y, w, h, head, big, desc, red = true) => { box(x, y, w, h); pill(x + 0.18, y + 0.18, w - 0.36, head, 14);
  T(big, { x, y: y + 0.7, w, h: 0.75, fontSize: 36, bold: true, color: red ? RED : INK, align: "center", valign: "middle" });
  T(desc, { x: x + 0.15, y: y + 1.45, w: w - 0.3, h: h - 1.55, fontSize: 11.5, color: "555555", align: "center", valign: "top" }); };
card(R.x, 1.45, half, 2.3, "못 타는 사람", `${tot[2]}명`, `네 노선 줄인 뒤\n(근처 노선까지 쓸 때)\n다음 버스만이면 ${tot[1]}명`);
card(R.x + half + 0.2, 1.45, half, 2.3, "오전 승객 중", `${pct}%`, `네 노선 05~12시\n승객 ${pas.toLocaleString()}명 중`);
card(R.x, 3.95, R.w, 2.25, "201·106번", "0명", "배차를 늘려도 정원 57명 안\n201번 8→9분 · 106번 11→13분", false);

// 아래 띠 (팀 슬라이드와 같은 회색 띠) + 계산 조건
s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 6.55, w: 13.333, h: 0.95, fill: { color: "5A5A5A" }, line: { color: "5A5A5A" } });
T("정원 57명을 넘으면 근처 200 m 정류장의 비슷한 노선 → 다음 버스 순으로 탄다 · 트램으로 옮기는 사람 0명 · 노인 0.7 m/s · 못 탄 횟수는 정원 때문에 남겨진 횟수 누적",
  { x: 0.5, y: 6.55, w: 12.3, h: 0.95, fontSize: 12, color: "FFFFFF", align: "center", valign: "middle" });
s.addNotes(`버스를 줄이면 정원 57명을 넘는 버스가 생길 수 있습니다. 못 탄 사람은 근처 정류장의 비슷한 노선, 그다음 다음 버스 순으로 탄다고 계산했습니다. 트램으로 옮겨 타는 사람은 0명으로 봤습니다. 201번과 106번은 줄여도 못 타는 사람이 없습니다. 605번과 706번은 다음 버스만 기다리면 ${tot[1]}명이 못 탑니다. 근처 노선을 쓰면 네 노선 합쳐 ${tot[2]}명, 오전 승객 ${pas.toLocaleString()}명 중 ${pct}%입니다.`);
pres.writeFile({ fileName: path.join(__dirname, "05_넘침_팀틀.pptx") }).then(f => console.log("wrote", f));

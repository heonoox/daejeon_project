// 팀 슬라이드 틀(04 정적 분석: 테두리 상자 + 검은 알약 제목 + 빨간 강조)로 만든 "정적 분석의 한계" 1장
// 내용 근거: ppt/정적분석_한계.md   출력: ppt/04_정적분석_한계.pptx
// 실행: NODE_PATH=<pptxgenjs 있는 node_modules> node ppt/build_limits.cjs
const pptxgen = require("pptxgenjs"); const path = require("path");
const F = "Pretendard", INK = "1A1A1A", RED = "E8422E", LINE = "2B2B2B";
const pres = new pptxgen(); pres.layout = "LAYOUT_WIDE";
const s = pres.addSlide(); s.background = { color: "FFFFFF" };
const T = (t, op) => s.addText(t, Object.assign({ fontFace: F, color: INK, margin: 0 }, op));
const box = (x, y, w, h) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: "FFFFFF" }, line: { color: LINE, width: 2 } });
const pill = (x, y, w, text) => { s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.42, rectRadius: 0.21, fill: { color: LINE }, line: { color: LINE } });
  T(text, { x, y, w, h: 0.42, fontSize: 15, bold: true, color: "FFFFFF", align: "center", valign: "middle" }); };

T("04 정적 분석", { x: 0.12, y: 0.1, w: 8, h: 0.8, fontSize: 40, bold: true });
T("한계: 버스·트램이 시간표대로 움직인다고 본 계산", { x: 0.2, y: 0.88, w: 8, h: 0.35, fontSize: 15, color: "444444" });

// 2 × 2 상자: [제목, [가정들], 영향(빨강)]
const C = [
  ["버스 감차 14대", ["승객이 버스마다 고르게 나뉜다 → SUMO ①: 102·605번 출근 매번 57명 만차", "못 탄 승객은 뒤 시간으로 밀림 (06~08시 탑승 = 수요의 0.77배)", "못 타는 사람 139명: 근처 노선으로 옮겨 탄다고 봄 (최대 638명)"], "SUMO ②: 감차 노선 출근 만차 · 포기한 사람이 얼마나 느나"],
  ["트램 이용 하루 약 9만 명", ["지하철 1호선 역세권 원단위를 트램에 씀", "현실화 0.58은 우이신설선·신림선 = 경전철 (국내 운영 트램 사례 없음)", "지선 → 트램 환승(보문산공원 +3,172명 등)은 시간표대로 맞는다고 봄"], "공식 예측 15.8만 명과 범위로 · 환승 대기는 SUMO로"],
  ["지선 2개 (석교 · 산성)", ["편도 17~19분 = 도로 길이 4.1~4.6 km ÷ 14.4 km/h (102번 평균) → SUMO ①: 102번 속도 실측의 0.92~1.06배로 맞음", "버스가 시간표대로 온다 → SUMO ①: 3대 중 1대는 10분 넘게 늦음", "기다림 = 배차 ÷ 2 (4분) → SUMO ① 노약자 실제 기다림 중앙값 6.8분"], "SUMO ②: 지선 한 바퀴 · 실제 배차 · 석교 · 산성 노약자 기다림"],
  ["노인 통행 · 데이터", ["노인 통행 실측 없음 → 전 연령 낮 시간 원단위 0.118회/일", "시설은 병원급·복지관·전통시장만 (의원·경로당 빠짐)", "노인은 집계구 중심에서 평지 0.7 m/s로 걷는다 (경사·계단 없음)"], "탑승 예측은 범위로 · 경사는 SUMO로도 못 봐서 현장 확인"],
];
const X = [0.55, 6.85], Y = [1.45, 3.92], W = 5.95, H = 2.32;
C.forEach(([head, items, eff], i) => {
  const x = X[i % 2], y = Y[Math.floor(i / 2)];
  box(x, y, W, H); pill(x + 0.2, y + 0.18, 2.9, head);
  T(items.map(t => ({ text: t, options: { bullet: { indent: 14 }, breakLine: true } })), { x: x + 0.3, y: y + 0.7, w: W - 0.55, h: 1.12, fontSize: 12.5, color: "333333", valign: "top", paraSpaceAfter: 3 });
  T("→ " + eff, { x: x + 0.3, y: y + H - 0.48, w: W - 0.55, h: 0.34, fontSize: 13, bold: true, color: RED, valign: "middle" });
});

s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 6.55, w: 13.333, h: 0.95, fill: { color: "5A5A5A" }, line: { color: "5A5A5A" } });
T("SUMO ① 결과: 버스 속도는 맞지만, 출근 만차 · 지연 · 기다림은 정적보다 크다  →  ②에서 개편안으로 확인", { x: 0.5, y: 6.55, w: 12.3, h: 0.95, fontSize: 16, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
s.addNotes("정적 분석은 버스와 트램이 시간표대로 움직인다고 보고 계산했습니다. 지금 노선으로 돌린 SUMO ① 결과와 비교하면 어디가 맞고 어디가 다른지 보입니다. 버스 감차는 1시간 승객이 버스마다 고르게 나뉜다고 봤는데, SUMO에서는 정적 분석에서 1대에 74명에서 131명이 타던 102번과 605번 출근 시간이 매번 57명 만차가 되고, 못 탄 승객은 뒤 시간으로 밀립니다. 그래서 ②에서는 감차 노선의 출근 만차와 포기한 사람이 얼마나 느는지를 봅니다. 트램 이용 9만 명은 경전철 사례로 보정한 값이라 공식 예측 15.8만 명과 범위로 보고, 지선에서 트램으로 갈아탈 때 실제로 기다리는 시간은 SUMO로 확인합니다. 지선 2개는 실제 도로 길이에 102번 평균 속도 14.4 km/h를 써서 편도 17~19분으로 잡았습니다. SUMO ①에서 102번 속도는 실측과 거의 같아서 이 속도는 맞습니다. 하지만 버스 3대 중 1대는 10분 넘게 늦고, 노약자가 실제로 기다린 시간은 중앙값 6.8분으로 배차의 절반보다 깁니다. 그래서 ②에서 지선 한 바퀴와 실제 배차, 석교·산성 노약자가 기다린 시간을 확인합니다. 노인 통행은 실측이 없어 탑승 예측은 범위로 보고, 경사와 계단은 SUMO로도 볼 수 없어 현장에서 확인해야 합니다.");
pres.writeFile({ fileName: path.join(__dirname, "04_정적분석_한계.pptx") }).then(f => console.log("wrote", f));

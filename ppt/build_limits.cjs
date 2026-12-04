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
T("한계: 시간표대로 오고, 직선으로 잰 계산", { x: 0.2, y: 0.88, w: 8, h: 0.35, fontSize: 15, color: "444444" });

// 2 × 2 상자: [제목, [가정들], 영향(빨강)]
const C = [
  ["버스 감차 14대", ["버스가 시간표대로 온다 (정체·몰림 없음)", "배차가 늘어도 승객이 떠나지 않는다", "트램으로 옮겨 타는 사람 0명"], "몰림이 있으면 정원 초과가 더 생길 수 있음"],
  ["트램 이용 하루 9만 명", ["지하철 1호선 역세권 원단위를 트램에 씀", "현실화 0.58은 우이신설·신림선 = 경전철 (국내 운영 트램 사례 없음)"], "공식 예측 15.8만 명과 범위로 봐야 함"],
  ["지선 3개", ["도로 대신 직선 × 1.3, 14.4 km/h", "효과 있는 정류장만 표시 → 실제는 지나는 길 모든 정류장 정차 (약 510 m 간격: 석교 10·산성 12·진잠 20곳)", "갈아타기 1번까지, 트램 타고 시설 가기는 뺌"], "산길·외곽은 실제 도로가 길어 버스가 더 필요할 수 있음"],
  ["노인 통행 · 데이터", ["노인 통행 실측 없음 → 생활시설 탑승은 전 연령 낮 시간 원단위 0.118회/일", "시설은 병원급·복지관·전통시장만 (의원·경로당 빠짐)", "먼 마을(금동이고개·삼박골·송정1통)은 기존 정류장으로 못 덮음"], "탑승객 예측은 한 숫자가 아니라 범위"],
];
const X = [0.55, 6.85], Y = [1.45, 3.92], W = 5.95, H = 2.32;
C.forEach(([head, items, eff], i) => {
  const x = X[i % 2], y = Y[Math.floor(i / 2)];
  box(x, y, W, H); pill(x + 0.2, y + 0.18, 2.9, head);
  T(items.map(t => ({ text: t, options: { bullet: { indent: 14 }, breakLine: true } })), { x: x + 0.3, y: y + 0.7, w: W - 0.55, h: 1.12, fontSize: 12.5, color: "333333", valign: "top", paraSpaceAfter: 3 });
  T("→ " + eff, { x: x + 0.3, y: y + H - 0.48, w: W - 0.55, h: 0.34, fontSize: 13, bold: true, color: RED, valign: "middle" });
});

s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 6.55, w: 13.333, h: 0.95, fill: { color: "5A5A5A" }, line: { color: "5A5A5A" } });
T("도로 정체 · 버스 몰림 · 실제 도로 길이  →  같은 데이터와 정원(57명)을 SUMO에 넣어 동적 분석으로 확인", { x: 0.5, y: 6.55, w: 12.3, h: 0.95, fontSize: 16, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
s.addNotes("정적 분석은 버스가 시간표대로 온다고 보고 직선 거리로 계산했습니다. 그래서 감차 14대는 버스 몰림이 있으면 정원 초과가 더 생길 수 있고, 트램 이용 9만 명은 경전철 사례로 보정한 값이라 공식 예측 15.8만 명과 범위로 봐야 합니다. 지선은 효과가 있는 정류장만 표시했고 실제로는 지나는 길의 모든 정류장에 섭니다. 노인 통행 실측이 없어 탑승객 예측도 범위입니다. 도로 정체, 버스 몰림, 실제 도로 길이는 SUMO 동적 분석으로 확인합니다.");
pres.writeFile({ fileName: path.join(__dirname, "04_정적분석_한계.pptx") }).then(f => console.log("wrote", f));

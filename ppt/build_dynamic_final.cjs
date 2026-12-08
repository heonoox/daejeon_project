// 동적 분석 결과 · 한계 · 결론. ② 합본 = 00~09시 ②(40번) + 09~18시 ② 수정(43번) + 18시~ ②(40번)
// 합본 숫자: ppt/동적분석_2안_합본.md (ppt/stitch_2an.py)
// 자료: ppt/동적분석_2안_결과.md (40번), sim_reports/SUMO_2_43번_변경과_결과.md (optimistic-euler 브랜치, 43번 09~16시), ppt/동적분석_노약자_시간대.md
// 실행: NODE_PATH=<pptxgenjs> node ppt/build_dynamic_final.cjs
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/e93c29a1-ce0d-4b8c-a47c-a07f8457ffd8_8930bb7a-4f1a-4d3e-9921-e978842a9bf0/pptx/scripts/apply_theme.js");

const OUT = process.argv[2] || "ppt/08_동적분석_결과_결론.pptx";
const THEME = {  // build_plan.cjs와 같은 테마
  name: "RingSpoke Daejeon", headFontFace: "Malgun Gothic", bodyFontFace: "Malgun Gothic",
  colors: { dk1: "1B2430", lt1: "FFFFFF", dk2: "12355B", lt2: "EEF3F7", accent1: "1F6F8B", accent2: "F28C28", accent3: "7A8A99",
            accent4: "C0392B", accent5: "2E8B57", accent6: "9BB7C9", hlink: "1F6F8B", folHlink: "12355B" },
};
const H = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "링앤스포크 대전 - 동적 분석 결과 · 결론";
pres.author = "8조 팔팔한도시";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 11.4, h: 0.7, fontSize: 28, bold: true, color: C.text2, valign: "middle", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.5, y: 1.0, w: 11.4, h: 0.4, fontSize: 15, color: C.accent3, valign: "top", align: "left" }, text: "" } },
    { text: { text: "링앤스포크 대전 · 8조 팔팔한도시 · 동적 분석 결과 · 결론", options: { x: 0.5, y: 7.05, w: 6, h: 0.3, fontSize: 10, color: C.accent3 } } },
  ],
  slideNumber: { x: 12.3, y: 7.05, w: 0.5, h: 0.3, fontSize: 10, color: C.accent3 },
});

const T = (s, text, o) => s.addText(text, Object.assign({ isTextBox: true, margin: 0, fontSize: 14, color: C.text1, valign: "top" }, o));
const card = (s, x, y, w, h, fill) => s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.1, fill: { color: fill || C.background2 }, line: { type: "none" } });
const dot = (s, x, y, n, fill) => {  // 번호 원: 모든 슬라이드에서 같은 모양
  s.addShape(pres.ShapeType.ellipse, { x, y, w: 0.42, h: 0.42, fill: { color: fill || C.accent1 }, line: { type: "none" } });
  T(s, String(n), { x, y, w: 0.42, h: 0.42, fontSize: 14, bold: true, color: C.background1, align: "center", valign: "middle" });
};
const arrow = (s, x, y, w) => s.addShape(pres.ShapeType.rightArrow, { x, y, w: w || 0.4, h: 0.35, fill: { color: C.accent6 }, line: { type: "none" } });
const chartBase = () => ({  // 차트 라벨 모양 통일
  catAxisLabelColor: H.dk1, valAxisLabelColor: H.accent3, catAxisLabelFontSize: 12, valAxisLabelFontSize: 10,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", titleFontFace: "+mn-lt",
  valGridLine: { color: "DDE3E8", size: 0.5 }, catGridLine: { style: "none" },
  showValue: true, dataLabelFontSize: 11, dataLabelColor: H.dk1, titleFontSize: 13, titleColor: H.dk2, showTitle: true,
});
const slide = (title, sub) => {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "동적 분석" });
  s.addText(title, { placeholder: "title" });
  s.addText(sub, { placeholder: "body" });
  return s;
};
pres.addSection({ title: "동적 분석" });
const HRS = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => String(a + i).padStart(2, "0"));
const band = (s, head, text, y) => {
  s.addShape(pres.ShapeType.roundRect, { x: 0.5, y: y || 6.0, w: 12.3, h: 0.8, rectRadius: 0.1, fill: { color: C.text2 }, line: { type: "none" } });
  T(s, [{ text: head + "  ", options: { bold: true, color: C.accent2 } }, { text, options: { color: C.background1 } }], { x: 0.8, y: y || 6.0, w: 11.7, h: 0.8, fontSize: 16, valign: "middle" });
};
const big = (s, x, y, w, num, label, col) => {
  card(s, x, y, w, 1.45);
  T(s, num, { x: x + 0.25, y: y + 0.12, w: w - 0.4, h: 0.7, fontSize: 32, bold: true, color: col || C.accent1, valign: "middle" });
  T(s, label, { x: x + 0.25, y: y + 0.82, w: w - 0.4, h: 0.55, fontSize: 13, color: C.text1 });
};
// 표 공통 모양
const TH = (t) => ({ text: t, options: { bold: true, color: H.lt1, fill: { color: H.dk2 }, align: "center", valign: "middle" } });
const TD = (t, o) => ({ text: t, options: Object.assign({ valign: "middle" }, o || {}) });
const table = (s, rows, o) => s.addTable(rows, Object.assign({ x: 0.5, y: 1.6, w: 12.3, fontSize: 13, fontFace: "Malgun Gothic", color: H.dk1, border: { type: "solid", pt: 0.5, color: "C9D3DC" }, fill: { color: H.lt1 }, rowH: 0.42 }, o));
const GOOD = H.accent5, BAD = H.accent4, MID = H.accent2;

// 1. 대전 전체
{
  const s = slide("① → ② 버스 14대를 빼도 대전 전체는 흔들리지 않았다", "①: 지금 노선  ·  ②: 감차 4개 + 지선 2개 (09~18시는 일반 승객도 지선을 고른 ② 수정)");
  big(s, 0.5, 1.6, 2.95, "−0.04%", "버스 탄 사람\n425,013 → 424,852명", C.accent5);
  big(s, 3.6, 1.6, 2.95, "+28회", "57명 만차 운행\n1,491 → 1,519회", C.accent1);
  big(s, 6.7, 1.6, 2.95, "±2 km/h", "감차 노선 · 지선 도로\n차 속도 (시간마다)", C.accent5);
  big(s, 9.8, 1.6, 3.0, "+0.0분", "같은 사람 걸린 시간\n②−① (모든 시간대 중앙)", C.accent5);
  table(s, [
    [TH("항목"), TH("①"), TH("②"), TH("읽는 법")],
    [TD("하루 버스 운행"), TD("6,528회"), TD("7,025회"), TD("감차 −47회 · 지선 +544회, 새 버스 0대")],
    [TD("트램 · 지하철 탄 사람"), TD("87,320 · 110,168"), TD("88,152 · 110,090"), TD("트램 +1.0%, 지하철 같음")],
    [TD("10분 넘게 늦은 정류장 도착"), TD("08시 30.7% · 17시 29.7%"), TD("27.7% · 32.7%"), TD("시간마다 ±3%p 안")],
    [TD("40분 기다리다 포기"), TD("5,762명"), TD("6,720명 (+958)"), TD("늘어난 몫 대부분(+924)이 감차 4개 노선", { color: BAD, bold: true })],
  ], { y: 3.3, colW: [3.0, 2.6, 2.8, 3.9] });
  band(s, "결과", "지선 버스가 늘어도 도로는 더 막히지 않았고, 대전 전체 승객의 이동 시간은 그대로였다");
  s.addNotes("①과 ②는 같은 하루, 같은 승객 53만 명, 같은 도로입니다. 바뀐 것은 노선뿐입니다. 감차 4개 노선에서 하루 47회를 줄이고 지선 2개로 544회를 늘렸지만 새 버스는 0대입니다. ②는 아침 9시까지와 저녁 6시 이후는 노약자만 새 경로를 고른 판, 낮 9시부터 6시까지는 일반 승객도 지선을 고른 수정판을 이어 붙였습니다. 그 결과 대전 전체 버스 승객은 0.04% 줄어 거의 같고, 트램 승객은 1% 늘었습니다. 만차 운행은 1,491회에서 1,519회로 거의 같습니다. 감차 노선과 지선이 지나는 도로의 차 속도도 시간마다 2 km/h 안에서 움직였습니다. 같은 사람끼리 비교한 이동 시간도 모든 시간대에서 중앙값 차이가 0분입니다. 다만 40분 기다리다 포기한 사람은 958명 늘었고, 그 대부분이 감차 4개 노선에서 나왔습니다. 이건 뒤에서 따로 보겠습니다.");
}

// 2. 대상 노인 → 트램
{
  const s = slide("① → ② 석교 · 산성 노인이 트램에 닿기 시작했다", "트램을 탄 석교동 · 산성동 노약자 (하루, 출발 또는 도착 정류장 기준)");
  s.addChart(pres.ChartType.bar, [
    { name: "① 지금", labels: ["석교동", "산성동"], values: [8, 28] },
    { name: "② 개편안", labels: ["석교동", "산성동"], values: [421, 198] },
  ], Object.assign(chartBase(), { x: 0.5, y: 1.6, w: 7.2, h: 4.2, barDir: "col", chartColors: [H.accent6, H.accent1], title: "트램 탄 노약자 (명/일)", showLegend: true, legendPos: "b", legendFontSize: 12, catAxisLabelFontSize: 14, dataLabelFontSize: 14, valAxisLabelFormatCode: "#,##0" }));
  big(s, 8.0, 1.6, 4.8, "8 → 421명", "석교동 노약자 트램 이용 (그중 추가 노인 이동 392)", C.accent1);
  big(s, 8.0, 3.2, 4.8, "28 → 198명", "산성동 노약자 트램 이용 (그중 추가 노인 이동 171)", C.accent1);
  card(s, 8.0, 4.8, 4.8, 1.0);
  T(s, "추가 노인 이동 = 정적 분석이 \"지선으로 새로 다니게 된다\"고 본 이동을 ②에만 넣은 것 (석교 1,226 · 산성 696회)", { x: 8.2, y: 4.85, w: 4.4, h: 0.9, fontSize: 12, color: C.text1, valign: "middle" });
  band(s, "결과", "트램에 거의 못 닿던 석교동 노인이 지선 → 트램으로 이어졌다  →  정적 분석의 핵심이 SUMO에서도 확인됨");
  s.addNotes("가장 중요한 결과입니다. 지금 노선에서 석교동 노약자는 하루에 트램을 8명밖에 타지 않습니다. 트램역으로 바로 가는 버스가 없기 때문입니다. 개편안에서는 421명이 트램을 탔습니다. 산성동도 28명에서 198명으로 늘었습니다. 여기에는 정적 분석이 지선으로 새로 다니게 된다고 본 노인 이동을 ②에 넣은 몫이 포함돼 있습니다. 석교 392명, 산성 171명입니다. 즉 지선이 생기면 노인이 실제 도로와 신호 속에서도 지선을 타고 트램까지 이어진다는 것을 SUMO가 확인했습니다. 기존 노약자의 이동 시간은 같은 사람끼리 비교해 중앙값 0~1분 차이로 거의 그대로였습니다.");
}

// 3. 지선 운행 (②만)
{
  const s = slide("② 지선은 막히는 도로에서도 8분 간격을 지켰다", "지선은 ①에 없는 노선이라 ② 값만 표시  ·  하루 운행 방향마다 136회 (05:30~23:30)  ·  09~18시는 ② 수정");
  table(s, [
    [TH(""), TH("석교 가는"), TH("석교 오는"), TH("산성 가는"), TH("산성 오는")],
    [TD("편도 걸린 시간 (시간대별 중앙)"), TD("16~19분"), TD("15~21분"), TD("18~31분 (18시 43분)", { color: BAD }), TD("19~34분 (출근 51~68분)", { color: BAD })],
    [TD("정적 분석 편도 (실측 속도)"), TD("11.4분"), TD("11.7분"), TD("12.1분"), TD("10.6분")],
    [TD("정류장 실제 간격 (중앙)", { bold: true }), TD("8분", { bold: true, color: GOOD }), TD("8분", { bold: true, color: GOOD }), TD("8분", { bold: true, color: GOOD }), TD("8분", { bold: true, color: GOOD })],
    [TD("1대 최대 인원 · 만차"), TD("14명 · 0회"), TD("24명 · 0회"), TD("12명 · 0회"), TD("9명 · 0회")],
    [TD("하루 탄 사람"), TD("502명"), TD("647명"), TD("346명"), TD("259명")],
  ], { colW: [3.5, 2.2, 2.2, 2.2, 2.2] });
  card(s, 0.5, 4.5, 6.0, 1.35);
  T(s, [{ text: "왜 정적보다 길까\n", options: { bold: true, color: C.text2 } }, { text: "SUMO는 정류장마다 서서 태우고 신호 · 교차로를 그대로 겪는다. 그래도 한 바퀴가 6 · 7대 × 8분 안이라 간격이 유지됨 → 1안의 여유 대수가 필요했다.", options: {} }], { x: 0.7, y: 4.55, w: 5.6, h: 1.25, fontSize: 13 });
  card(s, 6.8, 4.5, 6.0, 1.35);
  T(s, [{ text: "왜 승객이 적을까\n", options: { bold: true, color: C.text2 } }, { text: "09~18시만 일반 승객도 지선을 고름(② 수정). 그 밖의 시간은 노약자만 → 하루 1,754명은 낮은 쪽 값.", options: {} }], { x: 7.0, y: 4.55, w: 5.6, h: 1.25, fontSize: 13 });
  band(s, "결과", "운영은 된다: 4방향 간격 중앙 8분 · 만차 0  ·  산성 방향 출근 08~09시 · 퇴근 18시 정체는 주의");
  s.addNotes("지선은 지금 노선에 없기 때문에 ② 값만 보여드립니다. 네 방향 모두 정류장 실제 간격이 중앙 8분으로, 계획한 8분 배차를 지켰고 만차는 한 번도 없었습니다. 편도 시간은 정적 분석보다 5분에서 8분 깁니다. SUMO에서는 정류장마다 서서 승객을 태우고 신호와 교차로 대기를 그대로 겪기 때문입니다. 그래도 한 바퀴가 버스 6대, 7대에 8분을 곱한 시간 안에 들어와서 간격이 유지됐습니다. 정적 분석에서 5대면 된다고 봤지만 6대, 7대로 여유를 둔 이유가 여기서 확인됩니다. 산성 오는 방향은 출근 8시, 9시에 유천역 쪽 도심 정체로 51분에서 68분, 산성 가는 방향은 퇴근 6시에 43분이 걸렸습니다. 승객은 하루 석교 1,149명, 산성 605명입니다. 낮 9시부터 6시까지는 일반 승객도 지선을 골랐고, 그 밖의 시간은 노약자만 새 경로를 골라서 가장 낮은 쪽 값입니다. 최대 24명이 타도 만차는 없었습니다.");
}

// 3-2. ② 수정 (43번): 일반 승객도 지선 · 트램을 고름. 깨끗한 비교 09~16시
{
  const s = slide("09~18시 ② 수정: 일반 승객도 지선을 고르면 이용이 2배", "지선 정류장 500 m 안 일반 승객 42,441명 경로 재계산 → 1,651명이 지선 · 트램 길로  ·  09~16시");
  s.addChart(pres.ChartType.bar, [
    { name: "② (노약자만 다시 고름)", labels: ["석교 지선", "산성 지선"], values: [490, 175] },
    { name: "② 수정 (일반 승객도)", labels: ["석교 지선", "산성 지선"], values: [877, 467] },
  ], Object.assign(chartBase(), { x: 0.5, y: 1.6, w: 6.6, h: 4.2, barDir: "col", chartColors: [H.accent6, H.accent2], title: "지선 탄 사람 (09~16시, 가는+오는)", showLegend: true, legendPos: "b", legendFontSize: 12, catAxisLabelFontSize: 14, dataLabelFontSize: 14, valAxisLabelFormatCode: "#,##0" }));
  big(s, 7.4, 1.6, 2.6, "2.0배", "지선 합 665 → 1,344명", C.accent2);
  big(s, 10.2, 1.6, 2.6, "+20%", "보문산공원역 탄 사람\n① 1,088 → 1,305명", C.accent1);
  table(s, [
    [TH("09~16시"), TH("①"), TH("②"), TH("② 수정")],
    [TD("버드내네거리역 탐"), TD("783"), TD("802"), TD("869 (+11%)", { bold: true, color: GOOD })],
    [TD("유천역 탐"), TD("601"), TD("607"), TD("622 (+3%)")],
    [TD("버스 탄 사람 (전체)"), TD("220,255"), TD("220,814"), TD("221,254")],
    [TD("트램 탄 사람 (전체)"), TD("35,637"), TD("36,102"), TD("36,432")],
  ], { x: 7.4, y: 3.2, w: 5.4, colW: [2.0, 1.05, 1.05, 1.3], fontSize: 12, rowH: 0.5 });
  band(s, "결과", "지선 이용 낮 2배 · 출근 08시 8배(28 → 220회)  ·  한 대 최대 28명, 만차 0  ·  대전 전체 ±1%");
  s.addNotes("앞 장에서 지선 승객이 적었던 이유는 일반 승객이 지선을 고를 수 없었기 때문입니다. 그래서 수정판에서는 지선 정류장 500 m 안에서 출발하거나 도착하는 일반 승객 4만 2천여 명의 경로를 다시 계산했고, 그중 1,651명이 지선이나 지선과 트램을 잇는 길로 바꿨습니다. 수정판은 중간에 이어 돌린 영향이 없는 오전 9시부터 오후 4시까지로 비교했습니다. 지선 탄 사람은 석교 490명에서 877명, 산성 175명에서 467명으로 합계 2배가 됐습니다. 출근 8시에는 28회에서 220회로 8배가 됐는데도 한 대 최대 28명으로 만차는 없었습니다. 지선에서 트램으로 갈아타는 사람이 생겨 보문산공원역 탄 사람이 지금보다 20%, 버드내네거리역은 11% 늘었습니다. 대전 전체 버스 승객은 거의 그대로입니다.");
}

// 4. 감차 노선
{
  const s = slide("① → ② 감차 4개 노선은 퇴근 시간에 기다림이 늘었다", "버스를 기다리다 다른 길을 다시 찾은 사람 (하루)  ·  배차 201 8→9 · 106 11→13 · 605 11→13 · 706 15→17분");
  s.addChart(pres.ChartType.bar, [
    { name: "① 지금", labels: ["201번", "106번", "605번", "706번"], values: [241, 378, 110, 133] },
    { name: "② 개편안", labels: ["201번", "106번", "605번", "706번"], values: [313, 621, 229, 117] },
  ], Object.assign(chartBase(), { x: 0.5, y: 1.6, w: 7.2, h: 4.2, barDir: "col", chartColors: [H.accent6, H.accent4], title: "기다리다 다른 길 찾음 (명/일)", showLegend: true, legendPos: "b", legendFontSize: 12, dataLabelFontSize: 12, valAxisLabelFormatCode: "#,##0" }));
  big(s, 8.0, 1.6, 4.8, "+48%", "감차 노선 기다린 사람 862 → 1,280명 (+418)", C.accent4);
  big(s, 8.0, 3.2, 4.8, "−6.8%", "감차 노선 탄 사람 41,058 → 38,249명", C.accent2);
  card(s, 8.0, 4.8, 4.8, 1.0);
  T(s, "가장 큰 곳: 106번 퇴근 16~20시 280 → 400명, 18시 기다린 시간(중앙) 8.1 → 10.4분", { x: 8.2, y: 4.85, w: 4.4, h: 0.9, fontSize: 13, color: C.text1, valign: "middle" });
  band(s, "정적이 못 본 것", "정적 분석은 오전 05~12시만 봐서 0.8%  →  하루 전체를 돌린 SUMO가 퇴근 시간 문제를 찾았다");
  s.addNotes("개편안의 비용은 여기 있습니다. 감차 4개 노선에서 운행이 줄어, 이 노선 정류장에서 버스를 기다리다 너무 오래 걸려 다른 길을 다시 찾은 사람이 하루 862명에서 1,280명으로 48% 늘었습니다. 106번이 378명에서 621명으로 가장 많이 늘었고, 706번은 133명에서 117명으로 오히려 줄었습니다. 가장 큰 곳은 106번 퇴근 시간입니다. 16시부터 20시에 280명에서 400명이 됐고, 18시 기다린 시간 중앙값이 8.1분에서 10.4분으로 늘었습니다. 정적 분석은 오전 5시부터 12시까지만 봐서 못 타는 사람을 0.8%로 계산했습니다. 하루 전체를 돌린 SUMO가 정적 분석이 보지 못한 퇴근 시간 문제를 찾아낸 것입니다. 이 숫자는 감차 노선 승객이 트램으로 옮겨 타는 것을 0명으로 둔, 가장 나쁜 경우입니다. 낮 시간에 일반 승객도 지선과 트램을 고르게 했지만 감차 노선의 기다림은 줄지 않았습니다. 감차의 대가는 이 정도로 보는 것이 맞습니다.");
}

// 4-2. 노약자 시간대 (40번 승객별 기록, ppt/동적분석_노약자_시간대.md)
const HR = HRS(8, 22).map((h) => h + "시");
const TRIPS = [6260, 7924, 8208, 9286, 8863, 8921, 8926, 10260, 8012, 6037, 3614, 2333, 1752, 1148, 523];
const SHARE = [12.0, 22.0, 29.1, 32.1, 28.4, 28.8, 28.7, 29.1, 20.5, 14.6, 8.8, 8.6, 8.7, 6.5, 4.4];
const WAIT20 = [10, 10, 9, 7, 10, 11, 10, 11, 14, 16, 16, 12, 8, 6, 6];
{
  const s = slide("② 노약자는 낮 09~16시에 다닌다", "SUMO ② 하루, 노약자(교통카드 노약자 + 석교 · 산성 추가 노인) 집에서 출발한 시각별 통행");
  s.addChart(pres.ChartType.bar, [{ name: "노약자 통행", labels: HR, values: TRIPS }],
    Object.assign(chartBase(), { x: 0.5, y: 1.55, w: 7.6, h: 4.3, barDir: "col", chartColors: [H.accent1], title: "노약자 통행 (시간당)", showLegend: false, catAxisLabelFontSize: 11, dataLabelFontSize: 9, valAxisLabelFormatCode: "#,##0", dataLabelFormatCode: "#,##0" }));
  big(s, 8.4, 1.55, 4.4, "약 70%", "하루 노약자 통행 중 09~16시 몫\n(70,400 / 99,528)", C.accent1);
  big(s, 8.4, 3.1, 4.4, "28~32%", "10~15시 승객 중 노약자 비중\n(출근 08시 12% · 퇴근 18시 9%)", C.accent1);
  card(s, 8.4, 4.65, 4.4, 1.2);
  T(s, [{ text: "지선 노약자 승차도 낮에 최대\n", options: { bold: true, color: C.text2 } }, { text: "15시 102회/시간 · 출근 08시 24회", options: {} }], { x: 8.6, y: 4.7, w: 4.0, h: 1.1, fontSize: 13, valign: "middle" });
  band(s, "결과", "노약자는 출퇴근이 아니라 낮에 움직인다  →  지선은 노약자 시간에 맞다");
  s.addNotes("②에서 노약자만 뽑아 집에서 출발한 시각별로 셌습니다. 노약자 이동은 아침 9시부터 오후 4시까지 낮에 몰립니다. 하루 노약자 통행 10만 회 중 약 70%가 이 8시간에 있고, 가장 많은 시간은 오후 3시 1만 260회입니다. 낮 10시부터 3시까지는 대중교통 승객 3명 중 1명이 노약자이고, 출근 8시는 12%, 퇴근 6시는 9%입니다. 지선에 탄 노약자도 오후 3시에 시간당 102회로 가장 많습니다. 노약자 이동의 중심은 낮이고, 지선은 그 시간에 쓰입니다. 05~07시는 기록 파일 일부가 빠져서 그래프에서 뺐습니다.");
}
{
  const s = slide("② 감차의 부담은 퇴근 16~18시에 노약자에게도 온다", "20분 넘게 기다린 노약자 비율 (출발 시각별)");
  s.addChart(pres.ChartType.bar, [{ name: "20분+ 기다림", labels: HR, values: WAIT20 }],
    Object.assign(chartBase(), { x: 0.5, y: 1.55, w: 7.6, h: 4.3, barDir: "col", chartColors: [H.accent4], title: "20분 넘게 기다린 노약자 (%)", showLegend: false, catAxisLabelFontSize: 11, dataLabelFontSize: 10, dataLabelFormatCode: "0" }));
  big(s, 8.4, 1.55, 4.4, "14~16%", "16~18시 20분+ 기다린 노약자\n(낮 09~15시 7~11%)", C.accent4);
  card(s, 8.4, 3.1, 4.4, 2.75);
  T(s, [{ text: "같은 시간, 같은 곳\n", options: { bold: true, color: C.text2 } }, { text: "106번 정류장 포기 16~20시 464 → 617명, 18시 실제 간격 14.6분\n\n", options: {} }, { text: "보완안\n", options: { bold: true, color: C.text2 } }, { text: "퇴근 16~19시만 106번 배차를 11분으로 유지 (감차 4대 중 1~2대)", options: {} }], { x: 8.6, y: 3.2, w: 4.0, h: 2.55, fontSize: 13 });
  band(s, "결과", "노약자가 오래 기다리는 시간 = 감차 노선 포기가 몰린 시간  →  퇴근 시간 106번 보완이 필요하다");
  s.addNotes("20분 넘게 기다린 노약자 비율입니다. 낮에는 7에서 11%인데, 퇴근 4시부터 6시에 14에서 16%로 가장 높습니다. 앞에서 본 감차 노선 포기, 특히 106번 퇴근 시간과 같은 시간입니다. 감차의 부담이 퇴근 시간에는 노약자에게도 온다는 뜻입니다. 그래서 퇴근 4시부터 7시까지만 106번 배차를 원래 11분으로 두는 보완안을 제안합니다. 감차 4대 중 1대나 2대를 그 시간에만 되돌리는 것입니다.");
}

// 5. 정적 vs ②
{
  const s = slide("정적 분석과 SUMO ②는 같은 답을 냈나", "같은 데이터 · 같은 정원 · 같은 노선으로 두 분석을 맞춰 봄");
  table(s, [
    [TH("정적 분석이 말한 것"), TH("SUMO ②"), TH("판단")],
    [TD("지선 8분 배차 운영 가능 (석교 6 · 산성 7대)"), TD("4방향 간격 중앙 8분, 만차 0"), TD("같음", { bold: true, color: GOOD, align: "center" })],
    [TD("석교 · 산성 노인이 트램에 닿는다"), TD("트램 탄 노약자 석교 8→421 · 산성 28→198명"), TD("같은 방향", { bold: true, color: GOOD, align: "center" })],
    [TD("대전 전체에 영향 거의 없음"), TD("버스 탄 사람 −0.04%, 도로 ±2 km/h"), TD("같음", { bold: true, color: GOOD, align: "center" })],
    [TD("지선 편도 11~12분"), TD("16~31분 (정차 · 신호 · 정체)"), TD("SUMO가 더 김", { bold: true, color: MID, align: "center" })],
    [TD("감차해도 못 타는 사람 0.8% (오전)"), TD("감차 노선 포기 +31%, 퇴근에 몰림"), TD("SUMO가 더 크게 봄", { bold: true, color: BAD, align: "center" })],
    [TD("트램역 승차 +3,379 · +1,689 · +1,689 (하루)"), TD("하루 +280 · +76 · +18 (+10% · +4% · +1%)"), TD("같은 방향, 크기는 작음", { bold: true, color: MID, align: "center" })],
    [TD("지선 하루 석교 3,626 · 산성 2,650회"), TD("하루 1,754명 (석교 1,149 · 산성 605)"), TD("같은 방향, 크기는 작음", { bold: true, color: MID, align: "center" })],
  ], { colW: [4.6, 4.9, 2.8], rowH: 0.5 });
  band(s, "교차 검증", "핵심 3가지(운영 · 트램 연계 · 전체 영향)는 같은 답  ·  다른 답(퇴근 감차 · 지선 시간)은 보완할 곳");
  s.addNotes("처음에 두 분석으로 교차 검증하겠다고 말씀드렸습니다. 그 결과입니다. 지선을 8분 배차로 운영할 수 있는지, 석교와 산성 노인이 트램에 닿는지, 대전 전체에 영향이 없는지, 이 세 가지 핵심은 두 분석이 같은 답을 냈습니다. 다른 답이 나온 곳도 있습니다. 지선 편도 시간은 SUMO가 정차와 신호를 겪어 더 길었고, 감차 노선은 정적 분석이 오전만 봐서 퇴근 시간의 기다림을 작게 봤습니다. 트램역 승차와 지선 승객은 일반 승객도 고르게 한 수정판에서 같은 방향으로 늘었지만, 크기는 정적 분석보다 작습니다. 같은 답은 개편안의 근거가 되고, 다른 답은 보완할 곳을 알려 줍니다.");
}

// 6. 한계
{
  const s = slide("한계와 다음 단계", "결과를 읽을 때 감안할 점");
  const cols = [
    ["② 이어 붙이기", ["09~18시 ② 수정 · 나머지 ② (수정판이 18시까지만 완료)", "→ 18시 이후는 일반 승객 지선 이용이 빠져 낮은 쪽 값", "17시 차량 합계 · 만차, 노약자 트램 · 같은 사람 비교는 ② 값"]],
    ["최악 가정", ["감차 노선 승객의 트램 이동 0명", "→ 감차 노선 포기 +924는 실제보다 큼", "추가 노인 이동은 06~16시에만 넣음"]],
    ["시뮬레이션", ["화물차 · 택시 없이 승용차만 → 출퇴근이 실측보다 약간 덜 막힘", "08시에 한 번 멈춰 이어 돌림 (① · ② 같은 방식)", "05~07시 승객 기록 일부 누락 → 노약자 시간대는 08시부터"]],
    ["정적 분석", ["노인 통행은 전 연령 원단위 (0.118회/일)", "경사 · 계단 미반영", "보완안(퇴근 106번)은 아직 SUMO 미검증"]],
  ];
  cols.forEach(([h, items], i) => {
    const x = 0.5 + i * 3.1;
    card(s, x, 1.6, 2.95, 4.2);
    dot(s, x + 0.25, 1.8, i + 1);
    T(s, h, { x: x + 0.8, y: 1.78, w: 2.0, h: 0.46, fontSize: 17, bold: true, color: C.text2, valign: "middle" });
    T(s, items.map((t) => ({ text: t, options: { bullet: true, breakLine: true } })), { x: x + 0.25, y: 2.5, w: 2.55, h: 3.2, fontSize: 13, paraSpaceAfter: 8 });
  });
  band(s, "다음 단계", "수정판 하루 전체 완료 → 퇴근 106번 보완안 SUMO 확인 → 노인 실제 통행 조사");
  s.addNotes("한계입니다. 첫째, ②는 두 판을 시간대로 이어 붙였습니다. 일반 승객도 지선을 고르게 한 수정판이 PC 재부팅과 클라우드 메모리 부족으로 18시까지만 끝나서, 낮 9시부터 6시까지만 수정판을 쓰고 나머지는 노약자만 새 경로를 고른 판을 썼습니다. 그래서 퇴근 6시 이후 지선 승객은 낮은 쪽 값입니다. 수정판 기록이 덜 끝난 17시 차량 합계와 만차, 그리고 승객별로 따로 세야 하는 노약자 트램 이용과 같은 사람 비교는 ② 값을 썼습니다. 둘째, 감차 노선 승객이 트램으로 옮겨 타는 것을 0명으로 둬서 감차 노선의 포기 증가는 실제보다 크게 나왔습니다. 셋째, SUMO에는 화물차와 택시가 없어 출퇴근이 실측보다 약간 덜 막히고, 하루를 돌리다 08시에 한 번 이어 돌렸고, 05~07시 승객 기록은 일부가 빠졌습니다. ①과 ② 모두 같은 방식이라 비교에는 영향이 비슷합니다. 넷째, 정적 분석의 노인 통행은 전 연령 원단위를 썼고 경사와 계단은 반영하지 못했습니다. 퇴근 시간 106번 보완안도 아직 SUMO로 확인하지 않았습니다. 다음 단계는 수정판 하루 전체 완료, 보완안 확인, 노인 실제 통행 조사입니다.");
}

// 7. 결론
{
  const s = slide("결론", "트램과 겹치는 버스를 줄이고, 그 버스로 노인 동네와 트램역을 이으면 — 새 버스 없이 노인의 이동이 나아지는가");
  const items = [
    [GOOD, "새 버스 0대", "감차 14대로 지선 2개 운영  ·  버스 승객 −0.04% · 트램 +1% · 도로 ±2 km/h"],
    [GOOD, "트램 바깥 노인을 트램에", "트램 탄 석교 노약자 8 → 421명  ·  보문산공원역 탄 사람 하루 +10% (낮 +20%)"],
    [GOOD, "운영 가능", "지선 4방향 간격 중앙 8분, 하루 1,754명이 타도 한 대 최대 24명 · 만차 0회"],
    [GOOD, "노약자 시간에 맞음", "노약자 이동 70%가 낮 09~16시, 지선 노약자 승차도 낮에 최대"],
    [BAD, "보완: 감차 노선 퇴근 시간", "포기 +31%, 106번 16~20시에 집중 → 퇴근 시간만 106번 배차를 원래대로 두는 안 제안"],
  ];
  items.forEach(([col, h, t], i) => {
    const y = 1.6 + i * 0.86;
    card(s, 0.5, y, 12.3, 0.76);
    s.addShape(pres.ShapeType.rect, { x: 0.5, y, w: 0.14, h: 0.76, fill: { color: col }, line: { type: "none" } });
    T(s, h, { x: 0.85, y, w: 3.4, h: 0.76, fontSize: 17, bold: true, color: C.text2, valign: "middle" });
    T(s, t, { x: 4.3, y, w: 8.3, h: 0.76, fontSize: 14, valign: "middle" });
  });
  band(s, "답", "새 버스 없이 가능하다 — 단, 퇴근 시간 106번 보완과 함께. 비용은 한곳에 작게, 효과는 트램 바깥 노인에게", 6.0);
  s.addNotes("결론입니다. 저희 질문은 트램과 겹치는 버스를 줄이고 그 버스로 노인 동네와 트램역을 이으면 새 버스 없이 노인의 이동이 나아지는가였습니다. 답은 퇴근 시간 보완을 붙이면 가능하다입니다. 감차 4개 노선에서 확보한 14대로 지선 2개를 운영하고, 대전 전체 버스 승객과 도로는 거의 그대로였습니다. 정적 분석에서 트램까지 빨라지는 노인은 8,418명, 새로 닿는 노인은 878명이었고, SUMO에서도 석교동 노약자의 트램 이용이 8명에서 421명이 됐습니다. 지선은 막히는 도로에서도 8분 간격을 지켰고, 일반 승객까지 두 배로 타도 만차는 없었습니다. 노약자 이동의 70%가 낮 시간이라 지선은 노약자가 실제로 움직이는 시간에 쓰입니다. 비용은 감차 노선의 퇴근 시간 기다림에 모였고, 특히 106번입니다. 그래서 퇴근 시간에만 106번 배차를 원래대로 두는 보완안을 제안합니다. 정리하면 비용은 작고 한곳에 모이며, 효과는 트램 바깥 노인에게 크게 갑니다.");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

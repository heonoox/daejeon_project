// 동적 분석 ② 노약자 시간대별 이용. 자료: ppt/동적분석_노약자_시간대.md (ppt/eld_hour.py, PC 40번 s2day 승객별 기록)
// 실행: NODE_PATH=<pptxgenjs> node ppt/build_elderly_time.cjs
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/e93c29a1-ce0d-4b8c-a47c-a07f8457ffd8_8930bb7a-4f1a-4d3e-9921-e978842a9bf0/pptx/scripts/apply_theme.js");

const OUT = process.argv[2] || "ppt/07_노약자_시간대.pptx";
const THEME = {  // build_plan.cjs와 같은 테마
  name: "RingSpoke Daejeon", headFontFace: "Malgun Gothic", bodyFontFace: "Malgun Gothic",
  colors: { dk1: "1B2430", lt1: "FFFFFF", dk2: "12355B", lt2: "EEF3F7", accent1: "1F6F8B", accent2: "F28C28", accent3: "7A8A99",
            accent4: "C0392B", accent5: "2E8B57", accent6: "9BB7C9", hlink: "1F6F8B", folHlink: "12355B" },
};
const H = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "링앤스포크 대전 - 노약자 시간대";
pres.author = "8조 팔팔한도시";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 11.4, h: 0.7, fontSize: 28, bold: true, color: C.text2, valign: "middle", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.5, y: 1.0, w: 11.4, h: 0.4, fontSize: 15, color: C.accent3, valign: "top", align: "left" }, text: "" } },
    { text: { text: "링앤스포크 대전 · 8조 팔팔한도시 · 노약자 시간대", options: { x: 0.5, y: 7.05, w: 6, h: 0.3, fontSize: 10, color: C.accent3 } } },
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

// 40번 시간대별 (08~22시, ppt/동적분석_노약자_시간대.md 2장)
const HR = HRS(8, 22).map((h) => h + "시");
const TRIPS = [6260, 8011, 8270, 9316, 8917, 8994, 8992, 10366, 8012, 6037, 3614, 2333, 1752, 1148, 523];
const SHARE = [12.0, 22.0, 29.3, 32.1, 28.4, 28.6, 28.2, 27.4, 20.5, 14.6, 8.8, 8.6, 8.7, 6.5, 4.4];
const WAIT20 = [10, 12, 9, 8, 9, 9, 10, 11, 14, 16, 16, 12, 8, 6, 6];
const FEED = [24, 51, 64, 83, 83, 85, 92, 103, 98, 46, 42, 30, 23, 6, 1];

// 1. 언제 다니나
{
  const s = slide("노약자는 낮 09~16시에 다닌다", "SUMO ② 하루, 노약자(교통카드 노약자 + 석교 · 산성 추가 노인) 집에서 출발한 시각별 통행");
  s.addChart(pres.ChartType.bar, [{ name: "노약자 통행", labels: HR, values: TRIPS }],
    Object.assign(chartBase(), { x: 0.5, y: 1.55, w: 7.6, h: 4.3, barDir: "col", chartColors: [H.accent1], title: "노약자 통행 (시간당)", showLegend: false, catAxisLabelFontSize: 11, dataLabelFontSize: 9, valAxisLabelFormatCode: "#,##0", dataLabelFormatCode: "#,##0" }));
  big(s, 8.4, 1.55, 4.4, "약 70%", "하루 노약자 통행 중 09~16시 몫\n(70,878 / 100,007)", C.accent1);
  big(s, 8.4, 3.1, 4.4, "15시 · 11시", "가장 많은 시간: 10,366 · 9,316통행", C.accent1);
  card(s, 8.4, 4.65, 4.4, 1.2);
  T(s, [{ text: "출근 08시는 6,260통행\n", options: { bold: true, color: C.text2 } }, { text: "노약자 이동의 중심은 출퇴근이 아니라 낮 시간", options: {} }], { x: 8.6, y: 4.7, w: 4.0, h: 1.1, fontSize: 13, valign: "middle" });
  band(s, "결과", "노약자는 출퇴근이 아니라 낮에 움직인다  →  하루 이동의 70%가 09~16시");
  s.addNotes("SUMO ② 하루에서 노약자만 뽑아, 집에서 출발한 시각별로 셌습니다. 노약자는 교통카드에서 노약자로 찍힌 승객과 석교, 산성에 추가한 노인 이동입니다. 노약자 이동은 아침 9시부터 오후 4시까지 낮 시간에 몰립니다. 하루 노약자 통행 10만 회 중 약 70%가 이 8시간에 있고, 가장 많은 시간은 오후 3시 1만 366회, 오전 11시 9,316회입니다. 출근 8시는 6,260회로 낮보다 적습니다. 노약자 이동의 중심은 출퇴근이 아니라 낮이라는 뜻입니다. 05~07시는 SUMO 기록 파일 일부가 빠져서 그래프에서 뺐습니다.");
}

// 2. 버스 안 비중 + 기다림
{
  const s = slide("낮엔 승객 3명 중 1명이 노약자, 퇴근엔 가장 오래 기다린다", "버스 · 지선 · 트램 · 지하철에 탄 횟수 중 노약자 비중  ·  20분 넘게 기다린 노약자 비율 (출발 시각별)");
  s.addChart(pres.ChartType.bar, [{ name: "노약자 비중", labels: HR, values: SHARE }],
    Object.assign(chartBase(), { x: 0.5, y: 1.55, w: 6.1, h: 4.3, barDir: "col", chartColors: [H.accent6], title: "승객 중 노약자 비중 (%)", showLegend: false, catAxisLabelFontSize: 10, dataLabelFontSize: 9, dataLabelFormatCode: "0" }));
  s.addChart(pres.ChartType.bar, [{ name: "20분+ 기다림", labels: HR, values: WAIT20 }],
    Object.assign(chartBase(), { x: 6.75, y: 1.55, w: 6.1, h: 4.3, barDir: "col", chartColors: [H.accent4], title: "20분 넘게 기다린 노약자 (%)", showLegend: false, catAxisLabelFontSize: 10, dataLabelFontSize: 9, dataLabelFormatCode: "0" }));
  band(s, "결과", "노약자 비중 10~15시 28~32% (출근 12%)  ·  20분+ 기다림 16~18시 14~16%로 최대");
  s.addNotes("왼쪽은 대중교통에 탄 횟수 중 노약자가 차지하는 비중입니다. 오전 10시부터 오후 3시까지 28에서 32%로, 낮에는 승객 3명 중 1명이 노약자입니다. 출근 8시는 12%, 퇴근 6시는 9%로 낮습니다. 출퇴근 혼잡은 주로 일반 승객의 시간입니다. 오른쪽은 20분 넘게 기다린 노약자 비율입니다. 낮에는 9에서 11%인데, 퇴근 4시부터 6시에 14에서 16%로 가장 높습니다. 앞에서 본 감차 노선 포기가 몰린 시간, 특히 106번 퇴근 시간과 같습니다. 노약자 기다린 시간 중앙값은 하루 내내 6에서 7분으로 큰 차이는 없고, 오래 기다리는 사람이 퇴근에 늘어나는 것입니다.");
}

// 3. 지선 + 뜻
{
  const s = slide("지선은 노약자 시간에 맞고, 보완은 퇴근 시간에 필요하다", "지선(석교 · 산성)에 탄 노약자 (시간당)  ·  개편안에 주는 뜻");
  s.addChart(pres.ChartType.bar, [{ name: "지선 노약자 승차", labels: HR, values: FEED }],
    Object.assign(chartBase(), { x: 0.5, y: 1.55, w: 6.1, h: 4.3, barDir: "col", chartColors: [H.accent2], title: "지선 탄 노약자 (회/시간)", showLegend: false, catAxisLabelFontSize: 10, dataLabelFontSize: 9 }));
  const items = [
    [GOOD, "지선 = 낮 노약자 이동", "지선 노약자 승차 09~16시 51~103회/시간, 15시 최대. 출근 08시 24회"],
    [GOOD, "출근 혼잡과 겹치지 않음", "08시 승객 중 노약자 12%. 출근 대책은 일반 승객 문제, 개편안 대상과 시간이 다름"],
    [BAD, "퇴근 시간 보완", "16~18시 20분+ 기다림 14~16% = 106번 포기가 몰린 시간 → 106번 퇴근 배차 유지(1~2대)"],
  ];
  items.forEach(([col, h, t], i) => {
    const y = 1.55 + i * 1.47;
    card(s, 6.8, y, 6.0, 1.32);
    s.addShape(pres.ShapeType.rect, { x: 6.8, y, w: 0.12, h: 1.32, fill: { color: col }, line: { type: "none" } });
    T(s, h, { x: 7.1, y: y + 0.1, w: 5.6, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
    T(s, t, { x: 7.1, y: y + 0.52, w: 5.6, h: 0.75, fontSize: 13 });
  });
  band(s, "정리", "지선은 낮 노약자 이동에 맞다  ·  퇴근 16~18시만 106번 배차를 지키면 된다");
  s.addNotes("지선에 탄 노약자도 낮에 많습니다. 오전 9시부터 오후 4시까지 시간당 51회에서 103회, 오후 3시가 가장 많고, 출근 8시는 24회뿐입니다. 정리하면 세 가지입니다. 첫째, 지선은 노약자가 실제로 움직이는 낮 시간에 쓰입니다. 둘째, 출근 시간 혼잡은 노약자 비중이 12%로 낮아, 이 개편안의 대상과 시간이 겹치지 않습니다. 셋째, 감차의 부담은 퇴근 4시부터 6시에 노약자에게도 옵니다. 20분 넘게 기다리는 노약자가 가장 많은 시간이고 106번 포기가 몰린 시간입니다. 그래서 퇴근 시간에만 106번 배차를 원래대로 두는 보완안을 제안합니다. 참고로 일반 승객도 지선을 고르게 한 다른 실행에서도 노약자 숫자는 낮 시간 모두 3% 안으로 같았습니다.");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

// 정적 분석 흐름 8장 (ppt/정적분석_흐름.md).  실행: NODE_PATH=<pptxgenjs> node ppt/build_static.cjs
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/e93c29a1-ce0d-4b8c-a47c-a07f8457ffd8_8930bb7a-4f1a-4d3e-9921-e978842a9bf0/pptx/scripts/apply_theme.js");

const OUT = process.argv[2] || "ppt/04_정적분석.pptx";
const THEME = {  // build_plan.cjs와 같은 테마
  name: "RingSpoke Daejeon", headFontFace: "Malgun Gothic", bodyFontFace: "Malgun Gothic",
  colors: { dk1: "1B2430", lt1: "FFFFFF", dk2: "12355B", lt2: "EEF3F7", accent1: "1F6F8B", accent2: "F28C28", accent3: "7A8A99",
            accent4: "C0392B", accent5: "2E8B57", accent6: "9BB7C9", hlink: "1F6F8B", folHlink: "12355B" },
};
const H = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "링앤스포크 대전 - 정적 분석";
pres.author = "8조 팔팔한도시";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 11.4, h: 0.7, fontSize: 28, bold: true, color: C.text2, valign: "middle", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.5, y: 1.0, w: 11.4, h: 0.4, fontSize: 15, color: C.accent3, valign: "top", align: "left" }, text: "" } },
    { text: { text: "링앤스포크 대전 · 8조 팔팔한도시 · 정적 분석", options: { x: 0.5, y: 7.05, w: 6, h: 0.3, fontSize: 10, color: C.accent3 } } },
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
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "정적 분석" });
  s.addText(title, { placeholder: "title" });
  s.addText(sub, { placeholder: "body" });
  return s;
};
const HRS = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => String(a + i).padStart(2, "0"));
const big = (s, x, y, w, num, label, col) => {
  card(s, x, y, w, 1.45);
  T(s, num, { x: x + 0.25, y: y + 0.12, w: w - 0.4, h: 0.7, fontSize: 32, bold: true, color: col || C.accent1, valign: "middle" });
  T(s, label, { x: x + 0.25, y: y + 0.85, w: w - 0.4, h: 0.5, fontSize: 13, color: C.text1 });
};
const band = (s, head, text) => {
  s.addShape(pres.ShapeType.roundRect, { x: 0.5, y: 6.0, w: 12.3, h: 0.8, rectRadius: 0.1, fill: { color: C.text2 }, line: { type: "none" } });
  T(s, [{ text: head + "  ", options: { bold: true, color: C.accent2 } }, { text, options: { color: C.background1 } }], { x: 0.8, y: 6.0, w: 11.7, h: 0.8, fontSize: 16, valign: "middle" });
};
pres.addSection({ title: "정적 분석" });

// 1. 문제
{
  const s = slide("트램이 생겨도 노인은 철도까지 멀다", "1호선·트램까지 15분 안에 닿는 비율 (노인 걷는 속도 0.7 m/s)");
  card(s, 0.5, 1.6, 4.3, 2.55);
  T(s, "34.4%", { x: 0.8, y: 1.8, w: 3.8, h: 1.0, fontSize: 60, bold: true, color: C.accent2 });
  T(s, "노인이 걸어서 15분 안에 철도를 타는 비율\n시민 전체는 50.0%", { x: 0.8, y: 2.9, w: 3.8, h: 1.0, fontSize: 15 });
  card(s, 0.5, 4.35, 4.3, 2.4);
  T(s, "30,596명", { x: 0.8, y: 4.55, w: 3.8, h: 0.9, fontSize: 44, bold: true, color: C.accent4 });
  T(s, "철도까지 30분 넘게 걸리는 노인 (11.7%)\n24개 동에 흩어져 있음", { x: 0.8, y: 5.5, w: 3.8, h: 1.0, fontSize: 15 });
  s.addChart(pres.ChartType.bar, [
    { name: "노인", labels: ["걷기만", "걷기 + 버스"], values: [34.4, 50.6] },
    { name: "시민 전체", labels: ["걷기만", "걷기 + 버스"], values: [50.0, 61.9] },
  ], Object.assign(chartBase(), {
    x: 5.2, y: 1.6, w: 7.6, h: 4.6, barDir: "col", barGrouping: "clustered", chartColors: [H.accent2, H.accent6],
    title: "15분 안에 1호선·트램에 닿는 비율 (%)", dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisMaxVal: 80, valAxisMinVal: 0,
    showLegend: true, legendPos: "t", legendFontSize: 12, legendColor: H.dk1, objectName: "reach chart",
  }));
  T(s, "철도까지 시간 중앙값: 노인 14.9분, 시민 12.7분", { x: 5.2, y: 6.3, w: 7.6, h: 0.4, fontSize: 14, color: C.accent3 });
  s.addNotes("트램 2호선이 개통돼도 노인 3명 중 2명은 걸어서 15분 안에 철도를 탈 수 없습니다. 시민 전체는 절반이 닿는데 노인은 34.4%입니다. 버스를 한 번 타도 50.6%에 그칩니다. 30분 넘게 걸리는 노인이 3만 명 넘게 있습니다. 그래서 저희는 철도에서 먼 노인 동네에 집중했습니다.");
}

// 2. 구역 선정 (실측 도로 거리: ppt/대화_분석/동별_트램접근_실측.py → ppt/동별_트램접근_실측.md)
{
  const s = slide("지선이 꼭 필요하고, 지선으로 닿는 2개 동", "82개 행정동을 실제 도로 거리로 세 단계 걸렀다 (ppt/대화_분석/동별_트램접근_실측.py)");
  const st = [["트램까지 20분 넘는 노인", "걷기 또는 버스 한 번, 실제 도로 거리\n→ 20분 넘는 노인이 많은 상위 20개 동"],
              ["지선이 필요한가", "걸어서도, 버스 한 번으로도 트램에\n못 가는 노인 5% 이상 · 1호선도 걸어서 못 감"],
              ["지선으로 닿는가", "트램역까지 도로 3 km 이하\n(지선 8분 배차로 버스 6대 안)"]];
  st.forEach(([h, b], i) => {
    const y = 1.6 + i * 1.5;
    card(s, 0.5, y, 4.5, 1.3);
    dot(s, 0.7, y + 0.2, i + 1);
    T(s, h, { x: 1.3, y: y + 0.17, w: 3.6, h: 0.45, fontSize: 16, bold: true, color: C.text2, valign: "middle" });
    T(s, b, { x: 1.3, y: y + 0.62, w: 3.6, h: 0.6, fontSize: 12, color: C.text1 });
  });
  T(s, "기준을 바꿔도 같은 2개 동\n(상위 3~28위 · 못 감 4.5~9.5% · 2.7~3.3 km)", { x: 0.5, y: 6.1, w: 4.5, h: 0.6, fontSize: 13, bold: true, color: C.accent1 });
  const D = [  // 20분 밖 순위, 동, 노인 수, 20분 밖(비율), 못 감 %, 트램역 도로 km, 결과 (동별_트램접근_실측.json)
    ["1", "산성동", "7,205", "6,148 (85%)", "10%", "2.3", "● 선정"], ["2", "산내동", "4,638", "4,638 (100%)", "9%", "6.4", "✗ ③ 멀다"],
    ["3", "석교동", "4,535", "4,535 (100%)", "22%", "2.7", "● 선정"], ["4", "노은3동", "4,502", "4,502 (100%)", "0%", "5.5", "✗ ② 이미 버스"],
    ["5", "내동", "4,292", "4,203 (98%)", "0%", "2.9", "✗ ② 이미 버스"], ["6", "온천2동", "5,841", "3,952 (68%)", "0%", "1.3", "✗ ② 이미 버스"],
    ["8", "구즉동", "3,800", "3,800 (100%)", "10%", "8.4", "✗ ③ 멀다"], ["10", "판암1동", "3,493", "3,460 (99%)", "18%", "2.7", "✗ ② 1호선 61%"],
    ["44", "진잠동", "4,681", "1,696 (36%)", "15%", "2.2", "✗ ① 이미 가깝다"], ["48", "기성동", "1,516", "1,516 (100%)", "71%", "10.2", "✗ ③ 멀다"],
  ];
  const hdr = ["순위", "동", "노인 수", "20분 밖 ①", "못 감 ②", "트램역\n도로 km ③", "결과"]
    .map((t, j) => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.text2 }, align: j > 1 ? "center" : "left" } }));
  const last = D[0].length - 1;
  const rows = D.map((r) => {
    const sel = r[last].startsWith("●");
    return r.map((t, j) => ({ text: t, options: { fill: { color: sel ? "FDE8D2" : C.background1 }, bold: sel && (j < 4 || j === last),
      color: j === last ? (sel ? C.accent2 : C.accent3) : C.text1, align: j > 1 ? "center" : "left" } }));
  });
  s.addTable([hdr, ...rows], { x: 5.3, y: 1.6, w: 7.5, colW: [0.55, 0.95, 0.85, 1.45, 0.85, 1.0, 1.85], rowH: [0.55, ...Array(10).fill(0.44)],
    fontSize: 12, fontFace: "Malgun Gothic", margin: [0, 0.06, 0, 0.06], valign: "middle", border: { type: "solid", pt: 0.5, color: "DDE3E8" } });
  T(s, "순위 = 20분 밖 노인 수 · 노인 0.7 m/s · 통계청 SGIS 2024 · 국가 표준노드링크", { x: 5.3, y: 6.6, w: 7.5, h: 0.3, fontSize: 11, color: C.accent3 });
  s.addNotes("대상 동은 82개 행정동을 실제 도로 거리로 세 단계 걸러서 골랐습니다. 처음에는 직선거리로 계산했는데, 실제 길은 직선보다 1.45배쯤 길어서 도로 거리로 다시 쟀습니다. 첫째, 걸어서 또는 버스 한 번으로 트램역까지 20분 넘게 걸리는 노인이 많은 상위 20개 동을 골랐습니다. 둘째, 지선이 정말 필요한 동만 남겼습니다. 노은3동·내동·온천2동은 느리지만 노인 거의 모두가 이미 버스 한 번으로 트램에 갑니다. 판암1동은 노인 61%가 1호선 판암역까지 걸어갑니다. 셋째, 지선으로 닿는 동만 남겼습니다. 산내동·구즉동은 트램역에서 도로로 6~8 km라 짧은 지선이 아니라 새 간선이 필요합니다. 세 조건을 모두 통과한 동은 산성동과 석교동입니다. 산성동은 노인 7,205명 중 6,148명이 트램까지 20분 넘게 걸려 대전 1위이고, 석교동은 노인 모두가 20분 넘게 걸리며 22%는 버스 한 번으로도 트램에 못 갑니다. 처음 골랐던 진잠동은 노인 64%가 이미 20분 안에 트램에 가서 44위로 빠졌습니다. 기성동은 못 가는 노인 비율이 71%로 가장 높지만 트램역에서 10 km 넘게 떨어진 농촌형 동이라 지선이 아니라 수요응답형 교통이 맞습니다. 기준을 바꿔도 같은 두 동이 나옵니다.");
}

// 3. 노약자 기준
{
  const s = slide("노약자 기준은 이렇게 정했다", "정적 분석과 SUMO에 같은 값을 썼다");
  const st = [["65세 이상", "노약자", "통계청 SGIS 집계구"], ["0.7 m/s", "노인 걷는 속도", "일반 1.2 m/s"], ["485 m", "걸어갈 수 있는 직선거리", "0.7 m/s × 15분 = 630 m ÷ 1.3"],
              ["실측 속도", "버스 속도 (기존 · 지선)", "교통포털 평일 구간 속도"], ["300 m", "트램역 반경", "역세권 판정"]];
  st.forEach(([big, lab, src], i) => {
    const x = 0.5 + i * 2.5;
    card(s, x, 1.8, 2.3, 2.9);
    T(s, big, { x: x + 0.2, y: 2.05, w: 1.95, h: 0.9, fontSize: 24, bold: true, color: C.text2, valign: "middle" });
    T(s, lab, { x: x + 0.2, y: 3.05, w: 1.95, h: 0.7, fontSize: 15, bold: true });
    T(s, src, { x: x + 0.2, y: 3.8, w: 1.95, h: 0.7, fontSize: 12, color: C.accent3 });
  });
  s.addShape(pres.ShapeType.roundRect, { x: 0.5, y: 5.1, w: 12.3, h: 1.5, rectRadius: 0.1, fill: { color: C.background1 }, line: { color: C.accent2, width: 1.25 } });
  T(s, "왜 0.7 m/s인가?", { x: 0.8, y: 5.3, w: 3.2, h: 1.1, fontSize: 18, bold: true, color: C.accent2, valign: "middle" });
  T(s, "보행 신호 기준(일반 1.0, 노인보호구역 0.8 m/s)보다 느린 노인까지 놓치지 않으려고 0.7 m/s로 정했습니다.\n문제제기부터 대상 동 선정, 버스 넘침, 출퇴근 시간, SUMO까지 모두 0.7 m/s입니다.", { x: 4.0, y: 5.3, w: 8.5, h: 1.1, fontSize: 15, valign: "middle" });
  s.addNotes("노약자는 65세 이상으로 정했습니다. 노인 걷는 속도는 0.7 m/s, 15분 동안 걸을 수 있는 거리는 실제 길 630 m, 직선으로 485 m입니다. 버스 속도는 기존 버스와 지선 모두 대전교통포털의 평일 실측 구간 속도를 썼습니다. 지선은 그 길을 지금 달리는 버스의 속도입니다. 보행 신호 기준보다 느린 노인까지 놓치지 않으려는 값이고, 정적 분석과 SUMO 모두 이 값으로 통일했습니다.");
}

// 3-1. 데이터 속 버스 속도 (교통포털 실측)
{
  // 실측: public/data/bus/route_segment_speed.json 평일, 노선마다 시간대 구간 속도 조화평균 → 125개 노선 분포 (ppt/대화_분석/전체노선_실측속도.py)
  const s = slide("대전 버스는 실제로 시속 몇 km로 달리나", "교통포털 버스 통행속도 (평일 10일 평균)  ·  대전 전체 125개 노선  ·  기존 버스는 이 속도로 계산");
  const lab = HRS(6, 23).map((h) => h + "시");
  const SP = {
    "상위 25% 노선": [23.1, 21.1, 19.3, 20.0, 20.0, 19.7, 19.6, 19.3, 19.2, 18.7, 18.4, 18.0, 17.7, 19.1, 19.7, 20.4, 21.8, 21.8],
    "전체 노선 중앙값": [21.1, 18.6, 16.5, 17.4, 17.9, 17.9, 17.7, 17.5, 17.2, 16.8, 16.1, 15.7, 15.3, 17.0, 17.7, 18.6, 19.9, 20.0],
    "하위 25% 노선": [19.7, 17.3, 15.4, 16.0, 16.5, 16.4, 16.4, 16.1, 15.8, 15.3, 14.8, 14.4, 14.0, 15.9, 16.7, 17.5, 18.9, 18.9],
  };
  s.addChart(pres.ChartType.line, Object.entries(SP).map(([name, values]) => ({ name, labels: lab, values })),
    Object.assign(chartBase(), { x: 0.5, y: 1.6, w: 8.2, h: 4.2, chartColors: ["9FB3C2", H.accent1, "9FB3C2"], lineSize: 3, lineDataSymbolSize: 5, showValue: false,
      valAxisMinVal: 10, valAxisMaxVal: 24, valAxisLabelFormatCode: "0", showLegend: true, legendPos: "t", legendFontSize: 12, title: "평일 시간대별 버스 속도 (km/h)", catAxisLabelFontSize: 10 }));
  big(s, 9.0, 1.6, 3.8, "15.3", "가장 느린 퇴근 18시 (중앙값, km/h)", C.accent4);
  big(s, 9.0, 3.2, 3.8, "16.5~17.9", "출근 08시 · 낮 09~14시 (km/h)", C.accent1);
  big(s, 9.0, 4.8, 3.8, "16.5", "시간표 속도 141개 노선 중앙값", C.accent2);
  band(s, "지선 길 실측", "석교 21.3 · 산성 22.5 km/h (하루 평균)  →  편도 11~12분, 가장 느린 퇴근에도 한 바퀴 35~36분");
  s.addNotes("대전 버스가 실제로 몇 km로 달리는지 교통포털 버스 통행속도, 평일 10일 평균으로 봤습니다. 대전 전체 125개 노선의 시간대별 속도입니다. 가운데 선이 중앙값, 위아래 선이 상위와 하위 25% 노선입니다. 가장 느린 퇴근 18시가 시속 15.3 km, 출근 08시와 낮 시간은 16.5에서 17.9 km입니다. 노선 정보의 운행거리를 운행시간으로 나눈 시간표 속도는 정차까지 포함해 141개 노선 중앙값 16.5 km입니다. 정적 분석은 기존 버스와 새 지선 모두 이 실측 속도를 썼습니다. 지선은 그 길을 지금 달리는 버스의 실측으로 석교 시속 21.3 km, 산성 22.5 km이고, 편도 11분에서 12분, 가장 느린 퇴근 시간에도 한 바퀴 35분 안팎입니다.");
}



// 4. 트램 수요 → 감차
{
  const s = slide("트램이 받을 만큼만 버스를 줄인다", "트램 이용 예상 → 대체되는 승객 → 줄일 수 있는 버스");
  card(s, 0.5, 1.6, 5.6, 5.1);
  T(s, "트램 하루 이용 예상", { x: 0.8, y: 1.8, w: 5.0, h: 0.4, fontSize: 16, bold: true, color: C.accent1 });
  T(s, "89,813명", { x: 0.8, y: 2.2, w: 5.0, h: 0.9, fontSize: 44, bold: true, color: C.text2 });
  const steps = ["1호선 역 주변 인구·종사자 대비 승차율 적용", "환승 많은 역 최대 1.3배 (매개중심성)", "겹치는 버스 승객과 비교해 큰 값", "현실화 계수 0.58 (국내 경전철 우이신설·신림선 실제/예측)"];
  steps.forEach((t, i) => { dot(s, 0.8, 3.3 + i * 0.75, i + 1); T(s, t, { x: 1.4, y: 3.3 + i * 0.75, w: 4.5, h: 0.42, fontSize: 14, valign: "middle" }); });
  T(s, "공식 계획 15.8만 명보다 보수적", { x: 0.8, y: 6.25, w: 5.0, h: 0.35, fontSize: 12, color: C.accent3 });
  arrow(s, 6.3, 3.95, 0.5);
  const fun = [["109개 노선", "대전 시내버스 중 실측 있는 노선", C.background2, C.text1], ["29개 노선 63대", "배차 최대 +2분, 정원 57명 안", C.background2, C.text1],
               ["10개 노선 24대", "그중 트램 겹침 정류장 30% 이상", C.background2, C.text1], ["14대", "추천: 201·106·605·706번", C.accent2, C.background1]];
  fun.forEach(([big, sm, fill, col], i) => {
    const w = 5.8, x = 7.0, y = 1.6 + i * 1.3;
    card(s, x, y, w, 1.1, fill);
    T(s, big, { x: x + 0.25, y, w: 2.3, h: 1.1, fontSize: 20, bold: true, color: col, valign: "middle" });
    T(s, sm, { x: x + 2.6, y, w: w - 2.75, h: 1.1, fontSize: 14, color: col, valign: "middle" });
  });
  s.addNotes("트램은 하루 약 9만 명이 탈 것으로 봤습니다. 1호선 역의 승차율을 트램역에 적용하고, 국내 경전철의 실제/예측 비율 0.58로 낮춘 보수적인 값입니다. 이 승객을 받는 만큼 겹치는 버스를 줄입니다. 실측 자료가 있는 대전 109개 노선 중 배차를 최대 2분만 늘려도 정원 57명 안인 노선이 29개 63대, 그중 트램과 겹치는 노선(정류장 30% 이상이 트램역 근처)이 10개 노선 24대입니다. 그중 겹침이 크고 버스가 많이 나오는 201·106·605·706번만 늘려 14대를 확보합니다. 201번은 8분에서 9분으로 5대, 106·605번은 2분 늘려 4대·3대, 706번은 2분 늘려 2대입니다. 트램으로 옮겨 타는 승객은 0명으로 봐서, 지금 승객이 그대로 타도 정원 57명 안입니다.");
}

// 5. 넘침 (추천안 201·106·605·706, 트램 전환 없음: ppt/overflow_plan.py)
{
  const s = slide("줄여도 못 타는 사람은 적다", "정원 57명을 넘으면 근처 비슷한 노선 → 다음 버스 순으로 옮겨 탄다 (05~12시, 트램 전환 없음, 노인 0.7 m/s)");
  const lab = ["지금", "줄인 뒤 · 다음 버스만", "줄인 뒤 · 근처 노선까지"];
  s.addChart(pres.ChartType.bar, [
    { name: "201번 (8→9분)", labels: lab, values: [0, 0, 0] },
    { name: "605번 (11→13분)", labels: lab, values: [1, 433, 103] },
    { name: "106번 (11→13분)", labels: lab, values: [0, 0, 0] },
    { name: "706번 (15→17분)", labels: lab, values: [36, 205, 35] },
  ], Object.assign(chartBase(), {
    x: 0.5, y: 1.6, w: 8.0, h: 5.1, barDir: "col", barGrouping: "clustered", chartColors: [H.accent1, H.accent6, H.accent2, H.accent5],
    title: "못 탄 사람 (명, 05~12시 누적)", dataLabelPosition: "outEnd", dataLabelFormatCode: "#,##0", valAxisLabelFormatCode: "#,##0",
    showLegend: true, legendPos: "t", legendFontSize: 12, legendColor: H.dk1, objectName: "overflow chart",
  }));
  card(s, 8.9, 1.6, 3.9, 2.4);
  T(s, "139명", { x: 9.15, y: 1.8, w: 3.4, h: 0.9, fontSize: 44, bold: true, color: C.accent2 });
  T(s, "네 노선에서 줄인 뒤 못 타는 사람\n(근처 노선까지 쓰면, 다음 버스만이면 638명)", { x: 9.15, y: 2.75, w: 3.5, h: 1.0, fontSize: 14 });
  card(s, 8.9, 4.3, 3.9, 2.4);
  T(s, "0.8%", { x: 9.15, y: 4.5, w: 3.4, h: 0.9, fontSize: 44, bold: true, color: C.accent5 });
  T(s, "네 노선 05~12시 승객\n17,117명 중 못 타는 비율", { x: 9.15, y: 5.45, w: 3.5, h: 1.0, fontSize: 14 });
  s.addNotes("버스를 줄이면 정원 57명을 넘는 버스가 생길 수 있습니다. 못 탄 사람은 근처 정류장의 비슷한 노선, 그다음 다음 버스 순으로 옮겨 탄다고 계산했습니다. 트램으로 옮겨 타는 사람은 0명으로 봤습니다. 201번과 106번은 줄여도 못 타는 사람이 없습니다. 605번과 706번은 다음 버스만 기다리면 638명이지만, 근처 노선을 쓰면 139명으로 줄어듭니다. 네 노선 오전 승객 17,117명 중 0.8%입니다.");
}

// 6. 지선 (ppt/지선_방향별_경로.md: 1안 석교 6 · 산성 7 + 예비 1, 끝 = 트램역 앞 버스정류장)
{
  const s = slide("확보한 14대로 지선 2개, 트램 8분에 맞춘다", "석교 6대 · 산성 7대, 8분 배차 (트램 8분 배차에 맞춤) · 나머지 1대는 예비차");
  const sp = [["석교동", "대성삼거리 → 한화생명이글스파크 (보문산공원역 앞)", "갈 때 4.1 · 올 때 4.2 km · 정류장 10·11곳", "버스 6대 · 8분", "석교동행정복지센터 · 부사오거리(시장·복지관)"],
              ["산성동", "보문산교통광장 → 유천시장 (유천역 앞)", "갈 때 4.6 · 올 때 4.2 km · 정류장 11·10곳", "버스 7대 · 8분", "산성네거리 · 산성시장 · 서부종합시장 · 버드내네거리역"],
              ["예비차", "고장·정비 대비", "지선 13대의 약 8%", "버스 1대", "진잠동 지선은 뺌: 노인 64%가 이미 20분 안"]];
  sp.forEach(([dong, to, km, bus, via], i) => {
    const x = 0.5 + i * 4.15;
    card(s, x, 1.7, 3.95, 3.7, i === 2 ? C.background1 : null);
    if (i === 2) s.addShape(pres.ShapeType.roundRect, { x, y: 1.7, w: 3.95, h: 3.7, rectRadius: 0.1, fill: { type: "none" }, line: { color: C.accent6, width: 1 } });
    dot(s, x + 0.3, 1.95, i < 2 ? i + 1 : "+", i < 2 ? C.accent2 : C.accent3);
    T(s, dong, { x: x + 0.9, y: 1.9, w: 2.9, h: 0.55, fontSize: 24, bold: true, color: C.text2, valign: "middle" });
    T(s, to, { x: x + 0.3, y: 2.65, w: 3.5, h: 0.7, fontSize: 16, bold: true, color: i < 2 ? C.accent1 : C.accent3 });
    T(s, bus, { x: x + 0.3, y: 3.4, w: 3.5, h: 0.6, fontSize: 26, bold: true });
    T(s, km + "\n" + via, { x: x + 0.3, y: 4.1, w: 3.5, h: 1.1, fontSize: 13, color: C.accent3 });
  });
  card(s, 0.5, 5.65, 12.3, 1.05);
  T(s, [{ text: "지선 13대 + 예비 1대 ", options: { bold: true, color: C.text2 } }, { text: "= 감차로 확보한 14대  →  ", options: {} }, { text: "새 버스 없이 운영", options: { bold: true, color: C.accent2 } }],
    { x: 0.8, y: 5.65, w: 11.7, h: 1.05, fontSize: 18, valign: "middle" });
  s.addNotes("확보한 14대로 두 동에서 트램역 앞 버스정류장까지 지선 2개를 만듭니다. 트램역 자체에는 버스가 설 수 없어서, 역에서 가장 가까운 버스정류장을 끝으로 잡았습니다. 석교는 보문산공원역에서 30 m 떨어진 한화생명이글스파크 정류장, 산성은 유천역에서 124 m 떨어진 유천시장 정류장에서 내리고, 올 때는 길 건너편 유천동서대전농협 정류장에서 출발합니다. 유천동서대전농협은 한쪽 차로에만 있어서 트램 쪽으로 가는 버스가 설 수 없기 때문입니다. 길은 실제 도로의 진행 방향을 지켜 갈 때와 올 때를 따로 그렸습니다. 석교동 지선은 대성삼거리에서 석교동행정복지센터와 부사오거리를 지나 갈 때 4.1 km, 올 때 4.2 km이고 버스 6대로 8분마다 다닙니다. 산성동 지선은 보문산교통광장에서 산성네거리, 산성시장, 서부종합시장, 버드내네거리역을 지나 유천역 앞까지 갈 때 4.6 km, 올 때 4.2 km입니다. 그 길을 지금 달리는 버스의 실측 속도로 보면 편도 석교 11~12분, 산성 11~12분이고, 가장 느린 퇴근 시간에도 한 바퀴가 석교 34.6분, 산성 35.6분입니다. 8분 배차에 5대면 되지만, 실제 막힘과 정차에 대비해 석교 6대, 산성 7대를 넣었습니다. 갈 때와 올 때 모두 한쪽 차로를 따라 한 줄로 가고, 유턴하는 곳은 없습니다. 남는 1대는 고장이나 정비에 대비한 예비차입니다. 감차로 확보한 14대 안이라 새 버스를 사지 않아도 됩니다.");
}

// 7. 효과 + 한계 (노선별: ppt/지선_노선별_효과.md)
{
  const s = slide("석교 4,535명 · 산성 4,157명이 더 빨리 간다", "노선마다, 지금(걷기 또는 버스 한 번)보다 2분 넘게 빨라지는 노인 (노인 0.7 m/s, 8분 배차)");
  const RT = [
    ["석교동 지선", "대성삼거리 → 한화생명이글스파크 (보문산공원역 앞)", C.accent2, [["4,535명", "빨라지는 노인 (동 노인 전원)"], ["24.8분", "1명당 줄어든 시간 (목적지 합)"], ["630명", "트램에 처음 닿음 (못 가던 노인 전원)"]],
     "트램역 4,535 · 시장 4,392 · 복지관 3,600"],
    ["산성동 지선", "보문산교통광장 → 유천시장 (유천역 앞)", C.accent1, [["4,157명", "빨라지는 노인 (동 노인 58%)"], ["8.6분", "1명당 줄어든 시간 (목적지 합)"], ["248명", "트램에 처음 닿음 (못 가던 594명 중)"]],
     "트램역 3,883 · 시장 1,057"],
  ];
  RT.forEach(([name, to, col, nums, dest], i) => {
    const x = 0.5 + i * 6.25;
    card(s, x, 1.6, 6.05, 4.0);
    T(s, name, { x: x + 0.3, y: 1.75, w: 5.5, h: 0.5, fontSize: 22, bold: true, color: col, valign: "middle" });
    T(s, to, { x: x + 0.3, y: 2.25, w: 5.5, h: 0.4, fontSize: 14, color: C.accent3 });
    nums.forEach(([big, sm], j) => {
      const y = 2.8 + j * 0.8;
      T(s, big, { x: x + 0.3, y, w: 1.9, h: 0.7, fontSize: 26, bold: true, color: col, valign: "middle" });
      T(s, sm, { x: x + 2.25, y, w: 3.7, h: 0.7, fontSize: 14, valign: "middle" });
    });
    T(s, "목적지별 빨라지는 노인: " + dest, { x: x + 0.3, y: 5.15, w: 5.6, h: 0.35, fontSize: 12, color: C.accent3 });
  });
  s.addShape(pres.ShapeType.roundRect, { x: 0.5, y: 5.85, w: 12.3, h: 0.95, rectRadius: 0.1, fill: { color: C.text2 }, line: { type: "none" } });
  T(s, [{ text: "한계  ", options: { bold: true, color: C.accent2 } }, { text: "정적 분석은 시간표대로 움직인다고 본 값  →  정체·몰림·기다림은 다음 장 SUMO로 확인", options: { color: C.background1 } }],
    { x: 0.8, y: 5.85, w: 11.7, h: 0.95, fontSize: 16, valign: "middle" });
  s.addNotes("효과를 노선마다 보겠습니다. 버스는 진행 방향 오른쪽 정류장에만 서고, 탄 곳에서 진행 방향으로만 간다고 계산했습니다. 석교동 지선으로는 노인 4,535명, 동 노인 전원이 지금보다 빨리 갑니다. 1명당 24.8분이 줄고, 지금 걸어서도 버스 한 번으로도 트램에 못 가던 630명 전원이 트램에 닿습니다. 지금 석교동에는 트램역으로 바로 가는 버스가 없어서, 트램역과 시장, 복지관이 한 노선으로 함께 빨라집니다. 산성동 지선으로는 노인 4,157명, 동 노인의 58%가 빨라집니다. 동 북쪽은 이미 버스로 트램에 가서 1명당 줄어드는 시간은 8.6분으로 석교보다 작고, 효과는 버드내네거리역과 유천역으로 가는 트램 연계에 몰려 있습니다. 트램에 못 가던 노인 594명 중 248명이 새로 닿습니다. 버스 속도는 그 길을 지금 달리는 버스의 교통포털 실측 하루 평균, 석교 시속 21 km, 산성 23 km 안팎입니다. 정적 분석이 보지 못하는 부분은 다음 장에서 정리하겠습니다.");
}

// 8. 한계 → 동적 분석으로 확인 (ppt/04_진행방향.md 가운데 표와 같은 축)
{
  const s = slide("정적 분석이 못 보는 것, SUMO로 확인한다", "정적 분석은 시간표대로 움직인다고 본다  →  SUMO는 사람·버스·승용차를 실제 도로 위에서 움직인다");
  const hd = (t) => ({ text: t, options: { bold: true, color: H.lt1, fill: { color: H.dk2 } } });
  const rows = [
    ["도로 정체", "버스는 늘 실측 평균 속도로 달림", "승용차와 같은 도로를 달린 버스의 실제 운행 시간"],
    ["버스 몰림", "버스가 정확히 8분 간격으로 온다", "정류장에 버스가 실제로 도착한 간격"],
    ["기다림·환승", "기다리는 시간 = 배차 ÷ 2 (지선 4분)", "승객마다 정류장·트램역에서 실제로 기다린 시간"],
    ["감차 노선 혼잡", "1시간 승객이 버스마다 고르게 나뉨", "버스마다 차 안 인원, 정원 57명을 넘어 못 탄 사람"],
    ["지선 한 바퀴", "실측 평균 속도로 편도 11~12분", "정류장마다 서며 돈 한 바퀴 → 석교 6 · 산성 7대로 8분 배차 되나"],
  ];
  s.addTable([[hd("못 보는 것"), hd("정적 분석은 이렇게 가정"), hd("SUMO에서 재는 값")],
    ...rows.map(([k, a, b]) => [{ text: k, options: { bold: true, color: H.dk2 } }, { text: a, options: { color: H.accent3 } }, { text: b, options: { bold: true, color: H.accent5 } }])], {
    x: 0.5, y: 1.6, w: 12.3, colW: [2.3, 4.4, 5.6], rowH: [0.5, 0.72, 0.72, 0.72, 0.72, 0.72], fontSize: 15, fontFace: "Malgun Gothic", color: H.dk1, valign: "middle",
    border: { type: "solid", pt: 0.5, color: "DDE3E8" }, fill: { color: H.lt1 }, margin: [0, 0.12, 0, 0.12], autoPage: false,
  });
  s.addShape(pres.ShapeType.roundRect, { x: 0.5, y: 6.0, w: 12.3, h: 0.8, rectRadius: 0.1, fill: { color: C.text2 }, line: { type: "none" } });
  T(s, [{ text: "같은 조건  ", options: { bold: true, color: C.accent2 } }, { text: "승차 실측 · 정원 57명 · 노인 0.7 m/s · 노선은 그대로  →  차이는 '실제로 움직였을 때'에서만 나온다", options: { color: C.background1 } }],
    { x: 0.8, y: 6.0, w: 11.7, h: 0.8, fontSize: 16, valign: "middle" });
  s.addNotes("정적 분석은 모든 것이 시간표대로 움직인다고 봅니다. 그래서 다섯 가지를 보지 못합니다. 첫째 도로 정체입니다. 버스는 늘 실측 평균 속도로 달린다고 봤지만, SUMO에서는 승용차와 같은 도로를 달린 버스의 실제 운행 시간을 잽니다. 둘째 버스 몰림입니다. 버스가 정확히 8분 간격으로 온다고 봤지만, SUMO에서는 정류장에 버스가 실제로 도착한 간격을 봅니다. 셋째 기다림과 환승입니다. 기다리는 시간을 배차의 절반으로 계산했지만, SUMO에서는 승객마다 정류장과 트램역에서 실제로 기다린 시간을 잽니다. 넷째 감차 노선의 혼잡입니다. 한 시간 승객이 버스마다 고르게 나뉜다고 봤지만, SUMO에서는 버스마다 차 안 인원과 정원을 넘어 못 탄 사람을 셉니다. 다섯째 지선 한 바퀴입니다. 평균 속도로 편도 17분에서 19분을 잡았지만, SUMO에서는 정류장마다 서고 승객이 타고 내린 한 바퀴 시간을 재서 석교 6대, 산성 7대로 8분 배차가 유지되는지 확인합니다. 두 분석은 승차 실측, 정원 57명, 노인 걷는 속도, 노선을 똑같이 써서, 결과 차이는 실제로 움직였을 때에서만 나옵니다.");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

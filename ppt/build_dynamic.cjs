// 동적 분석(SUMO) 본문 6장 + 부록 4장. 자료: 브랜치 claude/optimistic-euler-gia3ob sim_reports/SUMO_1_결과_1205.md · SUMO_2_준비_1206.md · sumo1_pc9_1206/person_times.csv.gz
// 실행: NODE_PATH=<pptxgenjs> node ppt/build_dynamic.cjs
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/e93c29a1-ce0d-4b8c-a47c-a07f8457ffd8_8930bb7a-4f1a-4d3e-9921-e978842a9bf0/pptx/scripts/apply_theme.js");

const OUT = process.argv[2] || "ppt/05_동적분석.pptx";
const THEME = {  // build_plan.cjs와 같은 테마
  name: "RingSpoke Daejeon", headFontFace: "Malgun Gothic", bodyFontFace: "Malgun Gothic",
  colors: { dk1: "1B2430", lt1: "FFFFFF", dk2: "12355B", lt2: "EEF3F7", accent1: "1F6F8B", accent2: "F28C28", accent3: "7A8A99",
            accent4: "C0392B", accent5: "2E8B57", accent6: "9BB7C9", hlink: "1F6F8B", folHlink: "12355B" },
};
const H = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "링앤스포크 대전 - 동적 분석";
pres.author = "8조 팔팔한도시";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 11.4, h: 0.7, fontSize: 28, bold: true, color: C.text2, valign: "middle", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.5, y: 1.0, w: 11.4, h: 0.4, fontSize: 15, color: C.accent3, valign: "top", align: "left" }, text: "" } },
    { text: { text: "링앤스포크 대전 · 8조 팔팔한도시 · 동적 분석 (SUMO)", options: { x: 0.5, y: 7.05, w: 6, h: 0.3, fontSize: 10, color: C.accent3 } } },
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

// 1. 이렇게 돌렸다
{
  const s = slide("대전 하루를 SUMO로 다시 움직였다", "① 지금 노선 24시간 (04~25시) 완료  ·  ② 지선 2개 + 감차 4개 노선은 같은 조건으로 실행 중");
  const cols = [
    ["사람 · 차", ["승객 534,096명 (교통카드 실측 경로)", "노약자 102,131명 · 걷기 0.7 m/s", "승용차 69만 대"]],
    ["도로 · 신호", ["실제 신호 1,752곳 (UTIC 연계 1,439)", "버스전용차로 113구간 (07~09 · 18~20시)", "국가 표준 노드링크 도로망"]],
    ["대중교통", ["버스 5,633 · 트램 658 · 지하철 237회 운행", "정원 버스 57 · 트램 305 · 지하철 474명", "꽉 차면 못 타고 다음 차를 기다림"]],
    ["실행 중 규칙", ["30분 기다리면 다른 노선 다시 찾음", "40분 넘게 기다리면 포기 (기록)", "3분 갇힌 승용차는 뺌"]],
  ];
  cols.forEach(([h, items], i) => {
    const x = 0.5 + i * 3.1;
    card(s, x, 1.6, 2.95, 4.1);
    dot(s, x + 0.25, 1.8, i + 1);
    T(s, h, { x: x + 0.8, y: 1.78, w: 2.0, h: 0.46, fontSize: 18, bold: true, color: C.text2, valign: "middle" });
    T(s, items.map((t) => ({ text: t, options: { bullet: true, breakLine: true } })), { x: x + 0.25, y: 2.5, w: 2.55, h: 3.0, fontSize: 14, paraSpaceAfter: 8 });
  });
  band(s, "같은 조건", "정적 분석과 같은 승차 실측 · 정원 57명 · 노인 0.7 m/s  →  ①과 ②의 차이는 노선 변경에서만 나온다");
  s.addNotes("동적 분석은 SUMO로 대전의 하루를 실제 도로 위에서 다시 움직인 것입니다. 승객 53만 4천 명은 교통카드 실측 경로를 그대로 쓰고, 그중 노약자 10만 2천 명은 0.7 m/s로 걷습니다. 승용차 69만 대가 같은 도로를 달리고, 신호는 UTIC와 연계한 실제 신호, 버스전용차로 113구간도 넣었습니다. 버스 정원은 57명이라 꽉 차면 다음 차를 기다립니다. 30분 기다리면 다른 노선을 다시 찾고, 40분 넘게 기다린 사람은 포기한 것으로 기록합니다. 지금 노선으로 돌린 ①은 끝났고, 지선 2개와 감차 4개 노선을 넣은 ②는 같은 조건으로 돌리고 있습니다.");
}

// 1-2. ①과 ②는 무엇이 다른가
{
  const s = slide("①과 ②, 같은 하루에서 노선만 바꿨다", "① 지금 대전 노선 그대로  vs  ② 우리 개편안 (감차 4개 노선 + 지선 2개)  ·  나머지는 모두 같다");
  const hd = (t, f) => ({ text: t, options: { bold: true, color: H.lt1, fill: { color: f || H.dk2 }, align: "center" } });
  const R = [
    ["버스 노선", "지금 노선 그대로", "201 · 106 · 605 · 706번 배차를 늘림 + 석교 · 산성 지선 2개"],
    ["배차", "201번 8분 · 106번 11분 · 605번 11분 · 706번 15분", "9분 · 13분 · 13분 · 17분, 지선 8분 (05:30~23:30)"],
    ["하루 버스 운행", "6,528회", "7,025회 (감차 −47 · 지선 +544)"],
    ["버스 대수", "지금 그대로", "4개 노선 −14대 → 석교 6 + 산성 7 + 예비 1 (새 버스 0대)"],
    ["승객", "534,096명 (교통카드 실측)", "같은 534,096명 + 지선 이용 예측 노약자 1,962회"],
    ["노약자 경로", "① 시간표에서 가장 빠른 길", "② 시간표에서 다시 고름 (지선을 억지로 태우지 않음)"],
  ];
  s.addTable([[hd(""), hd("① 지금", H.accent3), hd("② 개편안", H.accent2)],
    ...R.map(([k, a, b]) => [{ text: k, options: { bold: true, color: H.dk2 } }, { text: a, options: { align: "center" } }, { text: b, options: { bold: true, color: H.dk1, align: "center" } }])], {
    x: 0.5, y: 1.6, w: 12.3, colW: [2.0, 4.3, 6.0], rowH: [0.48, 0.58, 0.58, 0.58, 0.58, 0.58, 0.58], fontSize: 14, fontFace: "Malgun Gothic", color: H.dk1, valign: "middle",
    border: { type: "solid", pt: 0.5, color: "DDE3E8" }, fill: { color: H.lt1 }, margin: [0, 0.12, 0, 0.12], autoPage: false });
  T(s, [{ text: "같은 것  ", options: { bold: true, color: C.text2 } }, { text: "승용차 69만 대 · 실제 신호 · 버스전용차로 · 정원(버스 57 · 트램 305 · 지하철 474) · 실행 규칙(30분 다시 찾기 · 40분 포기) · 시드", options: { color: C.text1 } }],
    { x: 0.5, y: 5.75, w: 12.3, h: 0.35, fontSize: 13 });
  band(s, "그래서", "①과 ②의 차이 = 노선 개편 효과  ·  ① 완료 · ② 실행 중 (끝나면 같은 지표로 비교)", 6.2);
  s.addNotes("①과 ②는 같은 대전의 하루입니다. ①은 지금 노선을 그대로 돌렸고, ②는 우리 개편안을 넣었습니다. ②에서는 201, 106, 605, 706번의 배차를 각각 9분, 13분, 13분, 17분으로 늘려 버스 14대를 빼고, 그 버스로 석교 지선 6대, 산성 지선 7대를 8분마다 돌리고 1대는 예비로 둡니다. 새 버스는 없습니다. 하루 운행은 감차로 47회 줄고 지선이 544회 늘어 6,528회에서 7,025회가 됩니다. 승객은 같은 53만 4천 명이고, ②에만 정적 모형이 예측한 지선 이용 노약자 1,962회를 더했습니다. 노약자는 바뀐 시간표에서 가장 빠른 길을 다시 고르고, 지선을 억지로 태우지는 않습니다. 승용차, 신호, 정원, 실행 규칙은 모두 같아서 두 결과의 차이를 노선 개편 효과로 읽을 수 있습니다.");
}

// 2. 실측 버스 속도 (교통포털)
{
  // 실측: public/data/bus/route_segment_speed.json 평일, 노선마다 시간대 구간 속도 조화평균 (ppt/대화_분석/감차노선_실측속도.py)
  const s = slide("대전 버스는 실제로 시속 몇 km로 달리나", "교통포털 버스 통행속도 (정류장 구간별 · 평일 10일 평균)  ·  감차 4개 노선 + 전체 125개 노선");
  const lab = HRS(6, 23).map((h) => h + "시");
  const SP = {
    "201번": [18.8, 16.4, 14.5, 15.1, 15.2, 15.1, 14.9, 14.6, 14.3, 13.7, 13.2, 13.1, 13.0, 14.4, 15.0, 15.5, 17.1, 17.6],
    "106번": [19.2, 16.3, 13.9, 15.2, 15.8, 15.6, 15.5, 15.3, 15.2, 14.6, 14.2, 13.7, 13.2, 14.6, 15.6, 16.4, 18.1, 18.2],
    "605번": [19.3, 16.9, 14.7, 15.6, 16.4, 16.3, 16.2, 16.1, 15.8, 15.2, 14.7, 14.3, 13.9, 15.5, 16.5, 17.5, 19.2, 19.4],
    "706번": [20.3, 17.1, 14.3, 15.5, 16.6, 16.6, 16.7, 16.3, 15.9, 15.2, 14.7, 14.1, 13.3, 15.5, 16.7, 17.6, 19.3, 19.7],
    "전체 노선 중앙값": [21.1, 18.6, 16.5, 17.4, 17.9, 17.9, 17.7, 17.5, 17.2, 16.8, 16.1, 15.7, 15.3, 17.0, 17.7, 18.6, 19.9, 20.0],
    "정적 가정 14.4": Array(18).fill(14.4),
  };
  s.addChart(pres.ChartType.line, Object.entries(SP).map(([name, values]) => ({ name, labels: lab, values })),
    Object.assign(chartBase(), { x: 0.5, y: 1.6, w: 8.2, h: 4.2, chartColors: [H.accent1, H.accent2, H.accent5, "7A5AA6", "8A99A6", H.accent4], lineSize: 2.5, lineDataSymbolSize: 4, showValue: false,
      valAxisMinVal: 10, valAxisMaxVal: 22, valAxisLabelFormatCode: "0", showLegend: true, legendPos: "t", legendFontSize: 11, title: "평일 시간대별 버스 속도 (km/h)", catAxisLabelFontSize: 10 }));
  big(s, 9.0, 1.6, 3.8, "13.0~13.9", "감차 4개 노선 가장 느린 18시 (km/h)", C.accent4);
  big(s, 9.0, 3.2, 3.8, "14.3~16.7", "낮 09~14시 (km/h)", C.accent1);
  big(s, 9.0, 4.8, 3.8, "12.8~15.1", "시간표 속도 (정차 포함, km/h)", C.accent2);
  band(s, "정적 가정 14.4", "= 102번 운행거리 21.3 km ÷ 운행시간 89분 (대전 BIS 노선정보)  →  퇴근 실측 수준");
  s.addNotes("정적 분석은 버스가 시속 14.4 km로 달린다고 봤습니다. 이 값은 대전 버스정보시스템 노선정보에서 102번의 운행거리 21.3 km를 운행시간 89분으로 나눈 값입니다. 이 값이 맞는지 교통포털의 버스 통행속도 실측, 평일 10일 평균으로 확인했습니다. 감차하는 201, 106, 605, 706번은 낮 시간 시속 14에서 17 km, 가장 느린 퇴근 18시에 13에서 14 km입니다. 전체 125개 노선 중앙값은 퇴근 때 15.3 km, 낮에는 17 km 안팎입니다. 시간표로 계산한 속도, 즉 거리를 운행 시간으로 나눈 값은 정차까지 포함해 12.8에서 15.1 km입니다. 그래서 정적 분석의 14.4 km는 퇴근 시간 실측과 비슷한 느린 쪽 값이고, 지선 운행 시간을 실제보다 넉넉하게 잡은 보수적인 값입니다. 참고로 SUMO ①의 버스 속도도 이 실측의 0.99에서 1.20배로, 실측을 따라갑니다.");
}

// 3. 정적 분석 가정 vs SUMO ① (짧게)
{
  const s = slide("정적 분석 가정, SUMO ①에서 보니", "같은 수요 · 정원 57명 · 노선에 시간 · 도로만 더함 → 차이 = 정적이 놓친 것  ·  부록 A~D");
  const hd = (t) => ({ text: t, options: { bold: true, color: H.lt1, fill: { color: H.dk2 }, align: "center" } });
  const ok = { text: "맞음", options: { bold: true, color: H.accent5, align: "center" } };
  const lo = (t) => ({ text: t || "작게 봄", options: { bold: true, color: H.accent4, align: "center" } });
  const cf = (lvl, why, col) => ({ text: [{ text: lvl, options: { bold: true, color: col, breakLine: true } }, { text: why, options: { fontSize: 11, color: C.accent3 } }], options: { align: "center" } });
  const R = [
    ["버스 평균 속도 14.4 km/h", "버스 구간 속도가 실측과 맞음 (0.99~1.20배)", ok, cf("강함", "실측으로 확인", H.accent5)],
    ["승객이 버스마다 고르게 나뉜다", "정원 57명 꽉 찬 운행 하루 1,491회 (출퇴근에 몰림)", lo(), cf("방향 확실", "숫자는 1회 실행", H.accent1)],
    ["그 시간 승객은 그 시간에 탄다", "06~08시엔 수요의 0.77배만 탐 → 19~22시로 밀림", lo(), cf("방향 확실", "크기는 참고", H.accent1)],
    ["버스가 시간표대로 온다", "3대 중 1대는 10분 넘게 늦음 (낮 30% 안팎)", lo(), cf("약함 · 경향만", "교착 영향 포함", H.accent4)],
    ["기다림 = 배차 ÷ 2", "노약자 실제 기다림 중앙값 6.8분 · 20분 넘게 11.4%", lo("작게 봤을 수 있음"), cf("중간", "몰림 · 환승 포함", H.accent2)],
  ];
  s.addTable([[hd("정적 분석 가정"), hd("SUMO ① 결과"), hd("판정"), hd("믿을 수 있는 정도")], ...R.map(([a, b, c, d]) => [{ text: a, options: { bold: true, color: H.dk2 } }, { text: b }, c, d])], {
    x: 0.5, y: 1.6, w: 12.3, colW: [3.3, 5.1, 1.8, 2.1], rowH: [0.45, 0.6, 0.6, 0.6, 0.6, 0.6], fontSize: 14, fontFace: "Malgun Gothic", color: H.dk1, valign: "middle",
    border: { type: "solid", pt: 0.5, color: "DDE3E8" }, fill: { color: H.lt1 }, margin: [0, 0.1, 0, 0.1], autoPage: false });
  T(s, "①은 지금 노선이라 개편안(감차 4개 노선 · 지선 2개) 효과는 직접 확인하지 못한다 → ②에서 확인", { x: 0.5, y: 5.5, w: 12.3, h: 0.4, fontSize: 13, color: C.accent3 });
  band(s, "정리", "속도 가정은 SUMO가 확인  ·  만차 · 기다림은 정적이 작게 봤다  →  개편안은 같은 조건의 ②로 확인");
  s.addNotes("SUMO ①은 정적 분석과 같은 교통카드 수요, 같은 정원 57명, 같은 노선을 쓰고 시간과 도로만 더했습니다. 그래서 두 결과의 차이가 곧 정적 가정이 놓친 부분입니다. 버스 평균 속도 14.4 km/h는 SUMO 버스 속도가 실측과 맞아서 믿을 수 있습니다. 정적 분석의 편도 시간과 버스 대수 계산이 맞다는 근거입니다. 정적 분석은 승객이 버스마다 고르게 나뉘고 그 시간에 다 탄다고 봤는데, SUMO에서는 정원 57명이 꽉 찬 운행이 하루 1,491회이고 출근 시간엔 수요의 0.77배만 탑니다. 정원이 있으면 반드시 생기는 현상이라 방향은 확실하고, 숫자는 한 번 돌린 결과라 참고로 봅니다. 3대 중 1대가 10분 넘게 늦는 것은 SUMO 교착 지점 영향이 섞여 있어 경향으로만 봅니다. 노약자 기다림 중앙값 6.8분은 버스 몰림과 환승이 들어가 정적의 배차 절반보다 큽니다. 다만 ①은 지금 노선이라 개편안 효과는 직접 확인하지 못합니다. 정리하면 속도 가정은 SUMO가 확인했고, 만차와 기다림은 정적이 작게 봤습니다. 개편안은 같은 조건의 SUMO ②로 확인합니다.");
}

// 7. ② 무엇이 바뀌나
{
  const s = slide("②: 같은 하루에 지선 2개를 넣고 4개 노선을 줄인다", "SUMO ② 실행 중 (①과 같은 설정, 바뀐 것은 시간표와 노약자 경로뿐)  ·  sim_reports/SUMO_2_준비_1206.md");
  const hd = (t) => ({ text: t, options: { bold: true, color: H.lt1, fill: { color: H.dk2 }, align: "center" } });
  const rows = [["201번", "8 → 9분", "112 → 100회", "−12"], ["106번", "11 → 13분", "91 → 77회", "−14"], ["605번", "11 → 13분", "87 → 74회", "−13"], ["706번", "15 → 17분", "68 → 60회", "−8"],
                ["석교 지선", "8분 · 6대", "갈 때 136 + 올 때 136", "+272"], ["산성 지선", "8분 · 7대", "갈 때 136 + 올 때 136", "+272"]];
  s.addTable([[hd("노선"), hd("배차"), hd("하루 운행"), hd("변화")],
    ...rows.map((r, i) => r.map((t, j) => ({ text: t, options: { align: j ? "center" : "left", bold: j === 3, color: j === 3 ? (i < 4 ? H.accent4 : H.accent5) : H.dk1 } })))], {
    x: 0.5, y: 1.6, w: 6.6, colW: [1.4, 1.4, 2.5, 1.3], rowH: 0.52, fontSize: 14, fontFace: "Malgun Gothic", valign: "middle",
    border: { type: "solid", pt: 0.5, color: "DDE3E8" }, fill: { color: H.lt1 }, margin: [0, 0.1, 0, 0.1], autoPage: false });
  T(s, "지선: 05:30~23:30, 방향별 SUMO 정류장(끝 = 트램역 앞 버스정류장), 갈 때 · 올 때 따로, 유턴 없음. 빈 도로 시험 544회 모두 정상.", { x: 0.5, y: 5.35, w: 6.6, h: 0.6, fontSize: 12, color: C.accent3 });
  card(s, 7.4, 1.6, 5.4, 4.3);
  T(s, "①과 비교할 지표", { x: 7.65, y: 1.75, w: 5, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
  T(s, [
    "감차 4개 노선: 출근 · 퇴근 만차 횟수, 못 타고 포기한 사람",
    "지선: 한 바퀴 시간 · 실제 배차 간격 · 1대 최대 인원",
    "석교 · 산성 노약자: 기다린 시간, 트램역까지 걸린 시간",
    "도로: 지선 운행이 늘어도 승용차 · 다른 버스가 느려지지 않는지",
  ].map((t) => ({ text: t, options: { bullet: true, breakLine: true } })), { x: 7.65, y: 2.25, w: 5, h: 2.6, fontSize: 14, paraSpaceAfter: 8 });
  T(s, "지선 타는 노약자: 교통카드 승객 346명 + 팀 모형 예측분 1,962회 추가(①에는 없음 → 따로 비교)", { x: 7.65, y: 4.85, w: 5, h: 0.9, fontSize: 12, color: C.accent3 });
  band(s, "운행 수", "하루 6,528 → 7,025회  ·  감차 −47 · 지선 +544  ·  새 버스 0대 (석교 6 + 산성 7 + 예비 1)");
  s.addNotes("②는 같은 하루에 우리 개편안을 넣은 것입니다. 201, 106, 605, 706번 배차를 늘려 하루 47회를 줄이고, 그 버스로 석교 지선 6대, 산성 지선 7대를 8분마다 05시 30분부터 23시 30분까지 돌립니다. 지선은 트램역 앞 버스정류장을 끝으로, 방향마다 SUMO 정류장을 맞춰 넣었고 빈 도로 시험에서 544회 모두 정상으로 끝났습니다. 교통카드 승객만으로는 지선을 타는 노약자가 346명뿐이라, 정적 모형이 예측한 지선 이용 노인을 추가로 넣었습니다. 이 사람들은 ①에 없어서 따로 비교합니다. ①과 비교할 지표는 감차 노선의 만차와 포기한 사람, 지선의 한 바퀴 시간과 배차, 석교·산성 노약자의 기다린 시간과 트램역까지 걸린 시간, 그리고 도로가 더 막히지 않는지입니다.");
}

// 8. 한계
{
  const s = slide("동적 분석의 한계", "발표에서 함께 밝힐 것 (sim_reports/SUMO_1_결과_1205.md 4장)");
  const L = [
    ["승용차만 넣음", "화물차 · 택시가 빠져 실측보다 덜 막힘 (VDS 1.4~1.6배 빠름, 교차로 통과량 약 30%)", "버스 시간은 짧게 = 보수적"],
    ["08:17 한 번 재시작", "대전역 트램 구간에서 멈춰 08:00부터 다시 돌림 → 07시대 출발 승객 일부 빠짐", "08시 탑승 0.79"],
    ["교착 지점", "113 · 115 · 123번 경로 몇 곳에서 버스가 크게 늦고 끝까지 쌓임", "늦은 노선 상위는 과대"],
    ["다시 찾기 규칙", "같은 정류장 환승만 다시 찾음(걷기 붙이면 SUMO가 멈춤), 40분 넘으면 뺌", "포기 1.1%는 하한"],
    ["노약자 집 출발", "집에서 걸어 나오는 노약자는 일부 동만, 나머지는 정류장 출발", "①·② 같은 조건"],
  ];
  const hd = (t) => ({ text: t, options: { bold: true, color: H.lt1, fill: { color: H.dk2 } } });
  s.addTable([[hd("한계"), hd("내용"), hd("결과에 미치는 영향")], ...L.map(([a, b, c]) => [{ text: a, options: { bold: true, color: H.dk2 } }, { text: b }, { text: c, options: { color: H.accent4, bold: true } }])], {
    x: 0.5, y: 1.6, w: 12.3, colW: [2.3, 7.3, 2.7], rowH: [0.5, 0.72, 0.72, 0.72, 0.72, 0.72], fontSize: 14, fontFace: "Malgun Gothic", color: H.dk1, valign: "middle",
    border: { type: "solid", pt: 0.5, color: "DDE3E8" }, fill: { color: H.lt1 }, margin: [0, 0.12, 0, 0.12], autoPage: false });
  band(s, "그래도", "①과 ②는 수요 · 도로 · 신호 · 규칙이 같아서, 두 결과의 '차이'는 노선 개편 효과로 읽을 수 있다");
  s.addNotes("동적 분석에도 한계가 있습니다. 승용차만 넣어 도로가 실측보다 덜 막히고, 그래서 버스 시간은 보수적으로 짧게 나옵니다. 08시 17분 대전역 트램 구간에서 SUMO가 한 번 멈춰 08시부터 다시 돌렸고, 그때 이동 중이던 승객 일부가 빠졌습니다. 몇몇 교착 지점에서 버스가 크게 늦습니다. 다른 노선을 다시 찾는 규칙은 같은 정류장 환승만 하고, 40분 넘게 기다린 사람은 뺐습니다. 하지만 ①과 ②는 수요, 도로, 신호, 규칙이 모두 같아서 두 결과의 차이는 노선 개편 효과로 읽을 수 있습니다.");
}

// 부록 (정적 vs ① 자세히)
// 3. 탑승이 뒤로 밀린다
{
  const s = slide("부록 A · 출근 시간엔 버스가 꽉 차서, 승객이 뒤 시간으로 밀린다", "시간대별 버스·철도 탑승  SUMO ÷ 정적 (정적 = 교통카드 수요를 정원 없이 그대로 실은 값)");
  const lab = HRS(6, 22).map((h) => h + "시");
  const v = [0.77, 0.76, 0.79, 1.01, 1.05, 0.99, 0.95, 0.99, 0.98, 0.93, 0.92, 0.91, 0.90, 1.22, 1.15, 1.06, 1.13];
  s.addChart(pres.ChartType.bar, [{ name: "SUMO ÷ 정적", labels: lab, values: v }], Object.assign(chartBase(), {
    x: 0.5, y: 1.6, w: 8.2, h: 4.2, barDir: "col", chartColors: [H.accent1], valAxisMinVal: 0, valAxisMaxVal: 1.4, dataLabelFormatCode: "0.00", valAxisLabelFormatCode: "0.0",
    title: "1보다 작으면 그 시간에 못 탐, 크면 밀려서 탐", dataLabelFontSize: 9, catAxisLabelFontSize: 10, showLegend: false }));
  big(s, 9.0, 1.6, 3.8, "0.76~0.79", "06~08시: 만차라 그 시간에 못 탐", C.accent4);
  big(s, 9.0, 3.2, 3.8, "1.06~1.22", "19~22시: 밀린 퇴근 승객이 뒤늦게 탐", C.accent2);
  big(s, 9.0, 4.8, 3.8, "정원 57명", "정적에는 없고 SUMO에만 있는 차이", C.accent1);
  band(s, "정적이 못 본 것", "같은 수요라도 정원이 차면 '언제 타느냐'가 바뀐다  →  감차 노선은 이 시간대를 봐야 한다");
  s.addNotes("시간대별로 SUMO에서 실제로 탄 횟수를 정적 수요로 나눴습니다. 출근 시간 6시부터 8시는 0.76에서 0.79로, 수요의 4분의 1 가까이가 그 시간에 타지 못합니다. 버스가 정원 57명으로 꽉 차기 때문입니다. 반대로 19시부터 22시는 1을 넘습니다. 퇴근 시간에 못 탄 승객이 뒤늦게 타는 것입니다. 정적 분석은 정원이 없어 보지 못한 차이입니다. 그래서 감차 노선은 출퇴근 시간대를 따로 봐야 합니다.");
}

// 4. 만차
{
  const s = slide("부록 B · 정원을 넘는 노선은 SUMO에서 매번 만차가 된다", "57명이 꽉 찬 운행 (꽉 찬 시각 기준, 하루 1,491회)  ·  정적 예측 vs SUMO");
  const lab = HRS(6, 22).map((h) => h + "시");
  const v = [4, 94, 96, 96, 61, 40, 78, 75, 87, 129, 181, 192, 189, 98, 39, 24, 7];
  s.addChart(pres.ChartType.bar, [{ name: "만차 운행", labels: lab, values: v }], Object.assign(chartBase(), {
    x: 0.5, y: 1.6, w: 6.6, h: 4.2, barDir: "col", chartColors: [H.accent4], title: "57명 만차 운행 (회)", dataLabelFontSize: 9, catAxisLabelFontSize: 9, showLegend: false, valAxisLabelFormatCode: "#,##0" }));
  const hd = (t) => ({ text: t, options: { bold: true, color: H.lt1, fill: { color: H.dk2 }, align: "center" } });
  const rows = [["102번 07시", "102명", "57명", "1,514 → 857"], ["102번 08시", "131명", "57명", "1,985 → 1,203"], ["102번 09시", "72명", "57명", "1,268 → 1,055"],
                ["605번 07시", "74명", "57명", "786 → 659"], ["605번 08시", "78명", "57명", "866 → 694"]];
  s.addTable([[hd("노선 · 시간"), hd("정적 1대 최대"), hd("SUMO 1대 최대"), hd("탑승 정적 → SUMO")],
    ...rows.map((r) => r.map((t, j) => ({ text: t, options: { align: j ? "center" : "left", bold: j === 2, color: j === 2 ? H.accent4 : H.dk1 } })))], {
    x: 7.4, y: 1.6, w: 5.4, colW: [1.35, 1.25, 1.25, 1.55], rowH: 0.5, fontSize: 13, fontFace: "Malgun Gothic", valign: "middle",
    border: { type: "solid", pt: 0.5, color: "DDE3E8" }, fill: { color: H.lt1 }, margin: [0, 0.08, 0, 0.08], autoPage: false });
  T(s, "정적 분석에서 정원을 넘던 102 · 605번 출근 시간은 SUMO에서 모든 운행이 57명 만차다. 넘친 승객은 다음 차를 기다리거나 다른 노선을 다시 찾는다.", { x: 7.4, y: 4.75, w: 5.4, h: 1.1, fontSize: 13, color: C.accent3 });
  band(s, "② 확인", "605번은 감차 노선(11 → 13분)  →  ②에서 출근 시간 만차 · 못 탄 사람이 얼마나 느는지가 핵심 지표");
  s.addNotes("정원 57명이 꽉 찬 운행은 하루 1,491회입니다. 퇴근 시간 16시부터 18시, 출근 시간 7시부터 9시에 몰립니다. 정적 분석에서 1대에 102명, 131명이 탄다고 나온 102번 출근 시간은 SUMO에서 모든 운행이 57명 만차이고, 탑승은 1,985회에서 1,203회로 줄어듭니다. 605번도 같습니다. 605번은 우리가 배차를 11분에서 13분으로 늘리는 감차 노선이라, ②에서 출근 시간 만차와 못 탄 사람이 얼마나 느는지가 가장 중요한 확인 지표입니다.");
}

// 5. 기다림
{
  const s = slide("부록 C · 노약자는 평균 9.5분 기다리고, 11%는 20분 넘게 기다린다", "SUMO ① 승객별 기다린 시간 (끝까지 간 노약자 98,844명)  ·  정적 분석 가정 = 배차 ÷ 2");
  const lab = HRS(6, 23).map((h) => h + "시");
  const v = [8.8, 5.1, 5.7, 6.6, 6.6, 6.3, 6.9, 6.8, 6.9, 7.1, 7.4, 7.3, 6.4, 6.6, 6.0, 6.4, 6.7, 5.7];
  s.addChart(pres.ChartType.bar, [{ name: "노약자 기다린 시간 (중앙값, 분)", labels: lab, values: v }], Object.assign(chartBase(), {
    x: 0.5, y: 1.6, w: 8.2, h: 4.2, barDir: "col", chartColors: [H.accent1], title: "노약자 기다린 시간 중앙값 (출발 시각별, 분)", dataLabelFontSize: 9, catAxisLabelFontSize: 9, showLegend: false, dataLabelFormatCode: "0.0" }));
  big(s, 9.0, 1.6, 3.8, "6.8분", "기다린 시간 중앙값 (평균 9.5분)", C.accent1);
  big(s, 9.0, 3.2, 3.8, "11.4%", "20분 넘게 기다린 노약자", C.accent2);
  big(s, 9.0, 4.8, 3.8, "5,767명", "40분 넘게 기다리다 포기 (전체 1.1%)", C.accent4);
  band(s, "② 확인", "지선 8분 배차면 정적 가정은 4분  →  SUMO에서 석교 · 산성 노약자가 실제로 몇 분 기다리는지 비교");
  s.addNotes("정적 분석은 기다리는 시간을 배차의 절반으로 봤습니다. SUMO에서는 승객마다 실제로 기다린 시간을 잽니다. 지금 노선에서 끝까지 간 노약자 9만 8천여 명의 기다린 시간은 중앙값 6.8분, 평균 9.5분이고, 11.4%는 20분 넘게 기다렸습니다. 40분 넘게 기다리다 포기한 사람은 5,767명, 전체의 1.1%이고 퇴근 시간 17시부터 19시에 2,644명이 몰립니다. 대부분 버스가 꽉 차서 못 탄 사람입니다. ②에서는 지선 8분 배차, 정적 가정 4분이 실제로 몇 분이 되는지 석교와 산성 노약자로 비교합니다.");
}

// 6. 정시성
{
  const s = slide("부록 D · 버스 3대 중 1대는 시간표보다 10분 넘게 늦는다", "정류장 도착 시각  SUMO vs 실측 속도로 계산한 시각  ·  10분 넘게 늦은 비율");
  const lab = HRS(6, 22).map((h) => h + "시");
  const v = [4.3, 19.3, 30.7, 33.0, 33.2, 29.9, 29.3, 28.4, 29.7, 32.6, 30.3, 29.7, 33.5, 37.1, 34.5, 32.9, 34.1];
  s.addChart(pres.ChartType.line, [{ name: "10분 넘게 늦음 (%)", labels: lab, values: v }], Object.assign(chartBase(), {
    x: 0.5, y: 1.6, w: 8.2, h: 4.2, chartColors: [H.accent4], lineSize: 3, lineDataSymbolSize: 6, title: "10분 넘게 늦은 정류장 도착 (%)", dataLabelFontSize: 9, catAxisLabelFontSize: 9,
    showLegend: false, valAxisMinVal: 0, valAxisMaxVal: 40, dataLabelFormatCode: "0", dataLabelPosition: "t" }));
  card(s, 9.0, 1.6, 3.8, 4.2);
  T(s, "출근 시간 가장 늦은 노선", { x: 9.25, y: 1.75, w: 3.4, h: 0.4, fontSize: 15, bold: true, color: C.text2 });
  T(s, [["113번 09시", "+101분"], ["113번 08시", "+83분"], ["123번 09시", "+51분"], ["101번 09시", "+45분"], ["115번 08시", "+42분"]].map(([a, b]) =>
    [{ text: a + "   ", options: {} }, { text: b, options: { bold: true, color: C.accent4, breakLine: true } }]).flat(), { x: 9.25, y: 2.25, w: 3.4, h: 2.2, fontSize: 15, paraSpaceAfter: 6 });
  T(s, "교착 몇 곳에서 생긴 지연이 노선 끝까지 쌓인다. 늦음 중앙값은 낮 2~3.5분.", { x: 9.25, y: 4.6, w: 3.4, h: 1.1, fontSize: 12, color: C.accent3 });
  band(s, "② 확인", "지선 한 바퀴(석교 44.6 · 산성 46.3분)가 막힘 속에서도 6 · 7대로 8분 배차를 지키는지");
  s.addNotes("버스가 시간표대로 오는지도 봤습니다. 실측 속도로 계산한 도착 시각보다 10분 넘게 늦은 비율이 출근 시간부터 30% 안팎, 저녁에는 35% 안팎입니다. 버스 3대 중 1대꼴입니다. 늦음의 중앙값은 낮에 2분에서 3.5분이지만, 113번처럼 교착이 생기는 몇몇 노선은 출근 시간에 100분 가까이 늦고 그 지연이 노선 끝까지 쌓입니다. 정적 분석은 버스가 정확히 시간표대로 온다고 봤습니다. ②에서는 지선 한 바퀴가 막힘 속에서도 석교 6대, 산성 7대로 8분 배차를 지키는지 확인합니다.");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();

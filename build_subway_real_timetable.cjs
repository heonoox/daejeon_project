/**
 * 대전교통공사 공식 열차시각표(평일/휴일 × 상선/하선, EUC-KR CSV 4개)를
 * 파싱해서 열차별 "역마다 실제로 그 역을 지난 시각"을 그대로 담는다.
 *
 * 지금까지 SubwayTrainSimulation은 배차표 통계(firstDeparture/
 * lastDeparture/tripCount)로 출발시각을 균등 생성(synthesizeDepartures)해서
 * 썼는데, 그러면 "그 시간대에 실제 몇 대가 다녔는지"도 평균 추정치가 돼서
 * 승하차 인원을 나눌 때 진짜 배차와 어긋남. 이 실제 시각표가 있으니
 * 그걸 그대로 쓴다.
 *
 * 표 구조: 가로=열차번호(1002,1004,...), 세로=역, 칸=그 역을 지난 시각.
 * 단거리 운행(단거리 열차)이 섞여있어 일부 칸은 비어있음(중간에 빈 칸은
 * 없고 앞/뒤 끝에서만 비어있음 - 확인함). 자정을 넘는 칸("00:12" 등)이
 * 있어서 이전 시각보다 작아지면 다음날로 보고 1440을 더해 누적시킨다.
 *
 * 출력: { 평일: { "반석(칠성대)": [...], "판암(대전대)": [...] }, 휴일: {...} }
 * 각 열차 = { dep, stationOrder: [stationNo,...], offsets: [분,...] } -
 * dep은 그 열차가 실제로 다니는 구간의 첫 역 시각(절대 clockMin),
 * offsets[0]=0부터 dep 기준 경과분. interpolateAlongStations가 그대로
 * 쓸 수 있는 모양.
 */

const fs = require("fs");
const path = require("path");
const { execSync } = require("child_process");

const ROOT_DIR = __dirname;
const RAW_DIR = path.join(ROOT_DIR, "public/data/대전교통공사_열차시각표_20250831");
const STATIONS_PATH = path.join(ROOT_DIR, "public/data/subway/daejeon_subway_stations.geojson");
const OUTPUT_PATH = path.join(ROOT_DIR, "public/data/subway/subway_real_timetable.json");

const FILES = {
  평일: { 상선: "대전도시철도 열차시각표(평일 상선).csv", 하선: "대전도시철도 열차시각표(평일 하선).csv" },
  휴일: { 상선: "대전도시철도 열차시각표(휴일 상선).csv", 하선: "대전도시철도 열차시각표(휴일 하선).csv" },
};

// 상선=반석->판암(내림차순 stationNo)이라 '판암(대전대)' 방향, 하선은 그 반대
const DIR_BY_LINE = { 상선: "판암(대전대)", 하선: "반석(칠성대)" };

function parseCsvLine(line) {
  return line.split(",");
}

function toMin(hhmm) {
  const [h, m] = hhmm.split(":").map(Number);
  return h * 60 + m;
}

function main() {
  console.log("지하철 실제 시각표 파싱 시작");

  const stations = JSON.parse(fs.readFileSync(STATIONS_PATH, "utf-8"));
  const stationNoByName = new Map(
    stations.features.map((f) => [f.properties.name.replace(/역$/, ""), f.properties.stationNo])
  );

  const result = { 평일: {}, 휴일: {} };

  for (const dayType of Object.keys(FILES)) {
    for (const line of Object.keys(FILES[dayType])) {
      const filePath = path.join(RAW_DIR, FILES[dayType][line]);
      const utf8 = execSync(`iconv -f CP949 -t UTF-8 "${filePath}"`, { encoding: "utf-8", maxBuffer: 1024 * 1024 * 20 });
      const rows = utf8.split(/\r?\n/).filter(Boolean).map(parseCsvLine);
      const header = rows[0];
      const trainNos = header.slice(1);

      // stationNo -> row values(열차별 시각)
      const rowsByStationNo = new Map();
      for (const row of rows.slice(1)) {
        const name = row[0].trim();
        const stationNo = stationNoByName.get(name);
        if (!stationNo) {
          console.warn(`  역 이름 매칭 실패: "${name}"`);
          continue;
        }
        rowsByStationNo.set(stationNo, row.slice(1));
      }

      // 이 파일의 역 순서(상선=내림차순/하선=오름차순 stationNo)
      const stationOrder = [...rowsByStationNo.keys()].sort((a, b) =>
        line === "상선" ? Number(b) - Number(a) : Number(a) - Number(b)
      );

      const trains = [];
      for (let col = 0; col < trainNos.length; col++) {
        const visited = [];
        for (const stationNo of stationOrder) {
          const raw = rowsByStationNo.get(stationNo)[col];
          if (raw && raw.trim()) visited.push({ stationNo, time: raw.trim() });
        }
        if (visited.length < 2) continue; // 1개 역만 있는 건 쓸모없음(소수 발생 가능)

        let prevMin = null;
        let dayOffset = 0;
        const absMin = visited.map((v) => {
          let m = toMin(v.time);
          if (prevMin != null && m < prevMin) dayOffset += 1440; // 자정 넘김
          m += dayOffset;
          prevMin = m;
          return m;
        });

        const dep = absMin[0];
        trains.push({
          trainNo: trainNos[col],
          dep,
          stationOrder: visited.map((v) => v.stationNo),
          offsets: absMin.map((m) => m - dep),
        });
      }

      const dir = DIR_BY_LINE[line];
      result[dayType][dir] = trains;
      console.log(`${dayType} ${line}(${dir}): 열차 ${trains.length}대, 역 ${stationOrder.length}개`);
    }
  }

  fs.mkdirSync(path.dirname(OUTPUT_PATH), { recursive: true });
  fs.writeFileSync(OUTPUT_PATH, JSON.stringify(result));
  console.log(`저장: ${OUTPUT_PATH}`);
}

main();

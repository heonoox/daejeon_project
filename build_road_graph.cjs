
const fs = require("fs");
const path = require("path");

// ========================================
// 설정
// ========================================
//
// 표준노드링크(daejeon_link.geojson)를 라우팅용 그래프로 변환한다.
// 노드 좌표만 쓰고 링크 중간 곡선은 버린다 - 경로탐색 결과를 그릴 때
// 약간 덜 매끄럽지만(노드 사이가 짧아서 눈에 거의 안 띔), 파일 크기가
// 1/5 이하로 줄어든다.
//
// shortcut: 일방통행 플래그가 데이터에 없어서 모든 링크를 양방향으로
// 취급한다 (실제로 일방통행인 도로도 역주행 가능한 것처럼 라우팅될 수
// 있음). 정확한 일방통행 플래그를 구하면 그때 고칠 것.

const ROOT_DIR = __dirname;

const INPUT_PATH = path.join(
  ROOT_DIR,
  "public",
  "data",
  "nodelink",
  "daejeon_link.geojson"
);

const OUTPUT_PATH = path.join(
  ROOT_DIR,
  "public",
  "data",
  "road_graph.json"
);

function main() {
  console.log("도로 그래프 생성 시작");

  const data = JSON.parse(fs.readFileSync(INPUT_PATH, "utf8"));

  const nodes = {};
  const edges = [];

  for (const feature of data.features) {
    const p = feature.properties;
    const length = Number(p.LENGTH);

    if (!p.F_NODE || !p.T_NODE || !Number.isFinite(length) || length <= 0) {
      continue;
    }

    const parts =
      feature.geometry.type === "LineString"
        ? [feature.geometry.coordinates]
        : feature.geometry.coordinates;

    const allPoints = parts.flat();
    const first = allPoints[0];
    const last = allPoints[allPoints.length - 1];

    if (!first || !last) continue;

    if (!nodes[p.F_NODE]) {
      nodes[p.F_NODE] = [
        Number(first[0].toFixed(6)),
        Number(first[1].toFixed(6)),
      ];
    }

    if (!nodes[p.T_NODE]) {
      nodes[p.T_NODE] = [
        Number(last[0].toFixed(6)),
        Number(last[1].toFixed(6)),
      ];
    }

    edges.push({
      from: p.F_NODE,
      to: p.T_NODE,
      length,
      linkId: p.LINK_ID,
    });
  }

  console.log(`노드: ${Object.keys(nodes).length.toLocaleString()}개`);
  console.log(`엣지: ${edges.length.toLocaleString()}개`);

  fs.writeFileSync(
    OUTPUT_PATH,
    JSON.stringify({ nodes, edges }),
    "utf8"
  );

  console.log(`저장 위치: ${OUTPUT_PATH}`);
}

main();

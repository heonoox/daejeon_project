/**
 * 전통시장: 공식 전통시장·상점가 통계(daejeon_markets_official.geojson, 52곳 -
 * 점포수/종사자수/주소/기준연도, 이미 geocode_markets_kakao.py로 좌표까지
 * 있음)를 그대로 쓴다. 전에는 OSM 마켓(11개)을 기준 삼아 그중 100m 안에서
 * 매칭되는 것만 공식 통계를 "덧붙이는" 식이라, OSM에 안 잡힌 공식 목록 44곳이
 * 지도에서 통째로 빠지는 버그가 있었음 - 공식 목록이 이미 주소 기반으로
 * 좌표를 갖고 있으니 그게 기준이어야 함.
 *
 * 단, 농수산물/축산물도매시장처럼 OSM에는 있는데 공식 52곳 목록엔 없는
 * 곳(다른 범주라 빠진 듯)도 3곳 있어서, OSM 마켓 중 공식 목록 100m 안에
 * 매칭 안 되는 것만 추가로 덧붙인다(학교/행정기관과 달리 전통시장은 OSM도
 * 일부 보완 가치가 있음).
 *
 * 학교/행정기관은 전에 여기서 OSM 추정으로 뽑았었는데, 디지털트윈국토
 * 공식 데이터(C_UQ155)로 교체함(build_official_facilities.py) - 이
 * 파일에서는 뺌. 병원·약국·복지시설은 이미 별도 공식 출처로 있어서 안 건드림.
 *
 * OSM은 같은 시설을 Point/LineString/MultiPolygon 여러 지오메트리로 중복
 * 기록해놔서(건물 윤곽 + 점 등), 이름(또는 농수산물도매시장처럼 여러
 * 동 건물이 한 시설인 경우는 operator)으로 묶어서 하나씩만 남긴다.
 *
 * OSM 추출 범위가 대전시 경계보다 넓어서(세종/옥천/계룡 일부 포함 -
 * 버스정류장 비교 때도 같은 문제 확인함) 대전시 집계구(인구데이터, 대전만
 * 커버) 폴리곤 안에 들어오는 것만 남긴다.
 *
 * 공식 52곳 vs OSM 11곳 좌표를 대조해보니 같은 시장끼리는 0~43m, 다른
 * 시장끼리는 전부 600m+ 떨어져있어서 100m면 안전하게 교집합을 가를 수 있음.
 */

const fs = require("fs");
const path = require("path");
const { haversineMeters } = require("./lib_geo.cjs");

const ROOT_DIR = __dirname;
const MAP_PATH = path.join(ROOT_DIR, "public/data/daejeon_map.geojson");
const OA_PATH = path.join(ROOT_DIR, "public/data/population/daejeon_population_oa.geojson");
const OFFICIAL_MARKETS_PATH = path.join(ROOT_DIR, "public/data/facilities/raw/daejeon_markets_official.geojson");
const OUTPUT_DIR = path.join(ROOT_DIR, "public/data/facilities");
// OSM 시장 11곳 vs 공식 전통시장·상점가 52곳 좌표를 대조해보니 같은 시장끼리는
// 0~43m, 다른 시장끼리는 전부 600m+ 떨어져있어서(농수산물/축산물도매시장처럼
// 공식목록에 없는 3곳) 100m면 안전하게 교집합만 걸러낼 수 있음
const MARKET_MATCH_RADIUS_M = 100;

// OSM 시장 좌표와 가장 가까운 공식 시장을 찾아 MARKET_MATCH_RADIUS_M 안이면
// 그 통계(점포수·종사자수·연도)를 돌려줌 - 매칭 안 되면 null(교집합만 반영)
function findOfficialMarket(coords, officialFeatures) {
  const [lng, lat] = coords;
  let best = null;
  let bestDist = Infinity;
  for (const f of officialFeatures) {
    const [lng2, lat2] = f.geometry.coordinates;
    const d = haversineMeters(lat, lng, lat2, lng2);
    if (d < bestDist) {
      bestDist = d;
      best = f;
    }
  }
  return best && bestDist <= MARKET_MATCH_RADIUS_M ? best.properties : null;
}

function isMarket(p = {}) {
  if (p.amenity !== "marketplace") return false;
  const name = p.name || "";
  return !/의원|병원|약국/.test(name); // 다솜의원처럼 잘못 태깅된 것 제외
}

function centroidOf(geometry) {
  if (geometry.type === "Point") return geometry.coordinates;

  const rings =
    geometry.type === "LineString"
      ? [geometry.coordinates]
      : geometry.type === "Polygon"
        ? [geometry.coordinates[0]]
        : geometry.type === "MultiPolygon"
          ? geometry.coordinates.map((poly) => poly[0])
          : [];

  let sx = 0;
  let sy = 0;
  let n = 0;
  for (const ring of rings) {
    for (const [x, y] of ring) {
      sx += x;
      sy += y;
      n++;
    }
  }
  return n > 0 ? [sx / n, sy / n] : null;
}

// 그룹 키(이름 또는 operator)별로 하나만 남김 - Point 지오메트리가 있으면
// 그걸 우선 쓰고, 없으면 폴리곤/라인 중심점을 씀
function dedupe(features, keyFn) {
  const groups = new Map();
  for (const f of features) {
    const key = keyFn(f.properties || {});
    if (!key) continue;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(f);
  }

  const result = [];
  for (const [key, group] of groups) {
    const pointFeature = group.find((f) => f.geometry.type === "Point");
    const coords = pointFeature ? pointFeature.geometry.coordinates : centroidOf(group[0].geometry);
    if (!coords) continue;
    result.push({ name: key, coords, properties: group[0].properties });
  }
  return result;
}

// ray casting
function pointInRing(pt, ring) {
  const [x, y] = pt;
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i];
    const [xj, yj] = ring[j];
    const intersect = yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi;
    if (intersect) inside = !inside;
  }
  return inside;
}

function pointInPolygonFeature(pt, geometry) {
  const polys = geometry.type === "Polygon" ? [geometry.coordinates] : geometry.coordinates;
  for (const poly of polys) {
    if (pointInRing(pt, poly[0])) return true; // 구멍(내부 링)은 무시 - 집계구엔 없음
  }
  return false;
}

function buildDaejeonContainsCheck(oaData) {
  const entries = oaData.features.map((f) => {
    const coords = f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates;
    let minLng = Infinity;
    let maxLng = -Infinity;
    let minLat = Infinity;
    let maxLat = -Infinity;
    for (const poly of coords) {
      for (const [lng, lat] of poly[0]) {
        if (lng < minLng) minLng = lng;
        if (lng > maxLng) maxLng = lng;
        if (lat < minLat) minLat = lat;
        if (lat > maxLat) maxLat = lat;
      }
    }
    return { geometry: f.geometry, bbox: [minLng, minLat, maxLng, maxLat] };
  });

  return ([lng, lat]) => {
    for (const { geometry, bbox } of entries) {
      if (lng < bbox[0] || lng > bbox[2] || lat < bbox[1] || lat > bbox[3]) continue;
      if (pointInPolygonFeature([lng, lat], geometry)) return true;
    }
    return false;
  };
}

function main() {
  console.log("주요 생활시설(전통시장) 추출 시작");

  const mapData = JSON.parse(fs.readFileSync(MAP_PATH, "utf-8"));
  const oaData = JSON.parse(fs.readFileSync(OA_PATH, "utf-8"));
  const officialMarkets = JSON.parse(fs.readFileSync(OFFICIAL_MARKETS_PATH, "utf-8")).features;
  const isInDaejeon = buildDaejeonContainsCheck(oaData);

  const osmMarkets = dedupe(
    mapData.features.filter((f) => isMarket(f.properties || {})),
    (p) => p.operator || p.name
  ).filter((e) => isInDaejeon(e.coords));

  const osmOnly = osmMarkets.filter((e) => !findOfficialMarket(e.coords, officialMarkets));
  console.log(`공식 전통시장 목록: ${officialMarkets.length}개, OSM에만 있는 도매시장 등: ${osmOnly.length}개`);

  const features = [
    ...officialMarkets.map((f) => ({
      type: "Feature",
      geometry: f.geometry,
      properties: {
        name: f.properties.name.trim(),
        address: f.properties.address,
        stores: f.properties.stores,
        workers: f.properties.workers,
        year: f.properties.year,
        approx: f.properties.approx,
      },
    })),
    ...osmOnly.map((e) => ({
      type: "Feature",
      geometry: { type: "Point", coordinates: e.coords },
      properties: { name: e.name, operator: e.properties.operator || null },
    })),
  ];

  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  fs.writeFileSync(path.join(OUTPUT_DIR, "daejeon_markets.geojson"), JSON.stringify({ type: "FeatureCollection", features }));
  console.log(`전통시장 총 ${features.length}개 저장`);

  console.log(`저장: ${OUTPUT_DIR}`);
}

main();

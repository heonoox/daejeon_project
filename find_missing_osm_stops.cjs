
const fs = require("fs");
const path = require("path");

// ========================================
// 설정
// ========================================
//
// 공식 정류소 중 OSM에 가까운 버스정류장이 없는 것을 찾는다.
// 두 데이터셋에 공유 ID가 없어서 거리 기준으로 매칭한다.

const ROOT_DIR = __dirname;

const OSM_MAP_PATH = path.join(ROOT_DIR, "public", "data", "daejeon_map.geojson");
const OFFICIAL_STOPS_PATH = path.join(ROOT_DIR, "public", "data", "bus", "bus_stops.geojson");
const OUTPUT_PATH = path.join(ROOT_DIR, "public", "data", "bus", "missing_from_osm.geojson");

// shortcut: 30m 임계값은 경험적 추정치. OSM 쪽이 너무 성글면 오탐(실제로는
// OSM에 있는데 "없다"고 나옴) 늘어나니, 필요하면 조정할 것.
const THRESHOLD_METERS = 30;

// ========================================
// 거리 계산
// ========================================

function haversineMeters(lat1, lng1, lat2, lng2) {
  const R = 6371000;
  const toRad = (v) => (v * Math.PI) / 180;

  const dLat = toRad(lat2 - lat1);
  const dLng = toRad(lng2 - lng1);

  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;

  return 2 * R * Math.asin(Math.sqrt(a));
}

// OSM 버스 정류장 판별 - TransitMap.jsx의 shouldDisplayBusStops와 동일 기준
function isOsmBusStop(feature) {
  const p = feature.properties || {};

  return (
    feature.geometry?.type === "Point" &&
    (p.highway === "bus_stop" ||
      p.amenity === "bus_station" ||
      p.railway === "tram_stop" ||
      p.railway === "station" ||
      p.railway === "halt" ||
      p.public_transport === "platform")
  );
}

// ========================================
// 메인
// ========================================

function main() {
  console.log("OSM에 없는 공식 정류소 찾기 시작");

  const osmData = JSON.parse(fs.readFileSync(OSM_MAP_PATH, "utf8"));
  const officialData = JSON.parse(fs.readFileSync(OFFICIAL_STOPS_PATH, "utf8"));

  const osmPoints = osmData.features
    .filter(isOsmBusStop)
    .map((f) => ({ lng: f.geometry.coordinates[0], lat: f.geometry.coordinates[1] }));

  console.log(`OSM 버스정류장: ${osmPoints.length.toLocaleString()}개`);
  console.log(`공식 정류소: ${officialData.features.length.toLocaleString()}개`);

  const missing = [];

  for (const stop of officialData.features) {
    const [lng, lat] = stop.geometry.coordinates;

    let nearestDist = Infinity;

    for (const osmPoint of osmPoints) {
      const dist = haversineMeters(lat, lng, osmPoint.lat, osmPoint.lng);
      if (dist < nearestDist) nearestDist = dist;
      if (nearestDist <= THRESHOLD_METERS) break; // 더 볼 필요 없음
    }

    if (nearestDist > THRESHOLD_METERS) {
      missing.push({
        ...stop,
        properties: {
          ...stop.properties,
          nearestOsmDistanceM: Number.isFinite(nearestDist)
            ? Math.round(nearestDist)
            : null,
        },
      });
    }
  }

  console.log(
    `OSM에 ${THRESHOLD_METERS}m 이내 매칭이 없는 공식 정류소: ${missing.length.toLocaleString()}개`
  );

  fs.writeFileSync(
    OUTPUT_PATH,
    JSON.stringify(
      {
        type: "FeatureCollection",
        name: "daejeon_bus_stops_missing_from_osm",
        generatedAt: new Date().toISOString(),
        thresholdMeters: THRESHOLD_METERS,
        features: missing,
      },
      null,
      2
    ),
    "utf8"
  );

  console.log(`\n저장 위치: ${OUTPUT_PATH}`);

  console.log("\n샘플 20개 (정류소명 / 정류소ID / 가장 가까운 OSM과의 거리):");
  for (const f of missing.slice(0, 20)) {
    console.log(
      `- ${f.properties.name || "(이름 없음)"} / ${f.properties.stopId} / ${f.properties.nearestOsmDistanceM}m`
    );
  }
}

main();

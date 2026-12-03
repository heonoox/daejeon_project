import shapefile, json, pyproj

SHP = "/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/oa_boundary_check/bnd_oa_25_2025_2Q.shp"
OUT = "/home/user/daejeon_project/raw_population_2024/daejeon_oa_boundary.geojson"

transformer = pyproj.Transformer.from_crs("EPSG:5179", "EPSG:4326", always_xy=True)

def reproject_coords(coords):
    if isinstance(coords[0], (int, float)):
        x, y = coords
        lng, lat = transformer.transform(x, y)
        return [round(lng, 7), round(lat, 7)]
    return [reproject_coords(c) for c in coords]

sf = shapefile.Reader(SHP, encoding="euc-kr")
features = []
for sr in sf.iterShapeRecords():
    rec = sr.record.as_dict()
    geo = sr.shape.__geo_interface__
    features.append({
        "type": "Feature",
        "properties": {
            "TOT_OA_CD": rec["TOT_OA_CD"],
            "ADM_CD": rec["ADM_CD"],
            "BASE_DATE": rec["BASE_DATE"],
        },
        "geometry": {
            "type": geo["type"],
            "coordinates": reproject_coords(geo["coordinates"]),
        },
    })

out = {
    "type": "FeatureCollection",
    "name": "daejeon_oa_boundary",
    "note": "SGIS(통계청) 집계구(OA) 경계 원본. bnd_oa_25_2025_2Q.shp(2025년 2분기 기준, EPSG:5179) -> WGS84 변환.",
    "features": features,
}
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
print(f"features: {len(features)}  ->  {OUT}")

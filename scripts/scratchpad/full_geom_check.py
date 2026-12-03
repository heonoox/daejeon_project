import shapefile, json, pyproj

SHP = "/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/oa_boundary_check/bnd_oa_25_2025_2Q.shp"
CURRENT = "/home/user/daejeon_project/public/data/population/daejeon_population_oa.geojson"

transformer = pyproj.Transformer.from_crs("EPSG:5179", "EPSG:4326", always_xy=True)

def reproject_coords(coords):
    if isinstance(coords[0], (int, float)):
        x, y = coords
        lng, lat = transformer.transform(x, y)
        return [round(lng, 7), round(lat, 7)]
    return [reproject_coords(c) for c in coords]

sf = shapefile.Reader(SHP, encoding="euc-kr")
real_by_code = {}
for sr in sf.iterShapeRecords():
    code = sr.record.as_dict()["TOT_OA_CD"]
    geo = sr.shape.__geo_interface__  # {'type': 'Polygon'/'MultiPolygon', 'coordinates': [...]}
    reproj = reproject_coords(geo["coordinates"])
    real_by_code[code] = {"type": geo["type"], "coordinates": reproj}

current = json.load(open(CURRENT, encoding="utf-8"))
cur_by_code = {f["properties"]["oaCode"]: f["geometry"] for f in current["features"]}

def flatten_pts(coords):
    if isinstance(coords[0], (int, float)):
        return [tuple(coords)]
    out = []
    for c in coords:
        out.extend(flatten_pts(c))
    return out

exact = 0
close = 0
diffs = []
for code, real_geom in real_by_code.items():
    cur_geom = cur_by_code.get(code)
    if cur_geom is None:
        diffs.append((code, "MISSING_IN_CURRENT"))
        continue
    real_pts = sorted(flatten_pts(real_geom["coordinates"]))
    cur_pts = sorted(flatten_pts(cur_geom["coordinates"]))
    if len(real_pts) != len(cur_pts):
        diffs.append((code, f"POINT_COUNT real={len(real_pts)} cur={len(cur_pts)}"))
        continue
    max_d = max(((a[0]-b[0])**2+(a[1]-b[1])**2)**0.5 for a, b in zip(real_pts, cur_pts))
    if max_d < 1e-6:
        exact += 1
    elif max_d < 1e-4:
        close += 1
    else:
        diffs.append((code, f"max_point_diff_deg={max_d}"))

print(f"total: {len(real_by_code)}, exact(<1e-6 deg): {exact}, close(<1e-4 deg): {close}, problem: {len(diffs)}")
for d in diffs[:20]:
    print(" ", d)

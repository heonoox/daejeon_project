import shapefile, json, pyproj

SHP = "/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/oa_boundary_check/bnd_oa_25_2025_2Q.shp"
CURRENT = "/home/user/daejeon_project/public/data/population/daejeon_population_oa.geojson"

transformer = pyproj.Transformer.from_crs("EPSG:5179", "EPSG:4326", always_xy=True)

sf = shapefile.Reader(SHP, encoding="euc-kr")
real_by_code = {}
for sr in sf.iterShapeRecords():
    code = sr.record.as_dict()["TOT_OA_CD"]
    pts = sr.shape.points
    parts = list(sr.shape.parts) + [len(pts)]
    ring = [transformer.transform(x, y) for x, y in pts[parts[0]:parts[1]]]
    real_by_code[code] = ring

current = json.load(open(CURRENT, encoding="utf-8"))
cur_by_code = {}
for f in current["features"]:
    code = f["properties"]["oaCode"]
    geom = f["geometry"]
    if geom["type"] == "Polygon":
        ring = geom["coordinates"][0]
    else:  # MultiPolygon
        ring = geom["coordinates"][0][0]
    cur_by_code[code] = ring

def centroid(ring):
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    return sum(xs) / len(xs), sum(ys) / len(ys)

def bbox(ring):
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    return min(xs), min(ys), max(xs), max(ys)

max_centroid_diff = 0
max_bbox_diff = 0
worst_code = None
n_compared = 0
for code, real_ring in real_by_code.items():
    cur_ring = cur_by_code.get(code)
    if not cur_ring:
        continue
    n_compared += 1
    rc = centroid(real_ring)
    cc = centroid(cur_ring)
    d = ((rc[0]-cc[0])**2 + (rc[1]-cc[1])**2) ** 0.5
    if d > max_centroid_diff:
        max_centroid_diff = d
        worst_code = code
    rb = bbox(real_ring)
    cb = bbox(cur_ring)
    bd = max(abs(rb[i]-cb[i]) for i in range(4))
    max_bbox_diff = max(max_bbox_diff, bd)

print(f"compared {n_compared} polygons")
print(f"max centroid distance (degrees): {max_centroid_diff:.8f}  (~{max_centroid_diff*111000:.2f} m)  worst code={worst_code}")
print(f"max bbox coordinate diff (degrees): {max_bbox_diff:.8f}  (~{max_bbox_diff*111000:.2f} m)")

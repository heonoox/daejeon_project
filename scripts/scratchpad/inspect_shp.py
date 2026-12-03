import shapefile
import pyproj

SHP = "/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/oa_boundary_check/bnd_oa_25_2025_2Q.shp"

sf = shapefile.Reader(SHP, encoding="euc-kr")
print("fields:", [f[0] for f in sf.fields[1:]])
print("record count:", len(sf))

transformer = pyproj.Transformer.from_crs("EPSG:5179", "EPSG:4326", always_xy=True)

for i, sr in enumerate(sf.iterShapeRecords()):
    if i >= 3:
        break
    rec = sr.record.as_dict()
    shp = sr.shape
    x, y = shp.points[0]
    lng, lat = transformer.transform(x, y)
    print(rec, "-> sample point lng/lat:", round(lng, 5), round(lat, 5))

# check all records' code prefix
codes = set()
for sr in sf.iterShapeRecords():
    rec = sr.record.as_dict()
    for k, v in rec.items():
        if "CD" in k.upper() or "OA" in k.upper():
            codes.add((k, str(v)[:2]))
print("code field prefixes seen:", codes)

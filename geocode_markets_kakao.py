"""전통시장 현황 CSV 주소를 카카오 로컬 API로 정확한 좌표로 바꾼다.

지금 public/data/facilities/raw/daejeon_markets_official.geojson 좌표는 OSM 주소·시장
이름 매칭으로 추정한 값이라 52곳 중 28곳이 '대략' 위치다. .env에 KAKAO_REST_API_KEY를
넣고 이 스크립트를 돌리면 그 파일을 정확한 좌표로 덮어쓴다.

사용법: python geocode_markets_kakao.py
"""
import csv, io, json, os, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(ROOT, 'raw', '대전광역시_전통시장 현황_20220630.csv')
OUT = os.path.join(ROOT, 'public', 'data', 'facilities', 'raw', 'daejeon_markets_official.geojson')

key = None
env = os.path.join(ROOT, '.env')
if os.path.exists(env):
    for line in open(env, encoding='utf-8'):
        if line.startswith('KAKAO_REST_API_KEY='):
            key = line.split('=', 1)[1].strip()
if not key:
    sys.exit('.env에 KAKAO_REST_API_KEY가 없습니다.')

raw = open(CSV_PATH, 'rb').read()
try:
    text = raw.decode('cp949')
except UnicodeDecodeError:
    text = raw.decode('utf-8-sig')
rows = [r for r in list(csv.reader(io.StringIO(text)))[1:] if r and r[0].strip()]

old = {f['properties']['name']: f for f in json.load(open(OUT, encoding='utf-8'))['features']} if os.path.exists(OUT) else {}

def geocode(q):
    url = 'https://dapi.kakao.com/v2/local/search/address.json?query=' + urllib.parse.quote(q)
    req = urllib.request.Request(url, headers={'Authorization': f'KakaoAK {key}'})
    with urllib.request.urlopen(req, timeout=10) as res:
        docs = json.load(res).get('documents', [])
    return (float(docs[0]['x']), float(docs[0]['y'])) if docs else None

feats, fixed = [], 0
for r in rows:
    name, addr = r[0].strip(), r[1].strip()
    q = addr if addr.startswith('대전') else '대전광역시 ' + addr
    q = q.split(' 3층')[0].split(' 201호')[0]
    pt = None
    try:
        pt = geocode(q)
    except Exception as e:
        print('오류', name, e)
    time.sleep(0.1)
    if pt:
        fixed += 1
        props = {'name': name, 'address': addr, 'stores': int(r[2] or 0), 'workers': int(r[3] or 0),
                 'type': r[4], 'reg': r[5], 'year': r[6], 'geocode': '카카오 주소 검색', 'approx': False}
        feats.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [pt[0], pt[1]]}, 'properties': props})
    elif name in old:
        feats.append(old[name])
        print('못 찾음(기존 추정 좌표 유지):', name, addr)

json.dump({'type': 'FeatureCollection', 'name': 'daejeon_markets_official',
           'source': '대전광역시_전통시장 현황_20220630.csv, 좌표는 카카오 주소 검색', 'features': feats},
          open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
print(f'{len(rows)}곳 중 {fixed}곳 카카오로 정확한 좌표 확인')

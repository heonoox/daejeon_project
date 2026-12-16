"""차량등록정보(public/data/traffic/bus_registration.json)로 실제 등록 버스 대수 세기.
  한 줄 = (차량번호, 노선) 기록 41,403줄 → 차량번호 기준으로 중복 제거.
  대전 차량 1대가 평균 20개 넘는 노선에 기록돼 있어(회사 안에서 노선을 돌아가며 맡음) 노선별 대수로는 쓸 수 없다.
출력: ppt/bus_registration_count.json    실행: python3 ppt/bus_registration_count.py
"""
import json, os
from collections import Counter, defaultdict
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
d = json.load(open(os.path.join(ROOT, "public/data/traffic/bus_registration.json")))["records"]
routes = defaultdict(set); comp = defaultdict(set)
for r in d:
    routes[r["vehicleNumber"]].add(r["routeId"]); comp[r["vehicleNumber"]].add(r["companyCode"])
region = Counter("임시" if v.startswith("임") else v[:2] for v in routes)
dj = [v for v in routes if v.startswith("대전")]
dj_comp = Counter(min(comp[v]) for v in dj)
res = dict(기록줄수=len(d), 차량수_전체=len(routes), 번호판지역별=dict(region),
           대전_시내버스회사_13곳=sum(n for c, n in dj_comp.items() if c.startswith("1300100")),
           대전_마을버스=sum(n for c, n in dj_comp.items() if c.startswith("13051")),
           대전_기타=sum(n for c, n in dj_comp.items() if not c.startswith(("1300100", "13051"))),
           대전차량_노선수_중앙값=sorted(len(routes[v]) for v in dj)[len(dj) // 2],
           회사별_대전차량=dict(dj_comp.most_common()))
assert res["대전_시내버스회사_13곳"] + res["대전_마을버스"] + res["대전_기타"] == region["대전"]
json.dump(res, open(os.path.join(ROOT, "ppt/bus_registration_count.json"), "w"), ensure_ascii=False, indent=1)
print({k: v for k, v in res.items() if k != "회사별_대전차량"})

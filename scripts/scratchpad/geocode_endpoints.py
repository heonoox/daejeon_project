import sys, json, requests

api_key = sys.argv[1]
headers = {"Authorization": f"KakaoAK {api_key}"}

endpoints = [
    "서대전사거리", "진잠사거리", "대전역사거리", "유성사거리", "용문사거리", "도마사거리",
    "대전나들목", "태평오거리", "삼성사거리", "효동사거리", "중리사거리", "재뜰사거리",
    "충대정문오거리", "큰마을사거리", "연구단지사거리", "읍내네거리", "용계동", "만년교",
    "가수원사거리", "외삼사거리", "농수산물도매시장", "한남오거리", "당산교", "문평대교",
]

for q in endpoints:
    resp = requests.get("https://dapi.kakao.com/v2/local/search/keyword.json",
                         params={"query": f"대전 {q}"}, headers=headers, timeout=10)
    docs = resp.json().get("documents", [])
    if docs:
        d = docs[0]
        print(f"{q}\tOK\t{d['place_name']}\t{d['x']}\t{d['y']}")
    else:
        print(f"{q}\tFAIL")

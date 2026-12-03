import sys
import time
import json

import requests
from bs4 import BeautifulSoup

BASE = "https://www.djid.or.kr/welfare_facility/b_2/list.do"


def parse_page(html):
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for tr in soup.select("table.boardTypeCol tbody tr"):
        tds = tr.find_all("td")
        if len(tds) < 7:
            continue
        no = tds[0].get_text(strip=True)
        # seq is embedded in the first td's onclick="goView('1178');"
        onclick = tds[0].get("onclick", "")
        seq = onclick.split("'")[1] if "'" in onclick else None
        rows.append({
            "no": no,
            "seq": seq,
            "district": tds[1].get_text(strip=True),
            "facilityType": tds[2].get_text(strip=True),
            "name": tds[3].get_text(strip=True),
            "phone": tds[4].get_text(strip=True),
            "address": tds[5].get_text(strip=True),
            "amenities": tds[6].get_text(strip=True),
        })
    return rows


def main():
    session = requests.Session()
    all_rows = []

    first = session.get(BASE, timeout=20)
    first.raise_for_status()
    soup = BeautifulSoup(first.text, "html.parser")
    total_text = soup.select_one(".textRight").get_text()
    print("총건수 표시:", total_text)

    all_rows.extend(parse_page(first.text))

    page = 2
    while True:
        resp = session.get(BASE, params={"page": page, "pagelistno": 1, "gubun": "facility"}, timeout=20)
        resp.raise_for_status()
        rows = parse_page(resp.text)
        if not rows:
            break
        all_rows.extend(rows)
        print(f"page {page}: {len(rows)}행, 누적 {len(all_rows)}")
        page += 1
        time.sleep(0.3)
        if page > 100:
            break

    print("총 수집:", len(all_rows))
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(all_rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()

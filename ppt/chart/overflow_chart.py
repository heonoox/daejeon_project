"""5장 그래프(예쁜 판): HTML로 그리고 Playwright로 PNG 저장.
입력: ppt/overflow_plan_result.json  출력: ppt/chart/그래프_5장.html, ppt/그래프_5장_넘침.png (1920x1080)
실행: python3 ppt/chart/overflow_chart.py && node ppt/chart/shot.cjs
"""
import json, os
D = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(D, "../..")
o = json.load(open(os.path.join(ROOT, "ppt/overflow_plan_result.json")))
K = ["지금_다음버스만", "감차_다음버스만", "감차_근처노선"]
v = lambda no, k: o[no]["결과"][k]["못탄_횟수"]
tot = [round(sum(v(n, k) for n in o)) for k in K]
seg = {no: [round(v(no, k)) for k in K] for no in ("605", "706")}
assert tot == [37, 638, 139] and all(round(v(n, k)) == 0 for n in ("201", "106") for k in K)
pas = round(sum(o[n]["결과"]["감차_근처노선"]["승객"] for n in o))
H = 520 / max(tot)   # px per 명
labs = ["지금", "줄인 뒤<br><b>다음 버스만</b> 기다리면", "줄인 뒤<br><b>근처 노선까지</b> 타면"]
cols = ""
for i in range(3):
    a, b = seg["605"][i], seg["706"][i]
    big = " hero" if i == 2 else ""
    inner = lambda n, cls: f'<div class="seg {cls}" style="height:{max(n * H, 3):.0f}px">{f"<span>{n}</span>" if n * H > 46 else ""}</div>'
    cols += f'''<div class="col{big}"><div class="total">{tot[i]:,}<small>명</small></div>
<div class="bar">{inner(b, "c706")}{inner(a, "c605")}</div><div class="lab">{labs[i]}</div></div>'''
drop = round(100 * (1 - tot[2] / tot[1]))
html = f'''<!doctype html><html lang="ko"><meta charset="utf-8"><style>
@font-face{{font-family:P;src:url(fonts/Pretendard-Regular.woff2);font-weight:400}}
@font-face{{font-family:P;src:url(fonts/Pretendard-SemiBold.woff2);font-weight:600}}
@font-face{{font-family:P;src:url(fonts/Pretendard-Bold.woff2);font-weight:700}}
@font-face{{font-family:P;src:url(fonts/Pretendard-ExtraBold.woff2);font-weight:800}}
*{{margin:0;box-sizing:border-box}}
body{{width:1920px;height:1080px;background:#fff;font-family:P;color:#1d1d1f;padding:72px 110px 60px;position:relative}}
.pill{{display:inline-block;background:#1d1d1f;color:#fff;font-weight:700;font-size:26px;padding:10px 26px;border-radius:999px}}
h1{{font-size:54px;font-weight:800;margin:22px 0 6px;letter-spacing:-1px}}
h1 em{{font-style:normal;color:#e5432d}}
.sub{{font-size:24px;color:#6e6e73}}
.legend{{position:absolute;right:110px;top:84px;display:flex;gap:34px;font-size:24px;font-weight:600}}
.legend i{{display:inline-block;width:22px;height:22px;border-radius:6px;margin-right:10px;vertical-align:-3px}}
.legend small{{color:#6e6e73;font-weight:400}}
.plot{{position:absolute;left:110px;right:110px;bottom:190px;height:660px;display:flex;justify-content:space-around;align-items:flex-end;border-bottom:3px solid #d2d2d7}}
.col{{width:300px;display:flex;flex-direction:column;align-items:center;position:relative}}
.total{{font-size:52px;font-weight:800;margin-bottom:14px;letter-spacing:-1px}}
.total small{{font-size:28px;font-weight:700;margin-left:2px}}
.hero .total{{font-size:84px;color:#e5432d}} .hero .total small{{font-size:40px}}
.bar{{width:220px;display:flex;flex-direction:column;gap:3px}}
.seg{{display:flex;align-items:center;justify-content:center;color:#fff;font-weight:700;font-size:28px}}
.bar .seg:first-child{{border-radius:14px 14px 0 0}} .bar .seg:last-child{{border-radius:0 0 3px 3px}}
.c605{{background:#2a6bb5}} .c706{{background:#e5432d}}
.lab{{position:absolute;top:100%;margin-top:22px;text-align:center;font-size:27px;line-height:1.35;color:#3a3a3c;white-space:nowrap}}
.lab b{{font-weight:700;color:#1d1d1f}}
.arrow{{position:absolute;left:1180px;top:440px;width:250px;text-align:center}}
.arrow .chip{{display:inline-block;background:#fdecea;color:#c9301c;font-weight:800;font-size:40px;padding:10px 26px;border-radius:999px}}
.arrow svg{{display:block;margin:8px auto 0}}
.note{{position:absolute;left:110px;bottom:40px;font-size:22px;color:#6e6e73}}
.note b{{color:#1d1d1f;font-weight:700}}
</style><body>
<span class="pill">줄인 뒤 못 타는 사람 · 05~12시</span>
<h1>근처 노선을 타면 <em>{tot[1]:,}명 → {tot[2]:,}명</em></h1>
<div class="sub">네 노선 오전 승객 {pas:,}명 중 {100 * tot[2] / pas:.1f}% · 트램으로 옮겨 타는 사람 0명으로 계산</div>
<div class="legend"><span><i class="c605"></i>605번 <small>11→13분</small></span><span><i class="c706"></i>706번 <small>15→17분</small></span></div>
<div class="plot">{cols}</div>
<div class="arrow"><span class="chip">−{drop}%</span><svg width="200" height="40" viewBox="0 0 200 40"><path d="M10 20 H180" stroke="#e5432d" stroke-width="5" stroke-linecap="round"/><path d="M168 8 L186 20 L168 32" fill="none" stroke="#e5432d" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg></div>
<div class="note"><b>201번(8→9분)·106번(11→13분)은 세 경우 모두 0명</b> · 정원 57명, 노인 0.7 m/s, 근처 200 m 정류장의 비슷한 노선 → 다음 버스 순 · 정원 때문에 남겨진 횟수 누적</div>
</body></html>'''
open(os.path.join(D, "그래프_5장.html"), "w").write(html)
print(tot, drop)

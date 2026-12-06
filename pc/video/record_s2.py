# ② 출근 피크(08:30~08:40) SUMO 화면을 1초마다 찍어 30초 영상으로: 석교·산성 지선(파랑·초록), 다른 버스(주황), 트램(빨강), 지하철(보라), 승용차(회색)
# 저장본은 클라우드 ② 실행(s2c_1)의 08:30 저장본. 승객은 넣지 않음(화면용), 재탐색·버스 구하기 없이 10분만 돌림
import os, sys, glob, subprocess
R = sys.argv[1]; GUI = sys.argv[2]; V = R + r'\pc\video'; F = V + r'\frames'
os.makedirs(F, exist_ok=True)
for f in glob.glob(F + r'\*.png'): os.remove(f)
import traci
cmd = [GUI, '-n', 'net.xml.gz', '-r', V + r'\schedule_s2.rou.xml,cars_69low_24h.rou.xml.gz',
       '--additional-files', 'bus_stops_v5.add.xml,rail_vtypes_s1.add.xml,rail_stops.add.xml,tls_inc.add.xml,tls_fix.add.xml,tls_joined.add.xml,tls_back.add.xml,tls_opp.add.xml,tls_real.add.xml,buslane_safe.add.xml,' + V + r'\video_polys.add.xml',
       '--load-state', V + r'\st_s2_30600.xml.gz', '--begin', '0', '--end', '31300', '--time-to-teleport', '1800', '--ignore-route-errors', 'true',
       '--no-warnings', 'true', '--window-size', '1600,900', '--window-pos', '0,0', '--start', 'true', '--quit-on-end', 'true', '--delay', '0',
       '--gui-settings-file', V + r'\view.xml', '--seed', '802']
traci.start(cmd)
v = traci.gui.DEFAULT_VIEW
traci.gui.setSchema(v, 'vid'); traci.gui.setOffset(v, 21418, 22290); traci.gui.setZoom(v, 780)
COL = [('feeder_seokgyo', (40, 110, 255, 255)), ('feeder_sanseong', (0, 170, 70, 255)), ('bus_', (255, 140, 0, 255)),
       ('rail_tram', (220, 30, 30, 255)), ('rail_subway', (130, 60, 180, 255))]
done = set(); N = 600
for i in range(N):
    for veh in traci.vehicle.getIDList():
        if veh in done: continue
        done.add(veh)
        c = next((c for p, c in COL if veh.startswith(p)), (185, 185, 185, 140))
        traci.vehicle.setColor(veh, c)
    traci.gui.screenshot(v, F + r'\f_%04d.png' % i)
    traci.simulationStep()
    if i % 60 == 0: print('frame', i, traci.simulation.getTime(), flush=True)
traci.close()
# 영상: 범례·시각을 넣어 20 fps(30초)
from PIL import Image, ImageDraw, ImageFont
import imageio.v2 as imageio
font = ImageFont.truetype(r'C:\Windows\Fonts\malgunbd.ttf', 26); small = ImageFont.truetype(r'C:\Windows\Fonts\malgun.ttf', 22)
leg = [((40, 110, 255), '석교동 지선'), ((0, 170, 70), '산성동 지선'), ((255, 140, 0), '시내버스'), ((220, 30, 30), '트램 2호선'), ((130, 60, 180), '지하철 1호선'), ((150, 150, 150), '승용차')]
os.makedirs(R + r'\pc\results\video', exist_ok=True)
out = R + r'\pc\results\video\SUMO_2_출근_0830.mp4'
w = imageio.get_writer(out, fps=20, codec='libx264', quality=7, macro_block_size=8)
for i in range(N):
    p = F + r'\f_%04d.png' % i
    if not os.path.exists(p): continue
    im = Image.open(p).convert('RGB'); d = ImageDraw.Draw(im)
    t = 30600 + i; d.rectangle([10, 10, 470, 60 + 32 * len(leg)], fill=(255, 255, 255), outline=(120, 120, 120))
    d.text((24, 16), 'SUMO ② 지선 + 감차   %02d:%02d:%02d' % (t // 3600, t % 3600 // 60, t % 60), font=font, fill=(0, 0, 0))
    for k, (c, s) in enumerate(leg):
        y = 58 + 32 * k; d.rectangle([24, y + 6, 64, y + 18], fill=c); d.text((76, y), s, font=small, fill=(0, 0, 0))
    w.append_data(__import__('numpy').asarray(im))
w.close()
print('영상', out, os.path.getsize(out))

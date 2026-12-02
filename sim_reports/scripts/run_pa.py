# 신호만 바꾼 시험: 07:00 저장 상태에서 시작해 대상 신호를 pa 프로그램으로 바꾼 뒤 10:00까지 돌림
# 사용: run_pa.py 출력이름 pa.add.xml [끝초=36000]
import traci, sys, re, os
B = '/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build/sim/final/'
TAG, PA = sys.argv[1], os.path.abspath(sys.argv[2]); END = int(sys.argv[3]) if len(sys.argv) > 3 else 36000
ids = re.findall(r'<tlLogic id="([^"]+)"', open(PA).read())
cfg = open(B + 'micro43.sumocfg').read()
add = re.search(r'<additional-files value="([^"]+)"', cfg).group(1)
os.makedirs(B + TAG, exist_ok=True); os.chdir(B)  # 로그는 실행 폴더, 결과 파일은 설정 폴더 기준이라 둘을 같게 맞춤
traci.start(['sumo', '-c', B + 'micro43.sumocfg', '--load-state', B + 'state/seg43_0_s43_25200.00.xml.gz',
             '--end', str(END), '--output-prefix', TAG + '/', '--log', 'micro.log', '--save-state.times', '28800,32400', '--save-state.files', 'st_0800.xml.gz,st_0900.xml.gz'])  # 출력 파일은 설정 파일 폴더 기준 상대경로, output-prefix가 앞에 붙음
# 저장 상태와 새 신호 파일을 같이 불러오면 SUMO가 비정상 종료되어, 실행 중에 프로그램을 끼워 넣음(고정 시간 신호)
from traci._trafficlight import Logic, Phase
for m in re.finditer(r'<tlLogic id="([^"]+)"[^>]*>(.*?)</tlLogic>', open(PA).read(), re.S):
    ph = [Phase(float(d), st) for d, st in re.findall(r'duration="(\d+)"[^>]*?state="([^"]+)"', m.group(2))]
    traci.trafficlight.setProgramLogic(m.group(1), Logic('pa', 0, 0, ph))
    traci.trafficlight.setProgram(m.group(1), 'pa')
print('pa 적용 신호', len(ids), flush=True)
while traci.simulation.getTime() < END:
    traci.simulationStep()
    tm = traci.simulation.getTime()
    if tm % 900 == 0: print(f'{int(tm//3600):02d}:{int(tm%3600//60):02d} 도로위 {traci.vehicle.getIDCount()}', flush=True)
traci.close()

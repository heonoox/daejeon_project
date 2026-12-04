#!/bin/bash
# 시나리오 ① 24시간 (12/4): 승용차 69만 + 실제 신호(UTIC) + 안전판 버스전용차로 + 승용차는 3분 갇히면 TraCI로 뺌, 순간이동은 30분(버스가 정체 속에서 기다리게)
#  + 승객 v4p(비슷한 버스 노선 함께 탐, 노약자 시간대 실측 반영, 경로선택 모델) + 정원(트램 305, 지하철 474, 버스 57) + VDS 링크 기록
# 사용: run_s1_24_v2.sh <출력폴더> [이어 돌릴 state]   (setsid로 띄워 백그라운드 시간 제한과 분리)
cd "$(dirname "$0")"
OUT=$1; ST=${2:-}
mkdir -p "$OUT"
RT=$(grep -o 'route-files value="[^"]*"' micro45.sumocfg | cut -d'"' -f2 | sed 's|schedule_weekday_day.rou.xml|schedule_weekday_day_norr_cap57.rou.xml|; s|cars_46cap_vt_24h.rou.xml.gz|cars_69low_24h.rou.xml.gz|')
ADD=$(grep -o 'additional-files value="[^"]*"' micro45.sumocfg | cut -d'"' -f2)
ADD=${ADD/rail_vtypes.add.xml/rail_vtypes_s1.add.xml}
echo "start $(date -u +%T) state=${ST:-없음}" >> "$OUT/run.out"
exec python3 /home/user/daejeon_project/sim_reports/scripts/replan_traci.py "$OUT" ${WAIT:-1800} -- -c micro45.sumocfg --route-files "$RT,../persons_s1_eldmodel_v5t.rou.xml" \
  --additional-files "$ADD,../v45/tls_opp.add.xml,../v45/tls_real.add.xml,../v45/buslane.add.xml,../v45/edgedata_vdslink_cloud.add.xml" \
  --pedestrian.model nonInteracting ${ST:+--load-state "$ST"} --end 90000 --output-prefix "$OUT/" --log micro.log \
  --time-to-teleport ${TTT:-1800} --time-to-teleport.ride 3600 --collision.action warn \
  --summary-output summary.xml --tripinfo-output tripinfo.xml --tripinfo-output.write-unfinished true \
  --person-summary-output person_summary.xml --stop-output stops.xml --statistic-output stats.xml \
  --save-state.period 1800 --save-state.period.keep 6 --save-state.prefix st \
  --device.rerouting.probability 0.5 --device.rerouting.period 300 --device.rerouting.adaptation-steps 18 --device.rerouting.threads 3 ${EXTRA:-} >> "$OUT/run.out" 2>&1

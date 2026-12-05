#!/bin/bash
# ② 24시간 클라우드 실행 — PC ① 9번째 판(pc/jobs/26_s1_pc9.ps1)과 같은 옵션·같은 멈춤 처리
#  바뀐 것: 시간표 schedule_s2(감차 4개 노선 + 지선 2개), 승객 persons_s2v_v5t(② 시간표로 노약자 경로 + 추가 노약자), 04:00 저장본 st_s2_0400(감차 노선 차 358대를 뺀 ① 저장본)
#  재탐색 정류장 시각 stop_offsets_s2.json(①값 + 지선)
#  멈춤: 시뮬레이션 시각이 10분 동안 그대로면 끄고 마지막 저장본에서 시드+1로 이어 돌림(최대 10번), 직전 10분 재탐색 승객은 재탐색에서 뺌
# 사용: setsid nohup run_s2_cloud.sh > /dev/null 2>&1 &
S=/tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad
R=$S/runs2; mkdir -p $R; LOG=$R/status.txt
cd $S/pcq/sumo || exit 1
export SCHED=$S/s2/schedule_s2.rou.xml OFFS=$S/s2/stop_offsets_s2.json FOOT=$S/pcq/sumo/foot_paths.json SUMO_BIN=sumo NOWALK=1 PYTHONIOENCODING=utf-8
SKIP=pb314221; ST=$S/s2/st_s2_0400.xml.gz; seed=801
ADD=bus_stops_v5.add.xml,rail_vtypes_s1.add.xml,rail_stops.add.xml,tls_inc.add.xml,tls_fix.add.xml,tls_joined.add.xml,tls_back.add.xml,edgedata.add.xml,tls_opp.add.xml,tls_real.add.xml,buslane_safe.add.xml,edgedata_vdslink.add.xml
log() { echo "$(TZ=Asia/Seoul date '+%m-%d %H:%M:%S') $*" >> $LOG; }
for k in $(seq 0 10); do
  O=$R/s2c_$k; mkdir -p $O; export SKIP
  log "실행 $k state=$ST seed=$seed"
  python3 /home/user/daejeon_project/sim_reports/scripts/replan_traci.py $O 1800 -- -n net.xml.gz \
    --route-files $SCHED,$S/sumo_build/sim/final/cars_69low_24h.rou.xml.gz,$S/s2/persons_s2v_v5t.rou.xml \
    --additional-files $ADD --begin 0 --end 90000 --load-state $ST --seed $seed --output-prefix $O/ --log micro.log --no-step-log true \
    --time-to-teleport 1800 --time-to-teleport.ride -1 --ignore-junction-blocker 20 --time-to-impatience 30 --ignore-route-errors true \
    --collision.action warn --pedestrian.model nonInteracting \
    --summary-output summary.xml --tripinfo-output tripinfo.xml.gz --tripinfo-output.write-unfinished true \
    --person-summary-output person_summary.xml.gz --stop-output stops.xml.gz --statistic-output stats.xml \
    --save-state.period 1800 --save-state.period.keep 6 --save-state.prefix st \
    --device.rerouting.probability 0.5 --device.rerouting.period 300 --device.rerouting.adaptation-steps 18 --device.rerouting.threads 3 \
    > $O/run.out 2> $O/run.err &
  PID=$!; lastT=-1; lastC=$(date +%s); hung=0
  while kill -0 $PID 2>/dev/null; do
    sleep 60
    tt=$(tail -c 2000 $O/summary.xml 2>/dev/null | grep -oP 'time="\K\d+' | tail -1); tt=${tt:--1}
    echo "$(TZ=Asia/Seoul date '+%H:%M') t=$tt mem=$(free -m | awk '/Mem/{print $3}')MB disk=$(df -m / | awk 'NR==2{print $4}')MB" > $R/now.txt
    if [ "$tt" != "$lastT" ]; then lastT=$tt; lastC=$(date +%s)
    elif [ $(( $(date +%s) - lastC )) -ge 600 ] && [ "$tt" -gt 0 ]; then
      log "실행 $k 시뮬레이션 시간 $tt 에서 10분째 멈춤 -> 끄고 다시"; hung=1; pkill -9 -P $PID; kill -9 $PID; pkill -9 -f "output-prefix $O/"; break
    fi
  done
  sleep 5
  t=$(tail -c 3000 $O/summary.xml 2>/dev/null | grep -oP 'time="\K\d+' | tail -1); t=${t:-0}
  log "실행 $k 끝 t=$t 멈춤=$hung $(tail -2 $O/run.err | tr '\n' ' ' | cut -c1-200)"
  if [ $t -ge 89900 ]; then log "완료"; break; fi
  rows=$(awk -F, -v t=$t 'NR>1 && $1>=t-600 {print $2}' $O/replan.csv 2>/dev/null | tr '\n' ',')
  SKIP=$(echo "$SKIP,$rows" | tr ',' '\n' | grep -v '^$' | sort -u | paste -sd,)
  last=$(ls $O 2>/dev/null | grep '^st_.*xml.gz$' | sort -t_ -k2 -n | tail -1)
  [ -n "$last" ] && ST=$O/$last
  seed=$((seed+1))
done

#!/bin/bash
# ② 43번(일반 승객 지선+트램) 18:00~25:00 클라우드 이어 돌리기(12/7 22:40, 사용자 지시 "18시부터"). PC 50번은 재주입 승객이 실리지 않았고(출발이 첫 경로 읽기 전) 19:02에 죽음
#  차 상태: PC 43번 실행 2의 18:00 저장본(st_64800, 53번으로 받음). 승객: 18:03:20(65000초)에 실행 안이던 50,562명 + 보충 322명(lost18.rou.xml, 출발 65000)
#  이중으로 안 실리게 원래 승객 파일에서 그 50,562명을 뺀 파일(persons_s2g2_minus18)을 씀. 같은 옵션·멈춤 처리. 결과는 runs2g18/
#  (12/7 23:40 다시: 첫 판이 18:23에 SUMO가 꺼짐 → 다시 넣은 승객이 차 번호 대신 같은 노선 아무 차나 타게, 재시작 때도 다시 넣은 승객 파일 포함(뒤 저장본에서는 출발이 지나 SUMO가 버림), 시드 805)
#  (12/8 00:25 다시: 앞 두 판 모두 18:23에 메모리 13.8 GB로 클라우드가 SUMO를 강제 종료(OOM) → 경로 계산 스레드 3→1로 메모리 줄임)
S=/tmp/claude-0/s/342109617645/scratchpad; P=$S/pcq
R=$S/runs2g18c; mkdir -p $R; LOG=$R/status.txt
cd $P/sumo || exit 1
export SCHED=$P/pc/video/schedule_s2.rou.xml OFFS=$P/pc/s2/stop_offsets_s2.json FOOT=$P/sumo/foot_paths.json SUMO_BIN=sumo NOWALK=1 PYTHONIOENCODING=utf-8
SKIP=pb314221; ST=$S/r18c/st_64800.00.xml.gz; seed=805; END=90000; LOST=$S/r18c/lost18_line.rou.xml
ADD=bus_stops_v5.add.xml,rail_vtypes_s1.add.xml,rail_stops.add.xml,tls_inc.add.xml,tls_fix.add.xml,tls_joined.add.xml,tls_back.add.xml,edgedata.add.xml,tls_opp.add.xml,tls_real.add.xml,buslane_safe.add.xml,edgedata_vdslink.add.xml
log() { echo "$(TZ=Asia/Seoul date '+%m-%d %H:%M:%S') $*" >> $LOG; }
for k in $(seq 0 10); do
  O=$R/s2g_$k; mkdir -p $O; export SKIP
  log "실행 $k state=$ST seed=$seed"
  python3 $P/pc/replan_traci.py $O 1800 -- -n net.xml.gz \
    --route-files $SCHED,cars_69low_24h.rou.xml.gz,$S/r18c/persons_s2g2_minus18.rou.xml.gz,$LOST \
    --additional-files $ADD --begin 0 --end $END --load-state $ST --seed $seed --output-prefix $O/ --log micro.log --no-step-log true \
    --time-to-teleport 1800 --time-to-teleport.ride -1 --ignore-junction-blocker 20 --time-to-impatience 30 --ignore-route-errors true \
    --collision.action warn --pedestrian.model nonInteracting \
    --summary-output summary.xml --tripinfo-output tripinfo.xml.gz --tripinfo-output.write-unfinished true \
    --person-summary-output person_summary.xml --stop-output stops.xml.gz --statistic-output stats.xml \
    --save-state.period 1800 --save-state.period.keep 6 --save-state.prefix st \
    --device.rerouting.probability 0.5 --device.rerouting.period 300 --device.rerouting.adaptation-steps 18 --device.rerouting.threads 1 \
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
  if [ $t -ge $((END-100)) ]; then log "완료"; break; fi
  rows=$(awk -F, -v t=$t 'NR>1 && $1>=t-600 {print $2}' $O/replan.csv 2>/dev/null | tr '\n' ',')
  SKIP=$(echo "$SKIP,$rows" | tr ',' '\n' | grep -v '^$' | sort -u | paste -sd,)
  last=$(ls $O 2>/dev/null | grep '^st_.*xml.gz$' | sort -t_ -k2 -n | tail -1)
  [ -n "$last" ] && ST=$O/$last
  seed=$((seed+1))
done

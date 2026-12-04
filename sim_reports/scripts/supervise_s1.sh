#!/bin/bash
# ① 실행 감시·자동 이어 돌리기: SUMO가 끝(90000초) 전에 죽으면, 죽기 직전 10분 안에 재탐색한 승객을 SKIP에 더하고
# 그 실행의 마지막 저장본에서 새 폴더로 이어 돌림(최대 8번). 재탐색으로 바꾼 승객 계획이 SUMO를 죽인 적이 있어서(12/4 06:09).
# 사용: supervise_s1.sh <지금 돌고 있는 폴더> <SKIP 목록>   (final 폴더에서)
cd "$(dirname "$0")"
cur=$1; SKIP=$2; n=0
while true; do
  while pgrep -f "output-prefix $cur/" >/dev/null; do sleep 30; done
  t=$(tail -c 400 "$cur/summary.xml" | grep -oP 'time="\K\d+' | tail -1)
  echo "$(date -u +%T) $cur 끝 t=$t" >> supervise.log
  [ "${t:-0}" -ge 89900 ] && { echo "완료" >> supervise.log; exit 0; }
  n=$((n+1)); [ $n -gt 8 ] && { echo "재시작 8번 넘음, 멈춤" >> supervise.log; exit 1; }
  add=$(awk -F, -v T="$t" 'NR>1 && $1>=T-600 {print $2}' "$cur/replan.csv" | sort -u | paste -sd,)
  SKIP=$(echo "$SKIP,$add" | tr ',' '\n' | grep -v '^$' | sort -u | paste -sd,)
  st=$(ls "$cur"/st_*.xml.gz | sed 's/.*st_//; s/\.00\.xml\.gz//' | sort -n | tail -1)
  nxt="${cur%%_r*}_r$n"
  echo "$(date -u +%T) 이어 돌림: $cur/st_$st -> $nxt, SKIP=$SKIP" >> supervise.log
  SKIP=$SKIP setsid nohup ./run_s1_24_traci.sh "$nxt" "$cur/st_$st.00.xml.gz" > /dev/null 2>&1 < /dev/null &
  sleep 60; cur=$nxt
done

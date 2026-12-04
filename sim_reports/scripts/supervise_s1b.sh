#!/bin/bash
# ① 실행 감시·자동 이어 돌리기 (b): supervise_s1.sh + 멈춤 감시. SUMO가 끝(90000초) 전에 죽거나,
# 시뮬레이션 시간이 15분 넘게 안 넘어가면(무한 반복: 12/5 PC에서 대전역 트램 '연결 없음' 경고 반복) 끄고,
# 죽기 직전 10분 안에 재탐색한 승객을 SKIP에 더해 마지막 저장본에서 난수 시드를 바꿔 이어 돌림(최대 8번).
# 사용: supervise_s1b.sh <지금 돌고 있는 폴더> <SKIP 목록>   (final 폴더에서)
cd "$(dirname "$0")"
cur=$1; SKIP=$2; n=0
while true; do
  lt=-1; lc=$(date +%s)
  while pgrep -f "output-prefix $cur/" >/dev/null; do
    sleep 60
    tt=$(tail -c 400 "$cur/summary.xml" | grep -oP 'time="\K\d+' | tail -1)
    if [ "$tt" != "$lt" ]; then lt=$tt; lc=$(date +%s)
    elif [ $(( $(date +%s) - lc )) -ge 900 ]; then
      echo "$(date -u +%T) $cur t=$tt 에서 15분째 멈춤 -> 끔" >> supervise.log
      pkill -f "replan_traci.py $cur "; sleep 5; pkill -9 -f "output-prefix $cur/"; sleep 5
    fi
  done
  t=$(tail -c 400 "$cur/summary.xml" | grep -oP 'time="\K\d+' | tail -1)
  echo "$(date -u +%T) $cur 끝 t=$t" >> supervise.log
  [ "${t:-0}" -ge 89900 ] && { echo "완료" >> supervise.log; exit 0; }
  n=$((n+1)); [ $n -gt 8 ] && { echo "재시작 8번 넘음, 멈춤" >> supervise.log; exit 1; }
  add=$(awk -F, -v T="$t" 'NR>1 && $1>=T-600 {print $2}' "$cur/replan.csv" | sort -u | paste -sd,)
  SKIP=$(echo "$SKIP,$add" | tr ',' '\n' | grep -v '^$' | sort -u | paste -sd,)
  st=$(ls "$cur"/st_*.xml.gz | sed 's/.*st_//; s/\.00\.xml\.gz//' | sort -n | tail -1)
  nxt="${cur%%_r*}_r$n"
  echo "$(date -u +%T) 이어 돌림: $cur/st_$st -> $nxt, seed=$((200+n)), SKIP=$SKIP" >> supervise.log
  SKIP=$SKIP EXTRA="--seed $((200+n))" setsid nohup ./run_s1_24_traci.sh "$nxt" "$cur/st_$st.00.xml.gz" > /dev/null 2>&1 < /dev/null &
  sleep 60; cur=$nxt
done

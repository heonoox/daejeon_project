#!/bin/bash
# 30분마다 시간대별 기록 문서(sim_reports/sumo_2/시간대별_기록_s2.md)를 다시 만들어 올림: ①(끝난 결과), 클라우드 ② 04~15시, PC ② 00시부터(40번 중간 기록)
S=/tmp/claude-0/s/342109617645/scratchpad; P=$S/pcq; G=/home/user/daejeon_project; DOC=$G/sim_reports/sumo_2/시간대별_기록_s2.md
while true; do
  (cd $P && git pull -q --rebase origin sumo-pc-files 2>/dev/null)
  C=$(ls -d $S/runs2c/s2c_* 2>/dev/null | sort -V | awk 'NR==1{print $0":0"; next}{print}' | paste -sd,)
  L=$(ls -d $P/pc/results/s2day_live/s2day_* 2>/dev/null | sort -V | paste -sd,)
  { echo "# SUMO 시간대별 기록 (평균 없이 시마다) — 갱신 $(TZ=Asia/Seoul date '+%m-%d %H:%M')"; echo;
    echo "- 정각 값: 차량(도로 위), 정체, 순간이동누적, 걷기·대기·탑승중(승객). 그 1시간 합: 탑승(정류장 기록 loaded), 만차운행(57명 찬 시각 기준), 재탐색, 뺀승객(40분 대기), 뺀승용차(3분 갇힘), 버스구하기"
    echo "- 실행 중인 결과는 기록이 쓰이는 중이라 마지막 시간 줄은 덜 찬 값"; echo
    cat $S/h1.md; echo
    [ -n "$C" ] && nice -n 15 python3 $G/sim_reports/scripts/hourly_log.py "② 클라우드 04~15시 (실행 중)" $C; echo
    [ -n "$L" ] && nice -n 15 python3 $G/sim_reports/scripts/hourly_log.py "② PC 00시부터 (40번, 실행 중)" $L; true; } > $DOC.tmp 2>&1 && mv $DOC.tmp $DOC
  cd $G && git add $DOC && git commit -qm "시간대별 기록 갱신 $(TZ=Asia/Seoul date +%H:%M)" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" && git push -q origin claude/optimistic-euler-gia3ob 2>/dev/null
  sleep 1800
done

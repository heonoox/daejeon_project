#!/bin/bash
# 43번(② 일반 승객 지선+트램) 실행 중 기록을 40번(② 노약자만) 하루 결과와 같은 시간끼리 비교 → sumo_2/실시간_비교_43.md
#  PC 44번이 30분마다 올리는 pc/results/s2g2day_live/ 를 받아 analyze_run.py(승객 기록 없이: 정류장·규칙 기록만) → compare_md.py
S=/tmp/claude-0/s/342109617645/scratchpad; L=$S/live43; mkdir -p $L
cd /home/user/daejeon_project || exit 1
git fetch -q --depth 1 origin sumo-pc-files || exit 1
rm -rf $L/s2g2day_*; for f in $(git ls-tree -r --name-only FETCH_HEAD pc/results/s2g2day_live); do mkdir -p $L/$(dirname ${f#pc/results/s2g2day_live/}); git show FETCH_HEAD:$f > $L/${f#pc/results/s2g2day_live/}; done
# 조각 경계: 실행 k는 이전 실행이 멈춘 시각부터 자기가 멈춘 시각까지(merge_runs.py 규칙)
dirs=; a=0
for d in $(ls -d $L/s2g2day_* | sort -V); do k=${d##*_}; b=$(git show FETCH_HEAD:pc/status/43_s2g2_day0.txt | grep -oP "실행 $k 끝 t=\K\d+" | tail -1); dirs="$dirs${dirs:+,}$d:$a:${b:-999999}"; a=${b:-999999}; done
echo "조각: $dirs"
last=$(for d in $L/s2g2day_*; do tail -c 3000 $d/summary.xml 2>/dev/null | grep -oP 'time="\K\d+' | tail -1; done | sort -n | tail -1)
h1=$(( ${last:-0} / 3600 - 1 ))   # 다 끝난 시간까지만
cd sim_reports
python3 scripts/analyze_run.py $dirs /dev/null:0:1 $S/gen/persons_s2g2_v5t.rou.xml.gz $S/pcq/pc/video/schedule_s2.rou.xml $S/pcq/pc/video/schedule_s2.rou.xml > $L/a43.md 2> $L/a43.err || { tail -3 $L/a43.err; exit 1; }
{ echo "# 43번 실행 중 비교 (40번 ② 노약자만 → 43번 ② 일반 승객 지선+트램), 05~$(printf %02d $h1)시"; echo; echo "> 각 칸 \"40번→43번\". 43번 시뮬 시각 $last초에 받은 기록. 승객 기록(tripinfo)은 실행이 끝나야 받으므로 노약자 걸린 시간 등은 끝난 뒤"; echo
  python3 scripts/compare_md.py sumo2_pc_day/분석표_하루.md $L/a43.md 5 $h1; } > sumo_2/실시간_비교_43.md
grep -E "^### |^\| 합" sumo_2/실시간_비교_43.md

#!/bin/bash
# 클라우드 ② 04~15시 결과를 30분마다 GitHub(sumo-pc-files: cloud_results/s2c0415/)에 올림. 90MB 넘는 파일은 45MB 조각
S=/tmp/claude-0/s/342109617645/scratchpad; P=$S/pcq; R=$S/runs2c
while true; do
  cd $P; git pull -q --rebase origin sumo-pc-files 2>/dev/null
  for d in $R/s2c_*; do
    [ -d "$d" ] || continue; D=$P/cloud_results/s2c0415/$(basename $d); mkdir -p $D
    for f in stops.xml.gz tripinfo.xml.gz person_summary.xml.gz edgedata.xml edgedata_vdslink.xml stats.xml summary.xml person_removed.csv replan.csv removed.csv bus_rescue.csv run.out run.err; do
      [ -f $d/$f ] || continue; rm -f $D/$f $D/$f.part*
      if [ $(stat -c %s $d/$f) -lt 90000000 ]; then cp $d/$f $D/; else split -b 45m -d $d/$f $D/$f.part; fi
    done
  done
  cp $R/status.txt $R/now.txt $P/cloud_results/s2c0415/ 2>/dev/null
  git add cloud_results/s2c0415; git -c user.name=claude -c user.email=noreply@anthropic.com commit -qm "클라우드 ② 04~15시 결과 $(TZ=Asia/Seoul date +%H:%M)" && git push -q origin sumo-pc-files
  pgrep -f run_s2_cloud_0415.sh >/dev/null || break
  sleep 1800
done

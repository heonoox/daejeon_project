#!/bin/bash
# v2: 메조 + 5분마다 재탐색 + 비신호 교차로 양보지연 10초 + 도로 위계 고려(주간선 선호). 15분마다 상태 저장
cd /tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build/sim/rr2
n=$(ls seg*_summary.xml 2>/dev/null | wc -l); st=${1:-}
sumo -c rr2.sumocfg --output-prefix "seg${n}_" ${st:+--load-state $st} --save-state.period 900 --save-state.prefix /tmp/claude-0/-home-user-daejeon-project/754fb04c-8122-53e4-a358-9f54dfd38aa0/scratchpad/sumo_build/sim/rr2/state/rr

# 전국 GTFS(2025년 3월 기준)에서 대전 관련 노선만 뽑는 법

`routes_전국.txt`(26,797개 노선)를 까보니 route_id 접두사 **"BR_TAGO_DJB"**가
대전 시내버스였음(`DJB`=DaeJeon Bus) - 뒤에 붙는 숫자가 우리가 이미 갖고 있는
`public/data/bus/bus_route_list.json`의 routeId와 그대로 같음(예:
`BR_TAGO_DJB30300002` ↔ routeId `30300002`). 113개 중 112개가 우리 기존
데이터와 겹침 - 즉 대전 "시내버스" 자체는 이미 갖고 있는 것과 거의 똑같다.

새로 의미 있는 부분은:
- **시외/고속버스(대전 착발)**: route_id에 대전의 구 행정구역코드 `2500`이
  들어간 것(`BR_ACC3_1100-2500-...` = 서울-대전 등) - 지금 우리 프로젝트엔
  없는 **도시간 버스 연결망**
- **철도(KTX/SRT/일반철도, 대전역·서대전역 경유)**: `RR_...` 접두사 중
  이름에 "대전" 들어간 것 - 역시 우리한테 없음

`routes_대전관련.csv`(275행 - "DJB로 시작" 또는 "이름에 대전 포함" 둘 중 하나,
`routes_전국.txt`에서 뽑음)가 이 둘을 포함한 전체 후보 목록.
`daejeon_route_ids.txt`는 그 route_id만 한 줄씩.

## trips.txt / stop_times.txt 받을 때 이렇게 줄여서 주세요

전국 stop_times.txt가 1,892만 행이라 통째로는 못 받습니다. `trips.txt`에서
route_id가 `daejeon_route_ids.txt`에 있는 것만 먼저 거르고, 그 trip_id로
stop_times.txt를 거르면 대전 관련 분량만 남습니다(수십~수백배 작아짐).

```bash
# 1) trips.txt에서 대전 관련 route_id의 trip_id만 뽑기
awk -F',' 'NR==FNR{ids[$1]; next} FNR==1 || ($2 in ids)' daejeon_route_ids.txt trips.txt > trips_대전.txt

# 2) 그 trip_id로 stop_times.txt 거르기(trip_id가 1번째 칸이라고 가정 - 실제 칼럼 순서 확인 후 $1 자리 조정)
awk -F',' 'NR==FNR{ids[$3]; next} FNR==1 || ($1 in ids)' trips_대전.txt stop_times.txt > stop_times_대전.txt
```

(trips.txt 컬럼 순서가 route_id,service_id,trip_id인지 먼저 `head -1 trips.txt`로 확인하고 awk의 `$2`/`$3` 번호를 맞추세요.)

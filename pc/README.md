# PC 작업자 (sumo-pc-files 브랜치)

이 브랜치는 클라우드 대화에서 사용자의 PC(윈도우)로 SUMO 작업을 보내기 위한 곳입니다.

## 처음 한 번 (PowerShell)
```
git clone -b sumo-pc-files --single-branch https://github.com/heonoox/daejeon_project C:\tram\pcrun
powershell -ExecutionPolicy Bypass -File C:\tram\pcrun\pc\worker.ps1
```
- 작업자 창은 켜 둡니다. PC는 절전 모드가 되지 않게 합니다.

## 구조
- `pc/jobs/*.ps1`: 클라우드 대화가 올리는 작업. 작업자가 한 번씩 실행합니다(시작 표시 `pc/status/<작업>.started`).
- `pc/status/`: PC가 올리는 진행 상황. `run_<폴더>.txt`에 SUMO summary 마지막 줄과 저장 시점.
- `pc/results/`: PC가 올리는 결과(15분마다 edgedata 사본, 실행이 끝나면 요약 파일).
- `runs/`: SUMO 출력(깃허브에 안 올라감).
- `sumo/`: SUMO 입력(상대경로 설정 `s1.sumocfg`). 승용차 파일은 100 MB 제한 때문에 두 조각(`.part00`, `.part01`)이고 `00_setup`이 합칩니다.
- `uploads/`, `images/`, `transcript/`, `scripts/`: 사용자가 보낸 원본, 캡처, 대화 원본 기록, 분석 스크립트(보관용).

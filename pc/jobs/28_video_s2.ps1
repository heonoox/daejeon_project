# ② 출근 피크 SUMO 화면 녹화(30초): pc/video 의 저장본·시간표로 sumo-gui를 띄워 1초마다 찍고 영상으로. 결과: pc/results/video/SUMO_2_출근_0830.mp4
# 영상 만들기에 파이썬 패키지 pillow·imageio·imageio-ffmpeg를 설치함(SUMO 파이썬 환경에만)
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\28_video_s2.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
$SUMO = (Get-Content "$R\runs\sumo_exe.txt").Trim(); $GUI = Join-Path (Split-Path -Parent $SUMO) 'sumo-gui.exe'
$PY = Join-Path (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $SUMO))))) 'python.exe'
Log "시작 gui=$GUI exists=$(Test-Path $GUI)"
& $PY -m pip install --quiet pillow imageio imageio-ffmpeg numpy 2>&1 | Out-File -Append -Encoding utf8 $S
Log "패키지 설치 끝"
Set-Location "$R\sumo"
& $PY "$R\pc\video\record_s2.py" $R $GUI 2>&1 | Out-File -Append -Encoding utf8 $S
Log "끝"

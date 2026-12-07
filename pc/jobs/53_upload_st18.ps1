# 43번 18:00 저장본을 GitHub로(클라우드에서 18:00부터 이어 돌리려고, 사용자 지시 12/7 22:35). 실행은 하지 않음
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\53_upload_st18.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
Log "시작"
$src = "$R\runs\s2g2day_2\st_64800.00.xml.gz"; $dst = "$R\pc\results\s2g2day_2"
New-Item -ItemType Directory -Force $dst | Out-Null
if (Test-Path $src) { Copy-Item $src $dst -Force; Log "복사 st_64800 $([int]((Get-Item $src).Length/1MB))MB" } else { Log "18:00 저장본 없음" }
Log "끝"

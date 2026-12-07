# 사용자 지시(12/7): SUMO 실행 파일 중 큰 파일 5개를 구글 드라이브 '트램시뮬' 폴더에 나누지 않고 넣기(클라우드에서는 파일당 7.5 MB 제한이라 못 올림)
#  이 PC의 'Google Drive 데스크톱'(내 드라이브) 폴더를 찾아 그 안 트램시뮬\<하위 폴더>로 복사만 함. 실행 중인 43번은 건드리지 않음
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\47_gdrive_copy.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
Log "시작"
$cands = @()
foreach ($dr in (Get-PSDrive -PSProvider FileSystem)) { foreach ($n in '내 드라이브', 'My Drive') { $cands += Join-Path $dr.Root $n } }
$cands += "$env:USERPROFILE\Google Drive\내 드라이브", "$env:USERPROFILE\Google Drive\My Drive", "$env:USERPROFILE\Google Drive", "$env:USERPROFILE\My Drive", "$env:USERPROFILE\내 드라이브"
$root = $cands | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
Log "찾아본 곳: $($cands -join ' | ')"
if (-not $root) { Log "구글 드라이브 폴더 없음 -> 끝 (Google Drive 데스크톱이 이 PC에 없거나 꺼져 있음)"; exit }
Log "구글 드라이브 폴더: $root"
$top = Join-Path $root '트램시뮬'
for ($w = 0; $w -lt 20 -and -not (Test-Path -LiteralPath $top); $w++) { Start-Sleep 30 }   # 웹에서 만든 폴더가 동기화될 때까지 최대 10분
if (-not (Test-Path -LiteralPath $top)) { Log "트램시뮬 폴더가 아직 안 보임 -> 새로 만듦"; New-Item -ItemType Directory -Force $top | Out-Null }
$map = @(
  @('공통_도로망·신호·정류장', "$R\sumo\net.xml.gz"),
  @('공통_도로망·신호·정류장', "$R\sumo\cars_69low_24h.rou.xml.gz"),
  @('1안_현재노선', "$R\sumo\persons_s1_eldmodel_v5t.rou.xml.gz"),
  @('2안_지선·감차', "$R\pc\s2\persons_s2g2_v5t.rou.xml.gz"),
  @('2안_지선·감차', "$R\pc\s2\persons_s2v_v5t.rou.xml.gz"))
foreach ($m in $map) {
  $dst = Join-Path $top $m[0]; New-Item -ItemType Directory -Force $dst | Out-Null
  try { Copy-Item -LiteralPath $m[1] -Destination $dst -Force -ErrorAction Stop; Log "복사 $($m[1]) -> $dst ($([int]((Get-Item -LiteralPath $m[1]).Length/1MB))MB)" }
  catch { Log "실패 $($m[1]): $($_.Exception.Message)" }
}
Log "끝"

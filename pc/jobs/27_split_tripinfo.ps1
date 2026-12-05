# ① 9번째 판 승객별 통행 기록(tripinfo.xml.gz, 119MB)을 45MB 조각으로 나눠 pc/results/s1pc9_1/ 에 둠(깃허브 100MB 제한). 클라우드에서 이어 붙여 노약자 통행 시간 분석에 씀.
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\27_split_tripinfo.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
$src = "$R\runs\s1pc9_1\tripinfo.xml.gz"; $dst = "$R\pc\results\s1pc9_1"
New-Item -ItemType Directory -Force $dst | Out-Null
$in = [System.IO.File]::OpenRead($src); $buf = New-Object byte[] (45MB); $k = 0
while (($n = $in.Read($buf, 0, $buf.Length)) -gt 0) {
  $p = "$dst\tripinfo.xml.gz.part{0:D2}" -f $k
  $out = [System.IO.File]::Create($p); $out.Write($buf, 0, $n); $out.Close(); Log "조각 $k $([int]($n/1MB))MB"; $k++
}
$in.Close()
Log "끝: 원본 $((Get-Item $src).Length) 바이트, 조각 $k 개"

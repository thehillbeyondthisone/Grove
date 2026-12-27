[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$dir = (Resolve-Path -LiteralPath "$PSScriptRoot/local/player").Path
$log = 'Microsoft-Windows-Windows Defender/Operational'
$manifest = "$PSScriptRoot/evidence/player.json"
$before = (Get-FileHash -LiteralPath $manifest).Hash
$mp = Get-MpComputerStatus
if (!$mp.AntivirusEnabled -or !$mp.RealTimeProtectionEnabled) {throw 'Defender protection is not active'}
$start = Get-Date
Start-MpScan -ScanType CustomScan -ScanPath $dir
for ($i=0;$i -lt 20;$i++) {
    $events = @(Get-WinEvent -FilterHashtable @{LogName=$log;Id=1000,1001,1002,1116,1117,1118,1119;StartTime=$start} -ErrorAction SilentlyContinue)
    $begin = $events | Where-Object { $_.Id -eq 1000 -and $_.Message.Contains($dir) } | Select-Object -First 1
    if ($begin) {
        $id = [regex]::Match($begin.Message,'\{[a-fA-F0-9-]{36}\}').Value
        if (!$id) {throw 'No Defender scan ID'}
        $end = $events | Where-Object {$_.Id -eq 1001 -and $_.Message.Contains($id)} | Select-Object -First 1
        if ($end) {break}
    }
    Start-Sleep -Seconds 1
}
if (!$end) {throw 'Defender scan completion could not be verified'}
if ((Get-FileHash -LiteralPath $manifest).Hash -ne $before) {throw 'Manifest changed'}
$alerts = @($events | Where-Object {$_.Id -ge 1116})
$result = [ordered]@{manifest=$before.ToLower();scope='local/player';engine=$mp.AMEngineVersion;signature=$mp.AntivirusSignatureVersion;real_time_protection=$mp.RealTimeProtectionEnabled;scan_id=$id;start=$begin.TimeCreated.ToString('o');finish=$end.TimeCreated.ToString('o');finish_event=$end.Id;alert_events=$alerts.Count}
$result | ConvertTo-Json | Set-Content -LiteralPath "$PSScriptRoot/evidence/player-defender.json" -Encoding utf8
$result | ConvertTo-Json -Compress
if ($alerts) {throw 'Review Defender detections or actions during the scan'}

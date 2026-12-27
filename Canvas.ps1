# Supply the label of the player already compiled by Build.ps1.
param([ValidateSet('original','fixed')][string]$Label='fixed')
$ErrorActionPreference='Stop'
$localRoot=Join-Path $PSScriptRoot 'local'
$src="$localRoot/player-src"
$b="$localRoot/player"
$work="$localRoot/tmp/canvas-$Label"
$vswhere=Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs=& $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
$env:GROVE_VCVARS=Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat'
$lines=& $env:ComSpec /d /c 'call "%GROVE_VCVARS%" >nul && set'
if ($LASTEXITCODE) {throw 'MSVC unavailable'}
foreach ($line in $lines) {
    if ($line -match '^([^=]+)=(.*)$') { [Environment]::SetEnvironmentVariable($Matches[1],$Matches[2],'Process') }
}
foreach ($key in 'CL','_CL_','LINK','_LINK_') {[Environment]::SetEnvironmentVariable($key,$null,'Process')}
New-Item -ItemType Directory -Path $work -Force | Out-Null
Push-Location -LiteralPath $work
try {
$env:TMP=$env:TEMP=$work
& cl.exe /nologo /EHsc /O2 /MT /std:c++20 /utf-8 /guard:cf /DVISE_HAS_IMGUI_OVERLAY=1 /DNDEBUG "/I$src" "/I$src/core/include" "/I$src/sdk/include" "/I$src/sdk/compat" "/I$src/compat/common" "/I$src/compat/vicehook/include" "/I$localRoot/imgui" "/I$localRoot/imgui/backends" "$PSScriptRoot/player/canvas.cpp" "$src/images.cpp" /Fe:canvas.exe /link /guard:cf "$b/core/vise_dx12_overlay.lib" "$b/core/vise_offline_core.lib" "$b/core/vise_imgui.lib" "$b/compat/vise_compat_common.lib" xinput9_1_0.lib gdi32.lib windowscodecs.lib ole32.lib d3d12.lib dxgi.lib user32.lib d3dcompiler.lib dwmapi.lib shell32.lib oleaut32.lib uuid.lib comdlg32.lib advapi32.lib
if ($LASTEXITCODE) {throw 'Canvas regression build failed'}
$records=@(& "$work/canvas.exe")
$exitCode=$LASTEXITCODE
$records
$result=[ordered]@{label=$Label;core=(Get-FileHash "$b/core/vise_core.dll").Hash.ToLower();library=(Get-FileHash "$b/core/vise_dx12_overlay.lib").Hash.ToLower();test=(Get-FileHash "$PSScriptRoot/player/canvas.cpp").Hash.ToLower();exit=$exitCode;output=$records}
$result | ConvertTo-Json | Set-Content -LiteralPath "$PSScriptRoot/evidence/canvas-$Label.json" -Encoding utf8
if ($Label -eq 'original') {
    if ($exitCode -ne 1 -or @($records | Where-Object {$_ -like '*scene=denied*'}).Count -ne 2) {throw 'Did not reproduce refusal'}
} elseif ($exitCode) {throw "Regression failure $exitCode"}
} finally {Pop-Location}

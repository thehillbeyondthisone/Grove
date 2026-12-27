# Use in an isolated PowerShell process. No install or deployment step.
[CmdletBinding()]
param(
    [ValidateSet('Configure','Build','Test','All')][string]$Stage='Build',
    [ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Name='win64',
    [ValidateRange(1,12)][int]$Jobs=6,
    [switch]$SeparatePipe,
    [string]$Python=(Get-Command python.exe -ErrorAction Stop).Source
)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$localRoot = Join-Path $PSScriptRoot 'local'
$build = Join-Path $localRoot $Name
$tools = Join-Path $localRoot 'tools/cmake/data/bin'
$cmake = Join-Path $tools 'cmake.exe'
$logs = Join-Path $localRoot 'logs'
if ($Name -in @('tmp','logs','tools','source','luau','input','imgui','winrt','player-src','sessions')) { throw 'Reserved directory' }
$player = $Name -eq 'player'
if ($player -and $Stage -in 'Test','All') { throw 'Use test_player.py for the hardened build' }
if (!(Test-Path -LiteralPath $Python)) { throw 'Supply -Python with an absolute path to Python 3.12 or later' }
& $Python -I -B "$PSScriptRoot/prepare.py"
if ($LASTEXITCODE) { throw 'Source or toolchain validation failed' }
function Invoke-PlayerStep([string]$Step) {
    & $Python -B -E -s "$PSScriptRoot/harden.py" $Step
    if ($LASTEXITCODE) { throw "Player step failed ($Step)" }
}
if ($player) { Invoke-PlayerStep 'stage' }
$vswhere = Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (!$vs) { throw 'Missing Visual Studio toolset' }
$init = Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat'
$env:GROVE_VCVARS=$init
$initOutput = & $env:ComSpec /d /c 'call "%GROVE_VCVARS%" >nul && set'
if ($LASTEXITCODE) { throw 'vcvars64 setup failed' }
foreach ($row in $initOutput) {
    if ($row -match '^([^=]+)=(.*)$') { [Environment]::SetEnvironmentVariable($Matches[1],$Matches[2],'Process') }
}
$env:PATH="$tools;$vs\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja;$env:PATH"
$env:GIT_CEILING_DIRECTORIES=$localRoot
$env:GIT_CONFIG_NOSYSTEM='1'
$env:GIT_CONFIG_GLOBAL='NUL'
$env:TEMP = $env:TMP = Join-Path $localRoot "tmp/$Name"
$env:APPDATA = Join-Path $env:TEMP 'Roaming'
$env:LOCALAPPDATA = Join-Path $env:TEMP 'Local'
$env:USERPROFILE = Join-Path $env:TEMP 'profile'
$env:HOME = $env:USERPROFILE
foreach ($folder in @($env:TEMP,$env:APPDATA,$env:LOCALAPPDATA,$env:USERPROFILE,$logs)) {
    New-Item -ItemType Directory -Force -Path $folder | Out-Null
}
foreach ($key in 'CL','_CL_','LINK','_LINK_','CMAKE_TOOLCHAIN_FILE','CMAKE_PROJECT_INCLUDE','CMAKE_PROJECT_INCLUDE_BEFORE','CMAKE_PREFIX_PATH','CMAKE_GENERATOR','CMAKE_GENERATOR_PLATFORM','CMAKE_GENERATOR_TOOLSET','CC','CXX','CFLAGS','CXXFLAGS','LDFLAGS','VISE_DEV_BRIDGE','VISE_DEV_BRIDGE_TOKEN') {
    [Environment]::SetEnvironmentVariable($key,$null,'Process')
}
if ($env:VCToolsVersion -like '14.29*') {
    # VS2019's <optional> reports alignment padding under /W4 (fatal with /WX).
    # The 19041 SDK also triggers C5105 from winbase.h in the C11 ABI tests.
    $env:_CL_='/wd4324 /wd5105'
}
$env:INCLUDE="$localRoot\winrt;$env:INCLUDE"
function Invoke-GroveTool([string]$Program,[string[]]$Arguments,[string]$LogName) {
    $file=Join-Path $logs "$Name-$LogName.txt"
    & $Program @Arguments *> $file
    $status=$LASTEXITCODE
    Get-Content -LiteralPath $file -Tail 14
    if ($status -ne 0) { throw "$LogName failed ($status). See $file" }
}
if ($Stage -in 'All','Configure','Build') {
    $flags=@('-S',"$localRoot/source",'-B',$build,'-G','Ninja','-DCMAKE_BUILD_TYPE=Release',
        '-DCMAKE_TRY_COMPILE_CONFIGURATION=Release',"-DCMAKE_PROJECT_VISE_INCLUDE=$PSScriptRoot/msvc2019.cmake",
        '-DCMAKE_EXPORT_COMPILE_COMMANDS=ON','-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF',
        '-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF','-DFETCHCONTENT_FULLY_DISCONNECTED=ON',
        "-DFETCHCONTENT_SOURCE_DIR_VISE_LUAU=$localRoot/luau","-DFETCHCONTENT_SOURCE_DIR_VISE_IMGUI=$localRoot/imgui",
        '-DVISE_BUILD_HOSTS=ON','-DVISE_BUILD_PLUGINS=ON','-DVISE_BUILD_ADAPTERS=ON',
        '-DVISE_BUILD_LUAU_TESTS=ON','-DVISE_BUILD_LUAU_PLUGIN=ON','-DVISE_BUILD_MENU_PLUGIN=ON',
        '-DVISE_BUILD_VFS_PLUGIN=ON','-DVISE_BUILD_MNK_PLUGIN=ON','-DVISE_BUILD_TEXTURES_PLUGIN=ON',
        '-DVISE_RELEASE_VERSION=1.1.0','-DBUILD_TESTING=ON')
    if ($player) {
        $flags[1] = "$localRoot/player-src"
        $flags = @($flags | Where-Object {$_ -notmatch '^-D(VISE_BUILD_HOSTS|VISE_BUILD_LUAU_TESTS|BUILD_TESTING)='})
        $flags += @('-DVISE_BUILD_HOSTS=OFF','-DVISE_BUILD_LUAU_TESTS=OFF','-DBUILD_TESTING=OFF')
    }
    Invoke-GroveTool $cmake $flags 'configure'
}
if ($Stage -in 'All','Build') {
    if ($player) {
        $make=@('--build',$build,'--parallel',"$Jobs",'--target')
        Invoke-GroveTool $cmake ($make+@('vise_compat_vicehook','vise_luau_plugin','vise_menu_asi','vise_mnk_asi','vise_textures_asi','vise_vfs_asi','--','-k','6')) 'plugins'
        Invoke-PlayerStep 'plugins'
        Invoke-GroveTool $cmake ($make+@('vise_core_dll','vise_mod_test','grove_check','--','-k','6')) 'core'
        Invoke-PlayerStep 'core'
        Invoke-GroveTool $cmake ($make+@('vise_adapter_xinput1_4')) 'adapter'
        Invoke-PlayerStep 'manifest'
    } else {
        Invoke-GroveTool $cmake @('--build',$build,'--parallel',"$Jobs",'--','-k','10') 'build'
    }
}
if ($Stage -in 'All','Test') {
    # Run only binaries in this build and the verified CMake driver. Keep the
    # machine's PowerShell policy for the create-only scaffold fixture.
    $driver="$build/hosts/mod-test/CTestTestfile.cmake"
    $fixture="$localRoot/source/hosts/mod-test/check_mod_test.cmake"
    $strictFixture="$build/hosts/mod-test/grove_check_mod_test.cmake"
    $contents=[IO.File]::ReadAllText($fixture).Replace('-NoProfile -ExecutionPolicy Bypass -File','-NoProfile -File')
    [IO.File]::WriteAllText($strictFixture,$contents)
    $ctestScript=[IO.File]::ReadAllText($driver).Replace($fixture.Replace('\','/'),$strictFixture.Replace('\','/'))
    if (!$ctestScript.Contains($strictFixture.Replace('\','/'))) { throw 'Unexpected CTest driver' }
    [IO.File]::WriteAllText($driver,$ctestScript)
    $plan=(& "$tools/ctest.exe" --test-dir $build -C Release --show-only=json-v1 | ConvertFrom-Json)
    if ($LASTEXITCODE -or !$plan.tests.Count) { throw 'No test plan' }
    foreach ($t in $plan.tests) {
        $program=[IO.Path]::GetFullPath($t.command[0])
        if ($program -ne $cmake.Replace('/','\') -and !$program.StartsWith($build+'\',[StringComparison]::OrdinalIgnoreCase)) {
            throw "Unexpected test program $program"
        }
        foreach ($arg in $t.command) {
            if ($arg -match '^-DWORK=(.*)$' -and ![IO.Path]::GetFullPath($Matches[1]).StartsWith($build+'\',[StringComparison]::OrdinalIgnoreCase)) {
                throw "Unexpected test work path $arg"
            }
        }
    }
    foreach ($key in [Environment]::GetEnvironmentVariables().Keys) {
        if ($key -like 'VISE_*') { [Environment]::SetEnvironmentVariable($key,$null,'Process') }
    }
    $testFlags=@('--test-dir',$build,'-C','Release','--output-on-failure','--no-tests=error','--timeout','120','--output-junit',"$logs/$Name-ctest.xml")
    if ($SeparatePipe) {
        Write-Warning 'Menu UI, including its Windows pipe, must be validated separately.'
        $testFlags+=@('-E','^vise[.]offline[.]menu_ui_unit$')
    }
    Invoke-GroveTool "$tools/ctest.exe" $testFlags 'test'
}

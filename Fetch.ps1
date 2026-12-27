# Fetch only public, pinned inputs into Grove. Local content is never uploaded.
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$inputDir = Join-Path $PSScriptRoot 'local/input'
New-Item -ItemType Directory -Force -Path $inputDir | Out-Null
$manifest=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'inputs.json') -Raw | ConvertFrom-Json
foreach ($item in $manifest.inputs) {
    $uri=[uri]$item.url
    if ($uri.Scheme -ne 'https' -or $uri.Host -notin @('codeload.github.com','files.pythonhosted.org','api.nuget.org') -or $item.file -notmatch '^[a-z0-9][a-z0-9.-]+$') { throw 'Unexpected download' }
    $file=Join-Path $inputDir $item.file
    if (!(Test-Path -LiteralPath $file)) { Invoke-WebRequest -Uri $uri -OutFile $file -TimeoutSec 180 }
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $item.sha256) { throw "Input differs: $file" }
    Write-Output "Verified $($item.file)"
}

# Hosted windows-2025 only. No change to machine Python, PATH or system policy.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (-not $IsWindows -or $env:RUNNER_OS -ne 'Windows' -or $env:RUNNER_ARCH -ne 'X64') {
    throw 'Expected hosted Windows x64'
}
$base = Join-Path $env:RUNNER_TEMP ([guid]::NewGuid().ToString('N'))
$null = New-Item -ItemType Directory -Path $base
try {
    $archive = Join-Path $base 'runtime.tar.gz'
    $url = 'https://github.com/astral-sh/python-build-standalone/releases/download/20261211/cpython-3.12.16%2B20261211-x86_64-pc-windows-msvc-install_only.tar.gz'
    Invoke-WebRequest -Uri $url -OutFile $archive -TimeoutSec 180 -MaximumRedirection 5
    $expected = 'f9dad5bbd14035202bf9598e2032ac15d3036b6ab3e1acaaa13d3f9986168b82'
    if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $expected) {
        throw 'Windows runtime digest mismatch'
    }
    Write-Host "PASS Windows runtime SHA256 $expected"
    & "$env:SystemRoot\System32\tar.exe" -xzf $archive -C $base
    if ($LASTEXITCODE -ne 0) { throw 'Runtime extraction failed' }
    # Materialize LF Git content in a fresh path. The historical proposal is byte-bound.
    $source = Join-Path $base 'source'
    $prefix = $source.Replace('\','/') + '/'
    & git -c core.autocrlf=false checkout-index --all "--prefix=$prefix"
    if ($LASTEXITCODE -ne 0) { throw 'Git index extraction failed' }
    Push-Location -LiteralPath $source
    try {
        & (Join-Path $base 'python\python.exe') -I -B -X utf8 ci/run.py verify
        if ($LASTEXITCODE -ne 0) { throw 'Windows checks failed' }
    } finally { Pop-Location }
} finally {
    Remove-Item -LiteralPath $base -Recurse -Force
}

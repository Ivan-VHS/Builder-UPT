param(
    [string]$Source = ".",
    [string]$Output = ".\dist",
    [string]$Name = "Builder-UPT",
    [string]$Version = ""
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
if ([string]::IsNullOrWhiteSpace($Version)) { $Version = (Get-Content VERSION -Raw).Trim() }
if ($Version -notmatch '^\d+\.\d+\.\d+([-.+][0-9A-Za-z.-]+)?$') { throw "Invalid release version: $Version" }
python -m pytest
if ($LASTEXITCODE -ne 0) { throw "Tests failed; refusing to package." }
python -m builder_upt.cli package $Source --output $Output --name $Name --version $Version --platform windows --arch $env:PROCESSOR_ARCHITECTURE
if ($LASTEXITCODE -ne 0) { throw "Packaging failed." }
Write-Host "Portable package created in $Output"

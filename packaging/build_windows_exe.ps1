param(
    [string]$Version = "",
    [switch]$SkipTests,
    [switch]$SkipInstaller
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
if ([string]::IsNullOrWhiteSpace($Version)) { $Version = (Get-Content VERSION -Raw).Trim() }
if ($Version -notmatch '^\d+\.\d+\.\d+([-.+][0-9A-Za-z.-]+)?$') { throw "Invalid release version: $Version" }

if (-not $SkipTests) {
    python -m pytest
    if ($LASTEXITCODE -ne 0) { throw "Tests failed; refusing to build release executables." }
}

python -c "import PyInstaller" 2>$null
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller is required. Install it with: python -m pip install '.[freeze]'"
}

if (Test-Path "build") { Remove-Item "build" -Recurse -Force }
if (Test-Path "dist\Builder-UPT.exe") { Remove-Item "dist\Builder-UPT.exe" -Force }
if (Test-Path "dist\builder-upt.exe") { Remove-Item "dist\builder-upt.exe" -Force }

python -m PyInstaller --noconfirm --clean --onefile --windowed --name Builder-UPT --paths . --distpath dist --workpath build\pyinstaller desktop\builder_upt.py
if ($LASTEXITCODE -ne 0) { throw "GUI executable build failed." }
python -m PyInstaller --noconfirm --clean --onefile --console --name builder-upt --paths . --distpath dist --workpath build\pyinstaller-cli packaging\cli_entry.py
if ($LASTEXITCODE -ne 0) { throw "CLI executable build failed." }

if (-not (Test-Path "dist\Builder-UPT.exe")) { throw "GUI executable was not created." }
if (-not (Test-Path "dist\builder-upt.exe")) { throw "CLI executable was not created." }
& "dist\builder-upt.exe" --version
if ($LASTEXITCODE -ne 0) { throw "Packaged CLI smoke test failed." }

if (-not $SkipInstaller) {
    $Iscc = Get-Command ISCC.exe -ErrorAction SilentlyContinue
    $IsccPath = if ($Iscc) { $Iscc.Source } else { $null }
    if (-not $IsccPath) {
        $Candidates = @(
            "$env:ProgramFiles(x86)\Inno Setup 6\ISCC.exe",
            "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
            "$env:ProgramFiles(x86)\Inno Setup 7\ISCC.exe",
            "$env:ProgramFiles\Inno Setup 7\ISCC.exe"
        )
        $IsccPath = $Candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
    }
    if (-not $IsccPath) { throw "Inno Setup 6/7 was not found. Install Inno Setup or pass -SkipInstaller." }
    & $IsccPath "/DAppVersion=$Version" "packaging\Builder-UPT.iss"
    if ($LASTEXITCODE -ne 0) { throw "Setup.exe build failed." }
}

$Signer = Join-Path $Root ".github\scripts\sign_windows_artifacts.ps1"
if (-not (Test-Path -LiteralPath $Signer -PathType Leaf)) { throw "The release signing helper is missing: $Signer" }
$ExecutableFiles = @(Get-ChildItem "dist" -File -Filter "*.exe" | ForEach-Object { $_.FullName })
if ($ExecutableFiles.Count -eq 0) { throw "No Windows executables were found for signing and hashing." }
& $Signer -Paths $ExecutableFiles
if ($LASTEXITCODE -ne 0) { throw "Windows Authenticode signing or verification failed." }

New-Item -ItemType Directory -Force "dist" | Out-Null
if (Test-Path "dist\SHA256SUMS.txt") { Remove-Item "dist\SHA256SUMS.txt" -Force }
Get-ChildItem "dist" -File | Where-Object { $_.Extension -eq ".exe" } | ForEach-Object {
    $hash = Get-FileHash $_.FullName -Algorithm SHA256
    "$($hash.Hash.ToLower())  $($_.Name)" | Out-File -FilePath "dist\SHA256SUMS.txt" -Encoding ascii -Append
}
Write-Host "Windows release outputs are in $Root\dist"

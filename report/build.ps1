# Build the report PDF with the portable Tectonic in tools/ (package cache kept inside the project).
# Run from the project root:  powershell -ExecutionPolicy Bypass -File report\build.ps1
$root = Split-Path -Parent $PSScriptRoot
$env:TECTONIC_CACHE_DIR = Join-Path $root "tools\tectonic-cache"
& (Join-Path $root "env\Scripts\python.exe") (Join-Path $root "src\report_numbers.py")
Push-Location $PSScriptRoot
& (Join-Path $root "tools\tectonic\tectonic.exe") -X compile main.tex
Pop-Location

[CmdletBinding()]
param([int]$Port = 8501)
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    $venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
    if (-not (Test-Path -LiteralPath $venvPython)) { throw "Run .\setup.ps1 -DownloadWeights first." }
    & $venvPython -m streamlit run app.py --server.address 127.0.0.1 --server.port $Port
    exit $LASTEXITCODE
} finally {
    Pop-Location
}

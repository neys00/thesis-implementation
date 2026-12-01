[CmdletBinding()]
param([string]$Python, [switch]$Cuda, [switch]$DownloadWeights)
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    $venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
    if (-not (Test-Path -LiteralPath $venvPython)) {
        if ($Python) {
            $interpreter = $Python
            $launcherArgs = @()
        } elseif (Get-Command py -ErrorAction SilentlyContinue) {
            $interpreter = "py"
            $launcherArgs = @("-3.11")
        } else {
            $interpreter = "python"
            $launcherArgs = @()
        }
        & $interpreter @launcherArgs -c "import sys; sys.exit(0 if sys.version_info[:2] == (3,11) and sys.maxsize > 2**32 else 1)"
        if ($LASTEXITCODE) { throw "Install 64-bit Python 3.11 or pass -Python with its full python.exe path." }
        & $interpreter @launcherArgs -m venv .venv
        if ($LASTEXITCODE) { throw "Could not create the project environment." }
    }
    & $venvPython -c "import sys; sys.exit(0 if sys.version_info[:2] == (3,11) and sys.maxsize > 2**32 else 1)"
    if ($LASTEXITCODE) { throw "The existing .venv uses a different interpreter. Choose a new project directory for Python 3.11." }
    if ($Cuda) {
        & $venvPython -m pip install "torch==2.7.1+cu126" --index-url https://download.pytorch.org/whl/cu126
        if ($LASTEXITCODE) { throw "CUDA PyTorch installation failed." }
    }
    & $venvPython -m pip install --disable-pip-version-check -r requirements.txt
    if ($LASTEXITCODE) { throw "Dependency installation failed." }
    & $venvPython -m pip check
    if ($LASTEXITCODE) { throw "Dependency compatibility check failed." }
    if ($DownloadWeights) {
        & $venvPython scripts/download_weights.py
        if ($LASTEXITCODE) { Write-Warning "One or more downloads failed. Continuing with available assets." }
    }
    & $venvPython scripts/prepare_tps.py
    if ($LASTEXITCODE) { throw "Phase 2 source extraction failed." }
    & $venvPython scripts/verify_environment.py
    if ($LASTEXITCODE) { throw "Runtime environment diagnostic failed." }
    if (-not (Test-Path -LiteralPath (Join-Path $PSScriptRoot "weights/checkpoint_step_000007000.pt"))) {
        Write-Warning "TPS is available. To enable the CycleGAN-assisted blend, run .\scripts\download_weights.py or rerun .\setup.ps1 -DownloadWeights."
    }
    Write-Host "Setup verified. Launch with .\run.ps1"
} finally {
    Pop-Location
}

param(
    [string]$Python = ".\.venv\Scripts\python.exe",
    [string]$ModelPath = "attacker\models\bandit_policy.json",
    [int]$TrainCycles = 2,
    [int]$EpisodesPerProfile = 6,
    [int]$EvalEpisodes = 12,
    [switch]$SkipDocker,
    [switch]$StartTunnel
)

$ErrorActionPreference = "Stop"
$WorkspaceRoot = (Get-Location).Path
$PythonPath = if ([System.IO.Path]::IsPathRooted($Python)) {
    $Python
} else {
    Join-Path $WorkspaceRoot $Python
}

function Invoke-Step {
    param(
        [string]$Name,
        [scriptblock]$Command
    )

    Write-Host ""
    Write-Host "==> $Name"
    $global:LASTEXITCODE = 0
    & $Command
    if ($global:LASTEXITCODE -ne 0) {
        throw "Step failed: $Name (exit code $global:LASTEXITCODE)"
    }
}

Invoke-Step "Unit tests" {
    & $PythonPath -m pytest services\crypto-service\tests\ attacker\tests\
}

Invoke-Step "Train Level 2 bandit model" {
    & $PythonPath attacker\train_bandit.py `
        --profiles toy_weak,toy_medium `
        --cycles $TrainCycles `
        --episodes-per-profile $EpisodesPerProfile `
        --model-out $ModelPath `
        --log-dir attacker\logs
}

Invoke-Step "Evaluate trained bandit on medium profile" {
    & $PythonPath attacker\run_experiment.py `
        --policy bandit `
        --profile toy_medium `
        --episodes $EvalEpisodes `
        --model-in $ModelPath `
        --log-dir attacker\logs
}

Invoke-Step "Generate local LLM experiment advice" {
    & $PythonPath attacker\llm_advisor.py `
        --logs-dir attacker\logs `
        --output attacker\logs\llm_advice.md
}

Invoke-Step "Generate EC keypair for auth-service" {
    Push-Location services\auth-service
    try {
        & $PythonPath -c "from app.core.security import generate_ec_keypair; generate_ec_keypair()"
    } finally {
        Pop-Location
    }
}

if (-not $SkipDocker) {
    Invoke-Step "Docker Compose up" {
        docker compose up --build -d
    }
}

if ($StartTunnel) {
    Invoke-Step "Cloudflare Tunnel" {
        cloudflared tunnel --url http://localhost:8080
    }
}

Write-Host ""
Write-Host "MVP workflow completed."

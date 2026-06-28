param(
    [string]$Python = ".\.venv\Scripts\python.exe",
    [int]$Seeds = 50,
    [int]$SeedStart = 1000,
    [int]$TrainSeeds = 30,
    [int]$TrainSeedStart = 0,
    [string]$ModelPath = "attacker\models\bandit_policy.json",
    [ValidateSet("baseline", "phase_transition")]
    [string]$ProfileSet = "baseline",
    [string]$Profiles = "",
    [string]$Policies = "grid,rule_based,bandit",
    [string]$TrainProfiles = "toy_weak,toy_medium",
    [string]$AdviceModel = "qwen2.5-coder:7b",
    [int]$AdviceMaxRecords = 1200
)

$ErrorActionPreference = "Stop"
$WorkspaceRoot = (Get-Location).Path
$BaselineProfiles = "toy_weak,toy_medium,toy_hard,uniform_probe"
$PhaseTransitionProfiles = "toy_weak,toy_medium,toy_hard,toy_harder_binary,toy_harder_ternary,toy_harder_uniform,uniform_probe"
$ResolvedProfiles = if ([string]::IsNullOrWhiteSpace($Profiles)) {
    if ($ProfileSet -eq "phase_transition") {
        $PhaseTransitionProfiles
    } else {
        $BaselineProfiles
    }
} else {
    $Profiles
}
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

Invoke-Step "Evidence run" {
    Write-Host "Profiles: $ResolvedProfiles"
    Write-Host "Policies: $Policies"
    Write-Host "Train profiles: $TrainProfiles"
    Write-Host "Seeds per profile/policy: $Seeds"
    & $PythonPath attacker\run_evidence.py `
        --profiles $ResolvedProfiles `
        --policies $Policies `
        --seeds $Seeds `
        --seed-start $SeedStart `
        --train-profiles $TrainProfiles `
        --train-seeds $TrainSeeds `
        --train-seed-start $TrainSeedStart `
        --model-path $ModelPath `
        --log-dir attacker\logs
}

Invoke-Step "Level 3 local LLM advice" {
    & $PythonPath attacker\llm_advisor.py `
        --logs-dir attacker\logs `
        --model $AdviceModel `
        --max-records $AdviceMaxRecords `
        --output attacker\logs\llm_advice.md
}

Write-Host ""
Write-Host "Evidence workflow completed."

#!/usr/bin/env pwsh
# NewsRader daily run script for Windows
# Usage: .\scripts\daily-run.ps1
# Cron equivalent: Use Windows Task Scheduler to run this script daily
#
# For automated deployment to GitHub Pages, also run: .\scripts\deploy.ps1

$ErrorActionPreference = "Stop"

$SCRIPT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path
$PROJECT_DIR = Split-Path -Parent $SCRIPT_DIR
$LOG_DIR = "$PROJECT_DIR\data\logs"
$TIMESTAMP = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

# Ensure log directory exists
if (-not (Test-Path $LOG_DIR)) {
    New-Item -ItemType Directory -Path $LOG_DIR -Force | Out-Null
}

$LOG_FILE = "$LOG_DIR\daily-run.log"

function Write-Log {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $logMessage = "[$timestamp] $Message"
    Write-Host $logMessage
    Add-Content -Path $LOG_FILE -Value $logMessage -Encoding UTF8
}

Write-Log "========================================"
Write-Log "Starting NewsRader daily run..."
Write-Log "========================================"

Set-Location $PROJECT_DIR

# 1. Pull latest code
Write-Log "Pulling latest code from git..."
git pull --quiet origin main
if ($LASTEXITCODE -ne 0) {
    Write-Log "Warning: git pull failed or not a git repository"
}

# 2. Install/update dependencies
Write-Log "Installing dependencies..."
.venv\Scripts\python.exe -m pip install --quiet --upgrade pip
if (Test-Path "requirements.txt") {
    .venv\Scripts\python.exe -m pip install --quiet -r requirements.txt
}

# 3. Run NewsRader
Write-Log "Running NewsRader (last 24 hours)..."
.venv\Scripts\python.exe run.py --hours 24 --language bilingual

if ($LASTEXITCODE -ne 0) {
    Write-Log "Error: NewsRader run failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}

Write-Log "NewsRader daily run completed successfully!"
Write-Log "Output saved to: $PROJECT_DIR\data\output\"

# 4. Optional: Deploy to hosting (uncomment if needed)
# Write-Log "Deploying to hosting..."
# & "$SCRIPT_DIR\deploy.ps1"

Write-Log "Done."

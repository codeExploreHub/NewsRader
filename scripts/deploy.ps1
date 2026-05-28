#!/usr/bin/env pwsh
# NewsRader deploy script - Deploy output to GitHub Pages
# Usage: .\scripts\deploy.ps1
# This deploys the generated HTML/MD files to a gh-pages branch

$ErrorActionPreference = "Stop"

$SCRIPT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path
$PROJECT_DIR = Split-Path -Parent $SCRIPT_DIR
$OUTPUT_DIR = "$PROJECT_DIR\data\output"
$TIMESTAMP = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

function Write-Log {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $logMessage = "[$timestamp] $Message"
    Write-Host $logMessage
}

Write-Log "========================================"
Write-Log "Deploying NewsRader to GitHub Pages..."
Write-Log "========================================"

Set-Location $PROJECT_DIR

# Check if output exists
if (-not (Test-Path $OUTPUT_DIR)) {
    Write-Log "Error: Output directory not found. Run daily-run.ps1 first."
    exit 1
}

# Create a temporary worktree for gh-pages
$TMPDIR = [System.IO.Path]::GetTempPath() + "newsrader-ghpages-" + (Get-Random)
New-Item -ItemType Directory -Path $TMPDIR -Force | Out-Null

try {
    # Fetch or create gh-pages branch
    Write-Log "Setting up gh-pages branch..."
    git fetch origin gh-pages 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Log "Creating new gh-pages branch..."
        git checkout --orphan gh-pages
        git rm -rf --cached . 2>$null
    } else {
        git worktree add $TMPDIR gh-pages
    }

    # Copy output files to worktree
    Write-Log "Copying output files..."
    Copy-Item -Path "$OUTPUT_DIR\*" -Destination $TMPDIR -Recurse -Force

    # Commit and push
    Set-Location $TMPDIR
    git add -A

    $commitMessage = "Daily Summary: $TIMESTAMP"
    $status = git status --porcelain

    if ($status) {
        Write-Log "Committing changes..."
        git commit -m $commitMessage
        git push origin gh-pages
        Write-Log "Successfully deployed to GitHub Pages!"
    } else {
        Write-Log "No changes to deploy."
    }

    # Cleanup worktree
    Set-Location $PROJECT_DIR
    git worktree remove $TMPDIR 2>$null

} catch {
    Write-Log "Error during deployment: $_"
    Set-Location $PROJECT_DIR
    if (Test-Path $TMPDIR) {
        Remove-Item -Path $TMPDIR -Recurse -Force 2>$null
    }
    throw
}

Write-Log "Done."

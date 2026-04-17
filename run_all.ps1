<#
run_all.ps1 — one-command PowerShell runner for the project

This script will:
- detect a Python executable (prefers `python` on PATH)
- install requirements from requirements.txt
- run generate_data.py and sql_analysis.py
#>

Set-StrictMode -Version Latest

# Choose Python: prefer `python`, then `python3`, else fallback path (edit if needed)
if (Get-Command python -ErrorAction SilentlyContinue) {
    $py = "python"
} elseif (Get-Command python3 -ErrorAction SilentlyContinue) {
    $py = "python3"
} else {
    # Edit the path below if your Python is installed elsewhere
    $py = "C:/Users/msfai/AppData/Local/Python/pythoncore-3.14-64/python.exe"
}

Write-Host "Using Python:" $py

$root = $PSScriptRoot

Write-Host "Installing dependencies from requirements.txt..."
& $py -m pip install -r (Join-Path $root 'requirements.txt')

Write-Host "Running data generator..."
& $py (Join-Path $root 'generate_data.py')

Write-Host "Running analysis..."
& $py (Join-Path $root 'sql_analysis.py')

Write-Host "\nFinished. Outputs created in: $root"
Write-Host " - transcription_data.csv"
Write-Host " - transcription.db"
Write-Host " - query_results.pkl"

Write-Host "If you hit an 'execution policy' error, run: Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass"

# UTF-8 PowerShell script. Run from the HW3 project directory.
param(
    [string]$Question = "Find the category with the highest total revenue and its highest-revenue region.",
    [string]$Image = "data-analysis-agent:hw3"
)
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Push-Location $root
try {
    if (-not (Test-Path ".env")) { throw "Copy .env.example to .env first." }
    New-Item -ItemType Directory -Path "logs" -Force | Out-Null
    podman run --rm --env-file .env -e OLLAMA_BASE_URL=http://host.containers.internal:11434 -v "${PWD}/logs:/app/logs" `
        $Image --mode enhanced --csv data/sample_sales.csv --question $Question --trace-file logs/ollama_podman_trace.json
    exit $LASTEXITCODE
} finally { Pop-Location }

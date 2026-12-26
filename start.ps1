# Starts V2 only. Data stays in DocuMind-AI-v2\data.
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$env:DOCUMIND_DATA_DIR = "$root\data"

Set-Location "$root\backend"
if (-not (Test-Path .venv)) { py -3.11 -m venv .venv; if (-not $?) { throw 'Python 3.11 is required.' } }
.\.venv\Scripts\python.exe -m pip install -q -r requirements.txt
if ($LASTEXITCODE) { throw 'pip install failed.' }
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
Start-Process .\.venv\Scripts\python.exe '-m uvicorn app.main:app --host 127.0.0.1 --port 8002'

Set-Location "$root\frontend"
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
if (-not (Test-Path node_modules)) { npm ci; if ($LASTEXITCODE) { throw 'npm ci failed.' } }
npm run dev -- --port 5174 --strictPort

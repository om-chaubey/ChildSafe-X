$ErrorActionPreference = 'Stop'
$projectDirectory = $PSScriptRoot
$workspaceDirectory = Split-Path (Split-Path $projectDirectory -Parent) -Parent
$localPackages = Join-Path $workspaceDirectory '.build\prototype-deps'
$bundledPython = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$venvPython = Join-Path $projectDirectory 'backend\.venv\Scripts\python.exe'
if (Test-Path -LiteralPath $venvPython) { $projectPython = $venvPython }
elseif ((Test-Path -LiteralPath $localPackages) -and (Test-Path -LiteralPath $bundledPython)) { $projectPython = $bundledPython; $env:PYTHONPATH = $localPackages }
else { $projectPython = (Get-Command python -ErrorAction Stop).Source }
$env:PYTHONIOENCODING = 'utf-8'
Set-Location -LiteralPath (Join-Path $projectDirectory 'backend')
Write-Host 'Open http://127.0.0.1:8017 in your browser. Teachers can configure optional online AI.'
Write-Host 'Local demo logins are created in backend/var/DEMO_LOGINS.txt after startup.'
Write-Host 'Use OPEN_OFFLINE_DEMO.cmd to force offline responses.'
Write-Host 'Press Ctrl+C to stop.'
& $projectPython -m uvicorn app.main:app --host 127.0.0.1 --port 8017 --no-access-log

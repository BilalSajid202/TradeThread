$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '..')
if (!(Test-Path web/.stage-build/out/index.html)) { & .\infra\build-web.ps1 }
& .\infra\provision.ps1
if (Get-NetTCPConnection -State Listen -LocalPort 9443 -ErrorAction SilentlyContinue) {throw "Port 9443 in use"}
$python=(Resolve-Path '.venv\Scripts\python.exe').Path
$process=Start-Process -WindowStyle Hidden -FilePath $python -ArgumentList '-m','infra.gateway' -WorkingDirectory (Get-Location).Path -RedirectStandardOutput .staging/service.out -RedirectStandardError .staging/service.err -PassThru
$process.Id | Set-Content -Encoding ascii .staging/service.pid
.venv\Scripts\python.exe -m infra.check
if ($LASTEXITCODE -ne 0) { throw 'Staging health check failed. Inspect .staging/service.err' }

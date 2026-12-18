$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '..')
if (Test-Path .staging/service.pid) {
  $serviceId=[int](Get-Content .staging/service.pid)
  $service=Get-CimInstance Win32_Process -Filter "ProcessId=$serviceId"
  if ($service) {
    if ($service.CommandLine -notmatch '-m infra\.gateway' -or $service.ExecutablePath -ne (Resolve-Path '.venv\Scripts\python.exe').Path) {throw "Unrelated process. No changes made."}
    Get-CimInstance Win32_Process -Filter "ParentProcessId=$serviceId" | Where-Object {$_.CommandLine -match '-m infra\.gateway'} | ForEach-Object { Stop-Process -Id $_.ProcessId }
    Stop-Process -Id $serviceId -ErrorAction SilentlyContinue
  }
}
docker compose -f infra/compose.yaml stop database

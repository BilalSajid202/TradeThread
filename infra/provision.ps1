$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$private=Join-Path (Get-Location) '.staging'
New-Item -ItemType Directory -Force -Path $private | Out-Null
if ((Get-Item -Force -LiteralPath $private).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected staging link' }
$sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
icacls.exe $private /inheritance:r /grant:r "*${sid}:(OI)(CI)F" | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Could not restrict staging credentials' }
.venv\Scripts\python.exe -m infra.provision
if ($LASTEXITCODE -ne 0) { throw 'Staging setup failed' }

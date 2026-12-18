$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '..\web')
$build=Join-Path (Get-Location) '.stage-build'
New-Item -ItemType Directory -Force $build | Out-Null
Copy-Item -LiteralPath app -Destination $build -Recurse -Force
Copy-Item -LiteralPath package.json,tsconfig.json -Destination $build -Force
Set-Content -Path "$build\next.config.mjs" -Encoding ascii -Value "export default { output:'export', devIndicators:false };"
$env:NEXT_TELEMETRY_DISABLED='1'
& .\node_modules\.bin\next.cmd build .stage-build --webpack
if ($LASTEXITCODE -ne 0) { throw 'Web build failed' }

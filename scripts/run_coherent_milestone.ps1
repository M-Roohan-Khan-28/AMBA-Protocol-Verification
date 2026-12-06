param(
  [Parameter(Mandatory=$true)][string]$OutputDir,
  [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ExpectedEnvironmentSha,
  [string]$Python='C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe'
)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$out=[IO.Path]::GetFullPath($OutputDir)
if(Test-Path -LiteralPath $out){throw 'Use an unused output directory'}
New-Item -ItemType Directory -Path $out | Out-Null
New-Item -ItemType Directory -Path (Join-Path $out 'tmp') | Out-Null
$env:TEMP=Join-Path $out 'tmp';$env:TMP=$env:TEMP
$env:PYTHONOPTIMIZE='0';$env:PYTHONDONTWRITEBYTECODE='1'
$env:GIT_OPTIONAL_LOCKS='0'
$vendor=Join-Path $PSScriptRoot 'alu_executor\scripts'
$dependency=Join-Path $out 'executor';$adapter=Join-Path $out 'integration';$full=Join-Path $out 'full'
& $Python -B (Join-Path $vendor 'observe_execution.py') --output $dependency --cwd $root --budget 180 -- $Python -B (Join-Path $vendor 'soc_runner.py') qualification --output-dir $dependency --existing-output
if($LASTEXITCODE -ne 0){throw 'Executor prerequisite failed; dependent runs NOT RUN'}
& $Python -B (Join-Path $PSScriptRoot 'run_coherent_owned.py') --qualify --output $adapter --expected-env-sha $ExpectedEnvironmentSha --executor-qualification $dependency
if($LASTEXITCODE -ne 0){throw 'Coherent integration prerequisite failed; HDL NOT RUN'}
& $Python -B (Join-Path $PSScriptRoot 'run_coherent_owned.py') --output $full --expected-env-sha $ExpectedEnvironmentSha --qualification-json $adapter
if($LASTEXITCODE -ne 0){throw 'Required Coherent inventory failed or was incomplete'}
Write-Output 'COHERENT_MILESTONE_ACCEPTED executor=32 complete_required_inventory=true'

param(
    [Parameter(Mandatory=$true)][string]$Repository,
    [Parameter(Mandatory=$true)][string]$RunRoot,
    [Parameter(Mandatory=$true)][string]$ExpectedRevision,
    [string]$Python='C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe'
)
$ErrorActionPreference='Stop'
if (Test-Path -LiteralPath $RunRoot) { throw 'Choose an unused output directory' }
$Repository=(Resolve-Path -LiteralPath $Repository).Path
$observed=(& git --no-optional-locks -C $Repository rev-parse HEAD).Trim()
if ($LASTEXITCODE -ne 0 -or $observed -ne $ExpectedRevision) { throw 'Revision mismatch' }
$dirty=& git --no-optional-locks -C $Repository status --porcelain
if ($LASTEXITCODE -ne 0 -or $dirty) { throw 'Require clean source' }
& git --no-optional-locks -C $Repository symbolic-ref -q HEAD
if ($LASTEXITCODE -eq 0) { throw 'Require detached source' }
$null=New-Item -ItemType Directory -Path $RunRoot
$null=New-Item -ItemType Directory -Path (Join-Path $RunRoot 'tmp'),(Join-Path $RunRoot 'records')
$env:TEMP=Join-Path $RunRoot 'tmp'; $env:TMP=$env:TEMP
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONOPTIMIZE='0'; $env:GIT_OPTIONAL_LOCKS='0'; $env:GIT_NO_LAZY_FETCH='1'
$utf8=[Text.UTF8Encoding]::new($false)
function Invoke-Gate([string]$Name,[string[]]$Arguments) {
    $intent=@{command=@($Python)+$Arguments;cwd=$Repository;revision=$ExpectedRevision;started_utc=[DateTime]::UtcNow.ToString('o')}
    [IO.File]::WriteAllText((Join-Path $RunRoot "records\$Name-intent.json"),($intent|ConvertTo-Json -Depth 8),$utf8)
    $clock=[Diagnostics.Stopwatch]::StartNew()
    & $Python @Arguments > (Join-Path $RunRoot "records\$Name-console.log") 2>&1
    $code=$LASTEXITCODE; $clock.Stop()
    $exit=@{outer_exit=$code;elapsed_seconds=$clock.Elapsed.TotalSeconds;finished_utc=[DateTime]::UtcNow.ToString('o')}
    [IO.File]::WriteAllText((Join-Path $RunRoot "records\$Name-exit.json"),($exit|ConvertTo-Json),$utf8)
    Write-Output "$Name actual outer exit=$code elapsed=$($clock.Elapsed.TotalSeconds)"
    if ($code -ne 0) { throw "$Name failed; dependent gates NOT RUN. Inspect preserved records." }
}
Push-Location $Repository
try {
    $executor=Join-Path $RunRoot 'executor'
    Invoke-Gate 'executor' @('-B',"$Repository\scripts\alu_executor\scripts\observe_execution.py",'--output',$executor,'--cwd',$Repository,'--budget','180','--',$Python,'-B',"$Repository\scripts\alu_executor\scripts\soc_runner.py",'qualification','--output-dir',$executor,'--existing-output')
    $adapter=Join-Path $RunRoot 'adapter'
    Invoke-Gate 'adapter' @('-B',"$Repository\scripts\run_alu_owned.py",'--output',$adapter,'--expected-env-sha',$ExpectedRevision,'--qualify','--executor-qualification',$executor)
    Invoke-Gate 'smoke' @('-B',"$Repository\scripts\run_alu_owned.py",'--output',"$RunRoot\smoke",'--expected-env-sha',$ExpectedRevision,'--qualification-json',$adapter,'--select','smoke')
    Invoke-Gate 'full' @('-B',"$Repository\scripts\run_alu_owned.py",'--output',"$RunRoot\full",'--expected-env-sha',$ExpectedRevision,'--qualification-json',$adapter)
    Write-Output 'ALU_REPRODUCTION_COMPLETE: inspect external observation and all required results'
} finally { Pop-Location }

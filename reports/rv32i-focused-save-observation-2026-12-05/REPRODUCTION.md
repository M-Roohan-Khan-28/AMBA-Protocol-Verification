# Reproduction and exact observed command

No newly accepted qualification exists at `8becb65f9944ae459c2024f9ead5927a58534d0a`. The observed focused execution failed. Do not rerun it automatically to seek a preferred result.

## Highest accepted scope: retained 16 + 4 prerequisites

The following single PowerShell invocation reproduces the previously executed and accepted 16 prelaunch and 4 controller controls at the explicit prior published revision. Use pre-existing clean LF checkouts and an unused USB output directory. The underlying commands passed previously; this guarded recipe was not executed again in this task. The current exact-byte reuse is documented in INPUT_PRECHECK.json. The accepted 32-case executor bundle is read, not rerun.

```powershell
& {
  $ErrorActionPreference = 'Stop'
  $a = $env:AMBA_CHECKOUT; $s = $env:SOC_CHECKOUT; $o = $env:FRESH_OUTPUT
  if ((git -C $a --no-optional-locks rev-parse HEAD) -ne 'af929563f18c117f8cce6e71f6c730c61fb2a24e') { throw 'AMBA revision mismatch' }
  if ((git -C $s --no-optional-locks rev-parse HEAD) -ne '4c50d2236e4a38057d9145457f3bb2c1a81ee1d5') { throw 'SoC revision mismatch' }
  if ((git -C $a --no-optional-locks status --porcelain) -or (git -C $s --no-optional-locks status --porcelain)) { throw 'Dirty source checkout' }
  if ((Get-FileHash "$a\scripts\run_rv32_soc.py" -Algorithm SHA256).Hash.ToLower() -ne 'd993c8c177e5fc82eff08efa13044a34acf9184aed1dad12c32534353e7c053e') { throw 'AMBA measured bytes mismatch' }
  New-Item -ItemType Directory $o -ErrorAction Stop | Out-Null
  New-Item -ItemType Directory "$o\temp" | Out-Null
  $env:TEMP="$o\temp"; $env:TMP=$env:TEMP; $env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONOPTIMIZE='0'
  $py='C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe'
  $bundle="$a\reports\rv32i-prelaunch-receipt-retention-2026-12-04\raw\reused-soc-executor-bundle"
  & $py -B "$a\scripts\qualify_prelaunch_git_reporting.py" --soc-root $s --qualification-json "$bundle\results.json" --output "$o\prelaunch"
  if ($LASTEXITCODE -ne 0) { throw 'Prelaunch controls failed' }
  & $py -B "$a\scripts\qualify_rv32_controller_controls.py" --soc-root $s --qualification-dir $bundle --output "$o\controller"
  if ($LASTEXITCODE -ne 0) { throw 'Controller controls failed' }
}
```

## Exact new observed invocation ? failed, destinations already used

The runner was clean at `8becb65f9944ae459c2024f9ead5927a58534d0a`. All paths below name preserved inputs/outputs. The original enclosing owner was reused with its exact recorded SHA-256; a copy is provided in tools/. The source of the small same-process wrapper and observer is committed at the tested revision. This command is historical evidence, not an instruction to overwrite or retry these destinations.

```powershell
$t='D:\rk-soc-261130-9d6c42\observed-focused-20261205-d2a6ee'
$a="$t\amba"
$s='D:\rk-soc-261130-9d6c42\controller-acceptance-20261130-6e9c76\soc-locked'
$h='D:\rk-soc-261130-9d6c42\prelaunch-receipt-20261204-2014\stage2-existing-failure-reporting-01\command_failure_and_journal_ack'
$py='C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe'
$env:TEMP="$t\temp"; $env:TMP=$env:TEMP
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONOPTIMIZE='0'
$env:GIT_OPTIONAL_LOCKS='0'; $env:GIT_NO_LAZY_FETCH='1'
& $py -B 'D:\rk-soc-261130-9d6c42\enclosing-close-20261203-7812a7\run_bounded_command.py' --soc $s --cwd $a --output "$t\focused-outer-01" --seconds 180 -- $py -B "$a\scripts\observe_rv32_focused_controls.py" --soc-root $s --output "$t\focused-01" --old-qualifier 'D:\rk-soc-261130-9d6c42\failure-qualifier-20261204-edc6df\old_qualifier.py' --historical-results "$h\results.json" --historical-log "$h\worker.log"
# Actual observed qualifier/outer exits: 1 / 1. No dependent stage launched.
```

Original bounds remain 5 seconds for each persistence acceptance and 180 seconds for the enclosing focused run. No diagnostic output changes the measured report payload or its deadline.

# Reproduction scopes

No accepted complete qualification exists at candidate `2df17d09159f200d77bec4f80b1d1f2ef038d4e7`. The current run's 12 labels are candidate-only because its report ACK failed. Do not automatically rerun it to seek a preferred outcome.

The highest previously accepted AMBA prerequisite scope is the 16 prelaunch and 4 controller controls. This single PowerShell invocation uses clean pre-existing checkouts with explicit revision and byte checks, fresh output directories and the published reused executor bundle. Set AMBA_CHECKOUT and SOC_CHECKOUT to those checkouts and FRESH_OUTPUT to an unused USB directory; do not change a working checkout containing other work. AMBA must be materialized with core.autocrlf=false to reproduce its measured LF bytes.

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

Those underlying commands were executed and accepted in the preceding report; this revision/byte-guarded recipe was documented here, not rerun in this task. It is not a claim of current candidate qualification.

The exact candidate launch, argv, cwd, 180-second outer bound, native identities, exits and finalization result are in `raw/focused-outer-02/supervision.json`. Its two source checks must be candidate `2df17d09159f200d77bec4f80b1d1f2ef038d4e7` and the unchanged SoC lock above. The task used:

```powershell
$py='C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe'
$t='D:\rk-soc-261130-9d6c42\failure-qualifier-20261204-edc6df'
$a="$t\amba"
$s='D:\rk-soc-261130-9d6c42\controller-acceptance-20261130-6e9c76\soc-locked'
$h='D:\rk-soc-261130-9d6c42\prelaunch-receipt-20261204-2014\stage2-existing-failure-reporting-01\command_failure_and_journal_ack'
& $py -B 'D:\rk-soc-261130-9d6c42\enclosing-close-20261203-7812a7\run_bounded_command.py' --soc $s --cwd $a --output "$t\focused-outer-02" --seconds 180 -- $py -B "$a\scripts\qualify_rv32_failure_controls.py" --soc-root $s --output "$t\focused-02" --old-qualifier "$t\old_qualifier.py" --historical-results "$h\results.json" --historical-log "$h\worker.log"
```

These destinations already contain preserved evidence. The enclosing wrapper is also copied byte-for-byte under `tools/`. Any future authorized attempt needs unused output paths, exact input hashes and separate evidence; none is authorized by this report itself.
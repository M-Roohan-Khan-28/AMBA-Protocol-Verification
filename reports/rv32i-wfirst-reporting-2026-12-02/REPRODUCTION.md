# Reproduction — highest qualified current scope

At AMBA `446d531c0dcfc541bd8172aff830f9a7a79b05bd` and SoC/executor `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`, the three synthetic reporting controls and four actual targeted controller controls passed. The complete affected controller qualification failed; the W-first and 25-entry runs were NOT RUN. The earlier [assertion diagnostic](../rv32i-controller-close-observation-2026-12-02/REPRODUCTION.md) remains separate historical passing evidence.

Use a fresh short USB task directory, clean detached source checkouts at the full SHAs above, and Git `-c core.autocrlf=false -c core.longpaths=true` on every checkout. No new full clone is needed if linked worktrees have the required objects. Copy `run_bounded_command.py` from this immutable evidence report to the external task directory before detaching the source. Follow the [external-bundle preparation and SHA-256 check](../rv32i-controller-ack-closeout-2026-12-02/REPRODUCTION.md), using the bundle and source map from `b196176ed49272a8207cc4045aef95d666bbc147`. `PROVENANCE.json` records the exact expected bundle/input hashes. Verify them before execution.

The highest current successful actual scope was the four targeted controller controls, with native qualifier and enclosing wrapper exits 0, no HDL. This is the exact command shape used; select fresh unused output paths, and require the source HEADs and clean status as shown:

```powershell
$ErrorActionPreference = 'Stop'
$task = 'D:\rk-soc-261130-9d6c42\wfirst-reproduce-new'
$amba = Join-Path $task 'amba'
$soc = 'D:\rk-soc-261130-9d6c42\controller-acceptance-20261130-6e9c76\soc-locked'
$bundle = 'D:\rk-soc-261130-9d6c42\controller-ack-correction-20261202-c3ad11\reproduction-inputs\b196176ed49272a8207cc4045aef95d666bbc147\qualification-bundle'
$py = 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe'
$env:TEMP = Join-Path $task 'temp'
$env:TMP = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONOPTIMIZE = '0'
$env:GIT_OPTIONAL_LOCKS = '0'
$env:GIT_NO_LAZY_FETCH = '1'
foreach ($item in @(@{path=$amba;sha='446d531c0dcfc541bd8172aff830f9a7a79b05bd'},@{path=$soc;sha='4c50d2236e4a38057d9145457f3bb2c1a81ee1d5'})) {
  $h = git -c core.autocrlf=false -c core.longpaths=true -C $item.path rev-parse HEAD
  if ($LASTEXITCODE -ne 0 -or $h -ne $item.sha) { throw 'Source lock mismatch' }
  $dirty = git -c core.autocrlf=false -c core.longpaths=true -C $item.path status --porcelain
  if ($LASTEXITCODE -ne 0 -or $dirty) { throw 'Source checkout not clean' }
}
& $py -B (Join-Path $task 'run_bounded_command.py') --soc $soc --cwd $amba --output (Join-Path $task 'targeted-supervision') --seconds 180 -- $py -B (Join-Path $amba 'scripts\qualify_rv32_controller_controls.py') --soc-root $soc --qualification-dir $bundle --output (Join-Path $task 'targeted-controls')
if ($LASTEXITCODE -ne 0) { throw 'Targeted controls failed or were incomplete' }
```

The synthetic reporting qualification ran separately with `& $py -B <amba>/scripts/qualify_rv32_failure_reporting.py --soc-root <soc> --output <fresh-output>`, with actual qualifier exit 0 and three synthetic case worker exits 1. Its controlled missing ACKs do not qualify native cleanup.

The complete controller command ran once using the same guarded command, with `--output complete-supervision --seconds 180`, child `scripts/qualify_rv32_controller.py --soc-root ... --qualification-dir ... --output controller-qualification`. See `complete-supervision/supervision.json` for the exact executed argv and receipt. It returned 1 and remains blocked at `existing_journal_controls`. Do not automatically rerun it unchanged. `wfirst_diagnostic.py` is prepared and syntax checked, but unexecuted; no HDL launch is authorized by this reproduction guide.

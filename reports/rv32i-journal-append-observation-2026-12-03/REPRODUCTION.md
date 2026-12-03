# Reproduction scopes

The highest successfully qualified new group is the **4/4 unmodified production journal group**, observed inside the complete controller qualification. The complete five-group gate itself failed. Do not chain another controller/HDL run automatically.

Use AMBA source `446d531c0dcfc541bd8172aff830f9a7a79b05bd` and SoC/executor `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`, clean detached checkouts with `core.autocrlf=false`, `core.longpaths=true`. Prefer existing linked worktrees. Verify the external qualification bundle/source map as in the [corrected reproduction guide](../rv32i-controller-ack-closeout-2026-12-02/REPRODUCTION.md). Copy the report's diagnostic/guard helpers outside the source checkout before detaching. Verify bytes using `MANIFEST.sha256` and `PRECHECK.json`. Use a fresh task and TEMP directory on USB.

The following command reproduces the successful production journal-group scope under the same locked 90-second owned enclosure; the original group command, literal argv, actual 0 exit and complete receipt are in `controller-qualification/qualification.json` under `existing_journal_controls`. This standalone guard form is a reproduction command, not an additional already-executed qualification. All four fixtures retain eight-second bounds, five-second append/cleanup/finalization semantics. Use only after a fresh separately scoped authorization if reproducing; no unchanged failed-complete-gate retry is implied.

```powershell
$ErrorActionPreference = 'Stop'
$task = 'D:\rk-soc-261130-9d6c42\journal-reproduce-new'
$amba = Join-Path $task 'amba'
$soc = 'D:\rk-soc-261130-9d6c42\controller-acceptance-20261130-6e9c76\soc-locked'
$py = 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe'
$env:TEMP = Join-Path $task 'temp'
$env:TMP = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONOPTIMIZE = '0'
$env:GIT_OPTIONAL_LOCKS = '0'
$env:GIT_NO_LAZY_FETCH = '1'
foreach ($entry in @(@{path=$amba;sha='446d531c0dcfc541bd8172aff830f9a7a79b05bd'},@{path=$soc;sha='4c50d2236e4a38057d9145457f3bb2c1a81ee1d5'})) {
  $h = git -c core.autocrlf=false -c core.longpaths=true -C $entry.path rev-parse HEAD
  if ($LASTEXITCODE -ne 0 -or $h -ne $entry.sha) { throw 'Source revision mismatch' }
  $dirty = git -c core.autocrlf=false -c core.longpaths=true -C $entry.path status --porcelain
  if ($LASTEXITCODE -ne 0 -or $dirty) { throw 'Source tree not clean' }
}
& $py -B (Join-Path $task 'run_bounded_command.py') --soc $soc --cwd $amba --output (Join-Path $task 'journal-supervision-new') --seconds 90 -- $py -B (Join-Path $amba 'scripts\qualify_run_journal.py') --soc-root $soc --output (Join-Path $task 'journal-group-new')
if ($LASTEXITCODE -ne 0) { throw 'Journal group failed or was incomplete' }
$q = Get-Content -LiteralPath (Join-Path $task 'journal-group-new\qualification.json') -Raw | ConvertFrom-Json
if ($q.qualifier_exit -ne 0 -or $q.counts.PASS -ne 4 -or $q.counts.FAIL -ne 0 -or $q.counts.'NOT RUN' -ne 0) { throw 'Journal group inventory mismatch' }
```

The one focused diagnostic actually ran with `& $py -B (Join-Path $task 'run_one_incomplete.py') --soc-root $soc --output (Join-Path $task 'focused-incomplete')`. It observed native exit 75 and parent/shell exit 0; all six bounded operations accepted. These are consumed paths in the task `journal-20261203-d0b7e6`; choose fresh output names. The raw observations are recorded in `focused-incomplete/qualification.json`. This result is not a native cause diagnosis of the historical rejection. The complete qualifier's failed command and outer receipt are recorded independently in `complete-supervision/supervision.json`. That run remains exit 1 (2 PASS, 1 INCOMPLETE, 2 NOT RUN). W-first and the full inventory were NOT RUN.

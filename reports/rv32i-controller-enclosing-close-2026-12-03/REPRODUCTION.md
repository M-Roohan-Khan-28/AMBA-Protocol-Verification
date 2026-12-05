# Reproduction scope

The highest successfully accepted scope in this observed gate was the **production journal group: 4/4 PASS**, command exit 0. The enclosing five-group gate failed later in `unconfirmed`, before that mode launched its worker. This command reproduces only the accepted journal group and does not claim the full controller gate passed.

Tested pins: AMBA `446d531c0dcfc541bd8172aff830f9a7a79b05bd`; SoC `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`; inventory `e848f1109b332e7fe7e3a2f26813bc71ac06877f`. Use a new, unused output path under the USB task workspace. Python was `Python 3.14.3`; source hashes are in [source-inputs.json](source-inputs.json) and [POSTCHECK.json](POSTCHECK.json).

```powershell
$ErrorActionPreference = 'Stop'
$task = 'D:\rk-soc-261130-9d6c42\enclosing-close-20261203-7812a7'
$amba = Join-Path $task 'amba'
$soc = 'D:\rk-soc-261130-9d6c42\controller-acceptance-20261130-6e9c76\soc-locked'
$py = 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe'
$env:TEMP = Join-Path $task 'temp'
$env:TMP = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONOPTIMIZE = '0'
$env:GIT_OPTIONAL_LOCKS = '0'
$env:GIT_NO_LAZY_FETCH = '1'
$ambaHead = git --no-optional-locks -C $amba rev-parse HEAD
$socHead = git --no-optional-locks -C $soc rev-parse HEAD
if ($ambaHead -ne '446d531c0dcfc541bd8172aff830f9a7a79b05bd' -or $socHead -ne '4c50d2236e4a38057d9145457f3bb2c1a81ee1d5') { throw 'Source lock mismatch' }
$out = Join-Path $task 'journal-group-reproduce-new'
$supervision = Join-Path $task 'journal-group-reproduce-supervision-new'
& $py -B (Join-Path $task 'run_bounded_command.py') --soc $soc --cwd $amba --output $supervision --seconds 90 -- $py -B (Join-Path $amba 'scripts\qualify_run_journal.py') --output $out --soc-root $soc
if ($LASTEXITCODE -ne 0) { throw 'Production journal group failed or was incomplete' }
$q = Get-Content -LiteralPath (Join-Path $out 'qualification.json') -Raw | ConvertFrom-Json
if ($q.qualifier_exit -ne 0 -or $q.counts.PASS -ne 4 -or $q.counts.FAIL -ne 0 -or $q.counts.'NOT RUN' -ne 0) { throw 'Journal group inventory mismatch' }
```

The full observed gate launch, including the five-group observer and its original exit 1, is preserved verbatim in `raw/LAUNCH.json`; it is evidence of the failed observed attempt, not an endorsement to repeat unchanged.

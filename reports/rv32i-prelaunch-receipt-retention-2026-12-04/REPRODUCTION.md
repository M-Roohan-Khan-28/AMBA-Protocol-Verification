# Reproduce the highest accepted scope

This reproduces the **16 focused prelaunch controls** and the **4 existing actual controller acceptance controls** at corrected runner `d993c8c177e5fc82eff08efa13044a34acf9184aed1dad12c32534353e7c053e`, SoC lock `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`, and inventory `e848f1109b332e7fe7e3a2f26813bc71ac06877f`. It does not reproduce a complete five-group gate. Use a clean checkout of the AMBA evidence revision, a clean SoC checkout at its lock, and fresh output directories. The qualification input bundle is included in `raw/reused-soc-executor-bundle/`.

```powershell
$ErrorActionPreference = 'Stop'
$amba = 'D:\rk-soc-261130-9d6c42\journal-20261203-d0b7e6\amba'
$soc = 'D:\rk-soc-261130-9d6c42\controller-acceptance-20261130-6e9c76\soc-locked'
$bundle = Join-Path $amba 'reports\rv32i-prelaunch-receipt-retention-2026-12-04\raw\reused-soc-executor-bundle'
$task = 'D:\rk-soc-261130-9d6c42\prelaunch-receipt-20261204-2014'
$py = 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe'
$env:TEMP = Join-Path $task 'temp'
$env:TMP = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONOPTIMIZE = '0'
$env:GIT_OPTIONAL_LOCKS = '0'
$env:GIT_NO_LAZY_FETCH = '1'
if ((git -C $soc --no-optional-locks rev-parse HEAD) -ne '4c50d2236e4a38057d9145457f3bb2c1a81ee1d5') { throw 'SoC lock mismatch' }
$tag = Get-Date -Format 'yyyyMMdd-HHmmss'
$preOut = Join-Path $task "reproduce-prelaunch-$tag"
$controllerOut = Join-Path $task "reproduce-controller-controls-$tag"
& $py -B (Join-Path $amba 'scripts\qualify_prelaunch_git_reporting.py') --soc-root $soc --qualification-json (Join-Path $bundle 'results.json') --output $preOut
if ($LASTEXITCODE -ne 0) { throw 'Prelaunch reporting controls failed' }
& $py -B (Join-Path $amba 'scripts\qualify_rv32_controller_controls.py') --soc-root $soc --qualification-dir $bundle --output $controllerOut
if ($LASTEXITCODE -ne 0) { throw 'Controller acceptance controls failed' }
```

The output directories must be new. The separate failure-reporting control attempt is preserved as a blocker and is intentionally not hidden by this reproduction command. It must be diagnosed before Stage 3 can run.

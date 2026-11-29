# Actual commands and reproduction

Every output directory below was fresh for its recorded execution. Existing outputs must never be reused.

## native-instrumented

Actual cwd: `D:\rk-alu-261129-3b13c9\cleanup-261129-f612a7\repo`; outer command bound: `60.0` seconds.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\cleanup-261129-f612a7\native-instrumented' '--select' 'focus-ready-delayed-persistence'
```

## reporting-focused

Actual cwd: `D:\rk-alu-261129-3b13c9\cleanup-261129-f612a7\repo`; outer command bound: `90.0` seconds.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\cleanup-261129-f612a7\reporting-focused' '--select' 'focus-ready-cleanup-deadline' 'focus-ready-delayed-persistence' 'focus-missing-readiness' 'native-cleanup-reporting-guard' 'failure-finalization'
```

## reporting-controls

Actual cwd: `D:\rk-alu-261129-3b13c9\cleanup-261129-f612a7\repo`; outer command bound: `90.0` seconds.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\cleanup-261129-f612a7\reporting-controls' '--select' 'native-cleanup-reporting-guard' 'failure-finalization'
```

## candidate-predicates

Actual cwd: `D:\rk-alu-261129-3b13c9\cleanup-261129-f612a7\repo`; outer command bound: `120.0` seconds.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_alu_runner.py' '--output' 'D:\rk-alu-261129-3b13c9\cleanup-261129-f612a7\candidate-predicates'
```

## Fresh detached reproduction

Run only after the lifecycle/predicate prerequisites pass; stop at the first failure. No simulator is invoked by this selection.

```powershell
$env:PYTHONOPTIMIZE = '0'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:TEMP = 'D:\NEW-CLEANUP-WORKSPACE\tmp'
$env:TMP = $env:TEMP
New-Item -ItemType Directory -Path $env:TEMP -ErrorAction Stop | Out-Null
git -c core.longpaths=true -c core.autocrlf=false clone --no-checkout https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification.git D:\NEW-CLEANUP-WORKSPACE\source
git -c core.longpaths=true -c core.autocrlf=false -C D:\NEW-CLEANUP-WORKSPACE\source checkout --detach a0e7b6dcb5b0af9786edf66b10979587f134320f
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' -B D:\NEW-CLEANUP-WORKSPACE\source\scripts\qualify_process_lifecycle.py --output D:\NEW-CLEANUP-WORKSPACE\candidate-lifecycle
if ($LASTEXITCODE -ne 0) { throw 'Lifecycle prerequisite failed; stop' }
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' -B D:\NEW-CLEANUP-WORKSPACE\source\scripts\qualify_alu_runner.py --output D:\NEW-CLEANUP-WORKSPACE\candidate-predicates
if ($LASTEXITCODE -ne 0) { throw 'Predicate prerequisite failed; stop' }
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' -B D:\NEW-CLEANUP-WORKSPACE\source\scripts\run_alu_uvm.py --expected-env-sha a0e7b6dcb5b0af9786edf66b10979587f134320f --output D:\NEW-CLEANUP-WORKSPACE\integrated-01 --select runner-qualification process-lifecycle-qualification
if ($LASTEXITCODE -ne 0) { throw 'Required selected gate failed or blocked; stop' }
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' -B D:\NEW-CLEANUP-WORKSPACE\source\scripts\run_alu_uvm.py --expected-env-sha a0e7b6dcb5b0af9786edf66b10979587f134320f --output D:\NEW-CLEANUP-WORKSPACE\integrated-02 --select runner-qualification process-lifecycle-qualification
if ($LASTEXITCODE -ne 0) { throw 'Required selected gate failed or blocked; stop' }
```

Use unused destinations. The placeholder paths are not an additional execution claim.

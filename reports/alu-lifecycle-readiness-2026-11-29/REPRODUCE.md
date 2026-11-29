# Commands and reproduction

Recorded working directory for every executed command below: `D:\rk-alu-261129-3b13c9\lifecycle-261129-b8c4e2\repo`. Relative `scripts/...` arguments resolve there.

These are the actual captured child-wrapper command arguments. Outer receipts/logs are retained under `outer/`; no missing command is reconstructed as executed.

## focus-01

Actual outer native exit: `1`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\lifecycle-261129-b8c4e2\focus-01' '--select' 'focus-pre-resume-persistence' 'focus-ready-terminate-error' 'focus-ready-cleanup-deadline' 'focus-cleanup-deadline-removal' 'focus-ready-delayed-persistence'
```

## focus-02

Actual outer native exit: `0`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\lifecycle-261129-b8c4e2\focus-02' '--select' 'focus-pre-resume-persistence' 'focus-ready-terminate-error' 'focus-ready-cleanup-deadline' 'focus-cleanup-deadline-removal' 'focus-ready-delayed-persistence'
```

## candidate-lifecycle

Actual outer native exit: `1`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\lifecycle-261129-b8c4e2\candidate-lifecycle'
```

## candidate-predicates

Actual outer native exit: `0`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_alu_runner.py' '--output' 'D:\rk-alu-261129-3b13c9\lifecycle-261129-b8c4e2\candidate-predicates'
```

## integrated-01

Actual outer native exit: `NOT RUN / unavailable`.

No actual command receipt is available; this run is NOT RUN or incomplete.

## integrated-02

Actual outer native exit: `NOT RUN / unavailable`.

No actual command receipt is available; this run is NOT RUN or incomplete.

## Fresh detached reproduction (not executed at these example paths)

**Prerequisite BLOCKED:** resolve and requalify the failed lifecycle readiness gate before attempting integrated qualification. Do not rerun this unchanged candidate hoping for a pass. The pinned example below identifies the recorded candidate; it is not a tested or authorized repeatability PASS command. A future correction requires its own exact source SHA and passing prerequisite evidence.

Choose unused USB paths. This command runs only the two lifecycle/predicate substeps; it does not launch a simulator or establish the full ALU milestone. Reproduce twice serially with different output directories and require both results and outer executions to succeed.

```powershell
$env:PYTHONOPTIMIZE = '0'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:TEMP = 'D:\NEW-LIFECYCLE-WORKSPACE\tmp'
$env:TMP = $env:TEMP
git -c core.longpaths=true -c core.autocrlf=false clone --no-checkout https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification.git D:\NEW-LIFECYCLE-WORKSPACE\source
git -c core.longpaths=true -c core.autocrlf=false -C D:\NEW-LIFECYCLE-WORKSPACE\source checkout --detach 2574f0051688bfc06c265899273c147663dfb840
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' -B D:\NEW-LIFECYCLE-WORKSPACE\source\scripts\run_alu_uvm.py --expected-env-sha 2574f0051688bfc06c265899273c147663dfb840 --output D:\NEW-LIFECYCLE-WORKSPACE\run-01 --select runner-qualification process-lifecycle-qualification
if ($LASTEXITCODE -ne 0) { throw 'Lifecycle selection failed or was blocked; stop' }
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' -B D:\NEW-LIFECYCLE-WORKSPACE\source\scripts\run_alu_uvm.py --expected-env-sha 2574f0051688bfc06c265899273c147663dfb840 --output D:\NEW-LIFECYCLE-WORKSPACE\run-02 --select runner-qualification process-lifecycle-qualification
if ($LASTEXITCODE -ne 0) { throw 'Second lifecycle selection failed or was blocked; stop' }
```

Create the new USB workspace and its `tmp` directory before setting TEMP/TMP. Do not reuse any old report/output or compiled library. The displayed example paths are placeholders and were not used for the recorded runs.

**Optimizer investigation, Questa/ModelSim, ALU smoke and the full regression remain separate, unexecuted work.**

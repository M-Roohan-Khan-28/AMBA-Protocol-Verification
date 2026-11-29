# Actual commands and reproduction

The following commands and working directories come from actual enclosing receipts. Their output paths already exist; do not reuse them.

## diagnostic-instrumented

Actual native outer exit: `0`.

Working directory: `D:\rk-alu-261129-3b13c9\persistence-261129-7a9c21\repo`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'D:\rk-alu-261129-3b13c9\persistence-261129-7a9c21\records\diagnostic.py' '--repo' 'D:\rk-alu-261129-3b13c9\persistence-261129-7a9c21\repo' '--output' 'D:\rk-alu-261129-3b13c9\persistence-261129-7a9c21\diagnostic-instrumented'
```

## old-ack-control

Actual native outer exit: `1`.

Working directory: `D:\rk-alu-261129-3b13c9\persistence-261129-7a9c21\repo`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\persistence-261129-7a9c21\old-ack-control' '--select' 'persistence-expiry-late'
```

## persistence-focused

Actual native outer exit: `0`.

Working directory: `D:\rk-alu-261129-3b13c9\persistence-261129-7a9c21\repo`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\persistence-261129-7a9c21\persistence-focused' '--select' 'persistence-fast-final' 'persistence-busy-final' 'persistence-expiry-late'
```

## persistence-focused-final

Actual native outer exit: `1`.

Working directory: `D:\rk-alu-261129-3b13c9\persistence-261129-7a9c21\repo`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\persistence-261129-7a9c21\persistence-focused-final' '--select' 'persistence-fast-final' 'persistence-busy-final' 'persistence-expiry-late' 'persistence-late-after-return'
```

## persistence-focused-clock

Actual native outer exit: `0`.

Working directory: `D:\rk-alu-261129-3b13c9\persistence-261129-7a9c21\repo`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\persistence-261129-7a9c21\persistence-focused-clock' '--select' 'persistence-fast-final' 'persistence-busy-final' 'persistence-expiry-late' 'persistence-late-after-return'
```

## candidate-lifecycle

Actual native outer exit: `1`.

Working directory: `D:\rk-alu-261129-3b13c9\persistence-261129-7a9c21\repo`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\persistence-261129-7a9c21\candidate-lifecycle'
```

## candidate-predicates

Actual native outer exit: `0`.

Working directory: `D:\rk-alu-261129-3b13c9\persistence-261129-7a9c21\repo`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_alu_runner.py' '--output' 'D:\rk-alu-261129-3b13c9\persistence-261129-7a9c21\candidate-predicates'
```

## integrated-01

Actual native outer exit: `NOT RUN`.

NOT RUN; no command is represented as executed.

## integrated-02

Actual native outer exit: `NOT RUN`.

NOT RUN; no command is represented as executed.

## Conditional fresh detached reproduction

Example paths below were not used for the recorded runs. Prepare a new USB workspace and `tmp` directory. If required qualification is blocked, resolve that blocker before a new attempt; do not repeat unchanged failing runs. These are lifecycle/predicate selections only.

```powershell
$env:PYTHONOPTIMIZE = '0'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:TEMP = 'D:\NEW-PERSISTENCE-WORKSPACE\tmp'
$env:TMP = $env:TEMP
git -c core.longpaths=true -c core.autocrlf=false clone --no-checkout https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification.git D:\NEW-PERSISTENCE-WORKSPACE\source
git -c core.longpaths=true -c core.autocrlf=false -C D:\NEW-PERSISTENCE-WORKSPACE\source checkout --detach 0d062232ffecdffd2b45c528e4aa88a1d8ade6a3
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' -B D:\NEW-PERSISTENCE-WORKSPACE\source\scripts\run_alu_uvm.py --expected-env-sha 0d062232ffecdffd2b45c528e4aa88a1d8ade6a3 --output D:\NEW-PERSISTENCE-WORKSPACE\integrated-01 --select runner-qualification process-lifecycle-qualification
if ($LASTEXITCODE -ne 0) { throw 'Required selected gate failed or was blocked; stop' }
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' -B D:\NEW-PERSISTENCE-WORKSPACE\source\scripts\run_alu_uvm.py --expected-env-sha 0d062232ffecdffd2b45c528e4aa88a1d8ade6a3 --output D:\NEW-PERSISTENCE-WORKSPACE\integrated-02 --select runner-qualification process-lifecycle-qualification
if ($LASTEXITCODE -ne 0) { throw 'Required selected gate failed or was blocked; stop' }
```

Optimizer investigation and the HDL milestone are separate tasks.

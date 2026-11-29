# Execution and reproduction boundary

**Current gate is BLOCKED by integrated persistence. Do not repeat the unchanged
integrated candidate hoping for PASS or increase the existing limits.**
The actual selected run used the fresh detached directory
`D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\detached`.
Standalone and targeted relative commands used the sibling `repo` directory.
These working directories are also recorded in every outer receipt.
A new correction must be qualified before two successful integrated selections
can establish repeatability. No future example below is claimed as executed.

# Commands and reproduction

These are the actual captured child-wrapper command arguments. Outer receipts/logs are retained under `outer/`; no missing command is reconstructed as executed.

## targeted-ready

Actual outer native exit: `1`.

Recorded working directory: `D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\repo`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\targeted-ready' '--select' 'focus-ready-cleanup-deadline'
```

## targeted-ready-v2

Actual outer native exit: `0`.

Recorded working directory: `D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\repo`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\targeted-ready-v2' '--select' 'focus-ready-cleanup-deadline'
```

## targeted-controls

Actual outer native exit: `1`.

Recorded working directory: `D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\repo`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\targeted-controls' '--select' 'focus-pre-resume-persistence' 'focus-ready-terminate-error' 'focus-cleanup-deadline-removal' 'focus-ready-delayed-persistence' 'focus-missing-readiness'
```

## targeted-missing-v3

Actual outer native exit: `0`.

Recorded working directory: `D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\repo`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\targeted-missing-v3' '--select' 'focus-missing-readiness'
```

## targeted-final

Actual outer native exit: `0`.

Recorded working directory: `D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\repo`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\targeted-final' '--select' 'focus-pre-resume-persistence' 'focus-ready-terminate-error' 'focus-ready-cleanup-deadline' 'focus-cleanup-deadline-removal' 'focus-ready-delayed-persistence' 'focus-missing-readiness'
```

## candidate-lifecycle

Actual outer native exit: `0`.

Recorded working directory: `D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\repo`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\candidate-lifecycle'
```

## candidate-predicates

Actual outer native exit: `0`.

Recorded working directory: `D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\repo`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_alu_runner.py' '--output' 'D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\candidate-predicates'
```

## integrated-01

Actual outer native exit: `1`.

Recorded working directory: `D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\detached`.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/run_alu_uvm.py' '--expected-env-sha' '47919c63e6e2d2de3c08b774e48f74ba413a830e' '--output' 'D:\rk-alu-261129-3b13c9\handshake-261129-cfb03a\integrated-01' '--select' 'runner-qualification' 'process-lifecycle-qualification'
```

## integrated-02

Actual outer native exit: `NOT RUN / unavailable`.

No actual command receipt is available; this run is NOT RUN or incomplete.

## Fresh detached reproduction (not executed at these example paths)

Choose unused USB paths. This command runs only the two lifecycle/predicate substeps; it does not launch a simulator or establish the full ALU milestone. These example commands are conditional future reproduction, not an instruction to retry a failed unchanged candidate. If a prerequisite is blocked, resolve it and qualify a new candidate first. Reproduce twice serially with different output directories and require both results and outer executions to succeed.

```powershell
$env:PYTHONOPTIMIZE = '0'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:TEMP = 'D:\NEW-LIFECYCLE-WORKSPACE\tmp'
$env:TMP = $env:TEMP
git -c core.longpaths=true -c core.autocrlf=false clone --no-checkout https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification.git D:\NEW-LIFECYCLE-WORKSPACE\source
git -c core.longpaths=true -c core.autocrlf=false -C D:\NEW-LIFECYCLE-WORKSPACE\source checkout --detach 47919c63e6e2d2de3c08b774e48f74ba413a830e
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' -B D:\NEW-LIFECYCLE-WORKSPACE\source\scripts\run_alu_uvm.py --expected-env-sha 47919c63e6e2d2de3c08b774e48f74ba413a830e --output D:\NEW-LIFECYCLE-WORKSPACE\run-01 --select runner-qualification process-lifecycle-qualification
if ($LASTEXITCODE -ne 0) { throw 'Lifecycle selection failed or was blocked; stop' }
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' -B D:\NEW-LIFECYCLE-WORKSPACE\source\scripts\run_alu_uvm.py --expected-env-sha 47919c63e6e2d2de3c08b774e48f74ba413a830e --output D:\NEW-LIFECYCLE-WORKSPACE\run-02 --select runner-qualification process-lifecycle-qualification
if ($LASTEXITCODE -ne 0) { throw 'Second lifecycle selection failed or was blocked; stop' }
```

Create the new USB workspace and its `tmp` directory before setting TEMP/TMP. Do not reuse any old report/output or compiled library. The displayed example paths are placeholders and were not used for the recorded runs.

**Optimizer investigation, Questa/ModelSim, ALU smoke and the full regression remain separate, unexecuted work.**

# Reproduce the recorded diagnostic; full recovery remains gated

The following is the **actual already-executed selected-smoke invocation**, preserved for reproduction.
Its output path now exists and must not be reused. Actual result: selected aggregate **1** and outer native
exit **1**, with confirmed owned-process completion. It stopped before UVM startup; no successful smoke
or full milestone is claimed.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'D:\rk-alu-261129-3b13c9\recovery-261129-c42e71\targeted-source\scripts\run_alu_uvm.py' '--output' 'D:\rk-alu-261129-3b13c9\recovery-261129-c42e71\smoke-01' '--expected-env-sha' '57c86c379966760fc05d56f8123c05625ef04943' '--select' 'smoke'
```

Source/runner/inventory: `57c86c379966760fc05d56f8123c05625ef04943`. DUT lock: `d87cb160e86f50f74b2836d247d3384e0c03fdba`.
Final correction candidate: `9b1f1967d7072e571446e8972c47272628654e0b`; **HDL NOT RUN** at that revision.
Standalone lifecycle/predicate passes and the latest integrated repeat remain separate:
**integrated repeatability BLOCKED**, internal lifecycle
`13/14` PASS,
recorded failing cases `[{"name": "cleanup-terminate-error", "diagnostic": "ValueError: MISSING_FIXTURE_START"}]`.
No standalone pass is substituted for this integrated outcome.
The command used the recorded qualified Questa/UVM defaults and configured 180-second command bound.
Exact command, observed wall duration, timeout/cleanup details and input hashes are in
[selected results](diagnostics/smoke-01/results.json) and [outer receipt](outer/smoke-01.json).

The new full regression was **NOT RUN**; see [all 27 unexecuted inventory entries](run/NOT_RUN.json).
No second smoke was launched and no larger timeout is offered as a demonstrated repair.

## Actual final qualification commands

### Actual `lifecycle-04` invocation

Final implementation input identity: `9b1f1967d7072e571446e8972c47272628654e0b`. Recorded result exit `0`,
actual outer native exit `0`; 14 internal fixtures; outer process tree complete
`True`. These are process/predicate or selected qualification gates,
not HDL simulation. Existing output paths must not be reused.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'D:\rk-alu-261129-3b13c9\recovery-261129-c42e71\repo\scripts\qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\recovery-261129-c42e71\lifecycle-04'
```

[Raw result](diagnostics/lifecycle-04/results.json) and [actual outer receipt](outer/lifecycle-04.json).

### Actual `predicate-02` invocation

Final implementation input identity: `9b1f1967d7072e571446e8972c47272628654e0b`. Recorded result exit `0`,
actual outer native exit `0`; 79 internal fixtures; outer process tree complete
`True`. These are process/predicate or selected qualification gates,
not HDL simulation. Existing output paths must not be reused.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'D:\rk-alu-261129-3b13c9\recovery-261129-c42e71\repo\scripts\qualify_alu_runner.py' '--output' 'D:\rk-alu-261129-3b13c9\recovery-261129-c42e71\predicate-02'
```

[Raw result](diagnostics/predicate-02/results.json) and [actual outer receipt](outer/predicate-02.json).

### Actual `integration-gates` invocation

Final implementation input identity: `9b1f1967d7072e571446e8972c47272628654e0b`. Recorded result exit `1`,
actual outer native exit `1`; 1/2 selected steps; outer process tree complete
`True`. These are process/predicate or selected qualification gates,
not HDL simulation. Existing output paths must not be reused.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'D:\rk-alu-261129-3b13c9\recovery-261129-c42e71\integration-source\scripts\run_alu_uvm.py' '--output' 'D:\rk-alu-261129-3b13c9\recovery-261129-c42e71\integration-gates' '--expected-env-sha' '9b1f1967d7072e571446e8972c47272628654e0b' '--select' 'runner-qualification' 'process-lifecycle-qualification'
```

[Raw result](diagnostics/integration-gates/results.json) and [actual outer receipt](outer/integration-gates.json).


## Reproduce the selected qualification gates on a new USB checkout

The command sequence below reproduces **only** `runner-qualification` and
`process-lifecycle-qualification` at `9b1f1967d7072e571446e8972c47272628654e0b`. The new path is intentionally unused;
this particular path substitution has **not** been executed. It is separate from the actual commands
recorded above. The selected runner queries the simulator version but does not compile or simulate HDL.
Its successful result must still have `milestone_pass=false`; it cannot satisfy the full recovery gates.

```powershell
$base = 'D:\rk-alu-qualified-gates-UNUSED'
if (Test-Path -LiteralPath $base) { throw 'Choose a new unused USB path' }
New-Item -ItemType Directory -Path $base | Out-Null
New-Item -ItemType Directory -Path (Join-Path $base 'tmp') | Out-Null
$env:TEMP = Join-Path $base 'tmp'
$env:TMP = $env:TEMP
$env:PYTHONOPTIMIZE = '0'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:GIT_OPTIONAL_LOCKS = '0'
$env:GIT_NO_LAZY_FETCH = '1'
git -c core.longpaths=true -c core.autocrlf=false clone --no-checkout https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification.git (Join-Path $base 'source')
if ($LASTEXITCODE -ne 0) { throw 'Clone failed' }
git -c core.longpaths=true -c core.autocrlf=false -C (Join-Path $base 'source') checkout --detach 9b1f1967d7072e571446e8972c47272628654e0b
if ($LASTEXITCODE -ne 0) { throw 'Detached checkout failed' }
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' -B (Join-Path $base 'source\scripts\run_alu_uvm.py') --output (Join-Path $base 'selected-gates') --expected-env-sha 9b1f1967d7072e571446e8972c47272628654e0b --select runner-qualification process-lifecycle-qualification
if ($LASTEXITCODE -ne 0) { throw 'Selected qualification failed or was blocked; preserve outputs' }
Get-Content -LiteralPath (Join-Path $base 'selected-gates\results.json') -Raw | ConvertFrom-Json | Select-Object selection,aggregate_exit_code,milestone_pass
```

## Conditional continuation

First resolve and reproduce the failed lifecycle qualification, then diagnose the preserved fresh optimization stall without modifying its library, locks or logs.
Any further targeted execution must use a fresh USB output/TEMP and preserve this result. Only after a
genuine smoke pass and a second bounded serial diagnostic launch both confirm UVM startup, expected counts,
valid case JSON, native exit 0 and complete task processes can the one complete recovery regression proceed.

The future full command shape is shown below **only as a conditional step, not an executed result**.
Use a fresh clean detached GitHub checkout at the corrected commit, verify current reviewed inputs, and
select a new USB output directory. The runner itself freshly clones the unchanged DUT lock.

```powershell
# NOT EXECUTED. Run only after the diagnostic gates above pass.
$env:PYTHONOPTIMIZE = '0'
$env:PYTHONDONTWRITEBYTECODE = '1'
# Set TEMP/TMP to a new task-owned USB directory; keep all sessions serial.
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' -B 'D:\NEW-CLEAN-DETACHED-SOURCE\scripts\run_alu_uvm.py' --output 'D:\NEW-USB-OUTPUT' --expected-env-sha 9b1f1967d7072e571446e8972c47272628654e0b
if ($LASTEXITCODE -ne 0) { throw 'Failed or blocked: preserve outputs and diagnose; no automatic retry' }
```

Coverage, randomization and original advanced ALU/APB stay NOT RUN. The existing failed closeout and earlier
successful review/portable executions remain historical; none are combined into a recovery PASS.

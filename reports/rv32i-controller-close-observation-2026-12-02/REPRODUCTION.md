# Reproduction scopes

The highest completed scope in this continuation is the assertion-only diagnostic, following the actual four-controller-control and five-group controller qualifications. This document does not make the failed full inventory a passing reproduction. Use fresh output paths. No command below was rerun to check this document.

## Inputs and byte policy

- AMBA tested candidate: `bb30fa4a19d22a2c6d37ef9c93953f2e8490d1e0`.
- SoC and executor: `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`.
- Reused qualification evidence: `b196176ed49272a8207cc4045aef95d666bbc147`.
- Explicit interpreter: `C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe` (3.14.3).
- Simulator: `C:\MXR\Quartus\25.1\questa_fse\win64`, built-in UVM 1.2.

Use `git -c core.autocrlf=false -c core.longpaths=true` for every clone/checkout and check each exit. An isolated linked worktree is sufficient when the repository already retains the full source objects; no redundant full clone is needed. Before execution, require exact observed HEADs and empty `git status --porcelain` for both sources. See `SOURCE_LOCKS.json` for the Git-blob byte map and `assertion-01/diagnostic.json` for tool/configuration hashes.

Keep the four qualification files and source map **outside** the AMBA checkout. Follow the [pinned evidence-to-external-bundle procedure](../rv32i-controller-ack-closeout-2026-12-02/REPRODUCTION.md): obtain evidence revision `b196176ed49272a8207cc4045aef95d666bbc147`, copy the bundle/map out, verify their SHA-256 values, then detach AMBA at the new tested candidate above. In particular, do not expect the bundle to remain inside the source after detaching an earlier implementation.

Bundle SHA-256:

| File | SHA-256 |
| --- | --- |
| `controller.log` | `722f80346c6dd4fa30fd5350094cd8e7558538459608f868050dd3de93f72386` |
| `observation.json` | `d86ddcf2f183a8a50bcc264fbe918b78f16f71f4879504d8d6913bfa5171055f` |
| `outer.json` | `3ed05ebaec3fc561ba0da05d8731c544c4275a1057cb68b2d16f358b53baf726` |
| `results.json` | `9d33d2ed90a56a0984084ee12f90858be71f7cdabfffbdc465c6070efc2841c8` |
| `source-inputs.json` (outside bundle quartet) | `af1a098f6c562819192a61ceced4bb2ec96961b803988dc74ae018b469440b1a` |

The report includes diagnostic helpers. For a fresh reproduction, obtain them at the immutable evidence revision in this report's URL, copy them to an external task directory **before** detaching the source candidate, and verify their committed bytes against `MANIFEST.sha256` and `COPY_MANIFEST.json`. Do not modify the locked executor to install the observer.

## Highest successfully completed scope: assertion diagnostic

The following is the actual command shape that completed with native/diagnostic/outer exits 0. Its consumed output names are shown for exact provenance; choose new names when reproducing. `assertion_diagnostic.py` compiles the actual full input list into a fresh work library and runs only the assertion top, using the original one-legal/eleven-negative checking function. Optimization, load and simulation share one 120-second vsim command cap; stage and enclosing cap are 330 seconds. The argument vectors and actual receipts are in `assertion-supervision/supervision.json` and `assertion-01/diagnostic.json`.

```powershell
$task = 'D:\rk-soc-261130-9d6c42\log-close-20261202-58ea9a'
$env:TEMP = Join-Path $task 'temp'
$env:TMP = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONOPTIMIZE = '0'
$env:GIT_OPTIONAL_LOCKS = '0'
$env:GIT_NO_LAZY_FETCH = '1'
$py = 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe'
$amba = Join-Path $task 'amba'
$soc = 'D:\rk-soc-261130-9d6c42\controller-acceptance-20261130-6e9c76\soc-locked'
$bundle = 'D:\rk-soc-261130-9d6c42\controller-ack-correction-20261202-c3ad11\reproduction-inputs\b196176ed49272a8207cc4045aef95d666bbc147\qualification-bundle'
& $py -B (Join-Path $task 'run_bounded_command.py') --soc $soc --cwd $amba --output (Join-Path $task 'assertion-supervision') --seconds 330 -- $py -B (Join-Path $task 'assertion_diagnostic.py') --amba $amba --soc $soc --bundle $bundle --output (Join-Path $task 'assertion-01')
if ($LASTEXITCODE -ne 0) { throw 'Assertion diagnostic failed or was incomplete' }
```

The tested checkout was detached at `bb30fa4a19d22a2c6d37ef9c93953f2e8490d1e0`. Current publication checkouts can contain later documentation/evidence commits; use the recorded source candidate for execution.

## Completed no-HDL prerequisites

Using the same explicit environment and fresh outputs, the executed controller argument vectors were:

```powershell
& $py -B (Join-Path $task 'run_bounded_command.py') --soc $soc --cwd $amba --output (Join-Path $task 'targeted-supervision') --seconds 180 -- $py -B (Join-Path $amba 'scripts\qualify_rv32_controller_controls.py') --soc-root $soc --qualification-dir $bundle --output (Join-Path $task 'targeted-controls') --only prelaunch_journal_failure expected_failure_finalization_ack_loss launched_controller_outer_missing expected_failure_finalized
if ($LASTEXITCODE -ne 0) { throw 'Targeted controls failed or were incomplete' }
& $py -B (Join-Path $task 'run_bounded_command.py') --soc $soc --cwd $amba --output (Join-Path $task 'complete-supervision') --seconds 180 -- $py -B (Join-Path $amba 'scripts\qualify_rv32_controller.py') --soc-root $soc --qualification-dir $bundle --output (Join-Path $task 'controller-qualification')
if ($LASTEXITCODE -ne 0) { throw 'Controller qualification failed or was incomplete' }
```

Both enclosing wrappers and qualifiers exited 0, with exact counts 4/4 and 5/5 respectively. The no-HDL commands do not reproduce or cure a simulator timeout.

## Failed full-inventory command: historical evidence only

The following command was executed once after the two controller gates and assertion diagnostic passed. It returned observer and shell exit 1. Do not chain it automatically to the successful scopes or retry it unchanged:

```powershell
$out = Join-Path $task 'full-inventory-01'
& $py -B (Join-Path $soc 'scripts\observe_execution.py') --output $out --cwd $amba --budget 7800 -- $py -B (Join-Path $amba 'scripts\run_rv32_soc.py') --soc-root $soc --output $out --qualification-json (Join-Path $bundle 'results.json') --existing-output
```

Its exact intent, selected 25-entry inventory and per-command budgets are in `full-inventory-01/run-intent.json`. The observed candidate rows are 3 PASS / 1 FAIL / 0 INCOMPLETE / 21 NOT RUN. `isa_w_first` timed out at 120 seconds, cleanup was unconfirmed at its bound, and journal/candidate persistence acknowledgements also failed. Full regression success and lifecycle repeatability are not established.

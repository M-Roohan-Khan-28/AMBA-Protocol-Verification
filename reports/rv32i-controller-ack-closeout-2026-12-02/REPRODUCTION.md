# RV32I controller acceptance reproduction

This guide keeps source and input provenance separate. Use a new short USB task directory and fresh output directories each time. All Git commands below set `core.autocrlf=false` and `core.longpaths=true`; check every exit before continuing. The report is a blocked diagnostic, not an aggregate PASS command.

## Pin the inputs without nesting the bundle in the implementation checkout

```powershell
$ErrorActionPreference = 'Stop'
$repoUrl = 'https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification.git'
$amba = 'D:\rk-soc-261130-9d6c42\repro-amba-new'
$bundle = 'D:\rk-soc-261130-9d6c42\repro-inputs-new'
git -c core.autocrlf=false -c core.longpaths=true clone --no-checkout $repoUrl $amba
if ($LASTEXITCODE -ne 0) { throw 'Evidence clone failed' }
git -c core.autocrlf=false -c core.longpaths=true -C $amba checkout --detach b196176ed49272a8207cc4045aef95d666bbc147
if ($LASTEXITCODE -ne 0) { throw 'Evidence checkout failed' }
New-Item -ItemType Directory -Path $bundle | Out-Null
Copy-Item "$amba\reports\rv32i-controller-acceptance-correction-2026-11-30\qualification-bundle\*" $bundle
Copy-Item "$amba\reports\rv32i-controller-acceptance-correction-2026-11-30\source-inputs.json" $bundle
```

Verify the copied bytes before changing the source checkout:

```powershell
$expected = @{
  'controller.log' = '722f80346c6dd4fa30fd5350094cd8e7558538459608f868050dd3de93f72386'
  'observation.json' = 'd86ddcf2f183a8a50bcc264fbe918b78f16f71f4879504d8d6913bfa5171055f'
  'outer.json' = '3ed05ebaec3fc561ba0da05d8731c544c4275a1057cb68b2d16f358b53baf726'
  'results.json' = '9d33d2ed90a56a0984084ee12f90858be71f7cdabfffbdc465c6070efc2841c8'
  'source-inputs.json' = 'af1a098f6c562819192a61ceced4bb2ec96961b803988dc74ae018b469440b1a'
}
foreach ($name in $expected.Keys) {
  $actual = (Get-FileHash -LiteralPath (Join-Path $bundle $name) -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($actual -ne $expected[$name]) { throw "Input hash mismatch: $name" }
}
```

For the corrected ACK-control candidate, detach at `37ac62839f9899953137d08b4a34f0c088421855` (or the exact later evidence head only for documentation). For the historical 5/5 controller qualifier, detach at `915a5d640e636871ef3cbb96edc052945a5e9d93`. The latter revision predates the current ACK-scope and count-accounting changes; its old result is historical evidence only.

```powershell
git -c core.autocrlf=false -c core.longpaths=true -C $amba checkout --detach 37ac62839f9899953137d08b4a34f0c088421855
if ($LASTEXITCODE -ne 0) { throw 'Implementation checkout failed' }
$head = git -c core.autocrlf=false -c core.longpaths=true -C $amba rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or $head -ne '37ac62839f9899953137d08b4a34f0c088421855') { throw 'Unexpected AMBA source revision' }
$status = git -c core.autocrlf=false -c core.longpaths=true -C $amba status --porcelain
if ($LASTEXITCODE -ne 0 -or $status) { throw 'AMBA source checkout is not clean' }
```

Use a separate clean SoC source checkout, verify its HEAD and clean status, and pass it as `--soc-root`:

```powershell
$soc = 'D:\rk-soc-261130-9d6c42\repro-soc-new'
git -c core.autocrlf=false -c core.longpaths=true clone --no-checkout 'https://github.com/M-Roohan-Khan-28/RV32I-AXI4-Lite-SoC.git' $soc
if ($LASTEXITCODE -ne 0) { throw 'SoC clone failed' }
git -c core.autocrlf=false -c core.longpaths=true -C $soc checkout --detach 4c50d2236e4a38057d9145457f3bb2c1a81ee1d5
if ($LASTEXITCODE -ne 0) { throw 'SoC checkout failed' }
$socHead = git -c core.autocrlf=false -c core.longpaths=true -C $soc rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or $socHead -ne '4c50d2236e4a38057d9145457f3bb2c1a81ee1d5') { throw 'Unexpected SoC source revision' }
$socStatus = git -c core.autocrlf=false -c core.longpaths=true -C $soc status --porcelain
if ($LASTEXITCODE -ne 0 -or $socStatus) { throw 'SoC source checkout is not clean' }
```

The qualification arguments must point at `$bundle` outside the AMBA checkout.

## Historical successful scopes — separate from the blocked diagnostic

The prior 32-case SoC qualification was provenance-checked and reused, not rerun. The controller qualification at `915a5d640e636871ef3cbb96edc052945a5e9d93` previously passed 5/5 with zero simulator launches. To reproduce only that historical no-HDL scope with a fresh output, use the pinned `$bundle` and a clean SoC `4c50...` checkout:

```powershell
git -c core.autocrlf=false -c core.longpaths=true -C $amba checkout --detach 915a5d640e636871ef3cbb96edc052945a5e9d93
if ($LASTEXITCODE -ne 0) { throw 'Historical source checkout failed' }
$historicalHead = git -c core.autocrlf=false -c core.longpaths=true -C $amba rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or $historicalHead -ne '915a5d640e636871ef3cbb96edc052945a5e9d93') { throw 'Unexpected historical source revision' }
$historicalStatus = git -c core.autocrlf=false -c core.longpaths=true -C $amba status --porcelain
if ($LASTEXITCODE -ne 0 -or $historicalStatus) { throw 'Historical source checkout is not clean' }
$historicalOut = 'D:\rk-soc-261130-9d6c42\historical-controller-qualification-new'
& python -B "$amba\scripts\qualify_rv32_controller.py" --soc-root $soc --qualification-dir $bundle --output $historicalOut
$qualifierExit = $LASTEXITCODE
if ($qualifierExit -ne 0) { throw "Historical controller qualifier failed: $qualifierExit" }
```

This command does not reproduce the current ACK-loss control or the assertion timeout and is not evidence that those gates pass.

## Known-failing ACK diagnostic — not a passing reproduction

The exact selected inventory is preserved in `attempt-02/controls.json`. The current 4-control attempt exited 1 with **1 PASS / 0 FAIL / 1 INCOMPLETE / 2 NOT RUN**. The ACK case process completed but its enclosing controller-log finalization returned `FINALIZATION_UNCONFIRMED` before the parent marker validator. Do not treat a fresh invocation of this diagnostic as a PASS and do not chain it to the assertion or 25-entry inventory. If a future separately reviewed correction authorizes the diagnostic, use a new output:

```powershell
git -c core.autocrlf=false -c core.longpaths=true -C $amba checkout --detach 37ac62839f9899953137d08b4a34f0c088421855
if ($LASTEXITCODE -ne 0) { throw 'Corrected source checkout failed' }
$candidateHead = git -c core.autocrlf=false -c core.longpaths=true -C $amba rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or $candidateHead -ne '37ac62839f9899953137d08b4a34f0c088421855') { throw 'Unexpected corrected source revision' }
$candidateStatus = git -c core.autocrlf=false -c core.longpaths=true -C $amba status --porcelain
if ($LASTEXITCODE -ne 0 -or $candidateStatus) { throw 'Corrected source checkout is not clean' }
$diagnosticOut = 'D:\rk-soc-261130-9d6c42\ack-controls-new'
& python -B "$amba\scripts\qualify_rv32_controller_controls.py" --soc-root $soc --qualification-dir $bundle --output $diagnosticOut --only prelaunch_journal_failure expected_failure_finalization_ack_loss launched_controller_outer_missing expected_failure_finalized
$diagnosticExit = $LASTEXITCODE
if ($diagnosticExit -ne 0) { throw "Controller controls failed or were incomplete: $diagnosticExit" }
```

The complete corrected controller qualifier, assertion-only diagnostic, and full 25-entry inventory were **NOT RUN** in this continuation. Do not include them in an automatic reproduction command.

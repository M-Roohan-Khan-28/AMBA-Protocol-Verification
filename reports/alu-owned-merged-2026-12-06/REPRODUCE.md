# Reproduce the accepted merged-source ALU milestone

The tested one-command orchestration is byte-identical to REPRODUCE.ps1. It runs the dependency qualification, ALU integration qualification, selected smoke and full26 serially; any nonzero gate stops dependents. Exact executed command:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\rk-alu-261206-afddab\helpers\reproduce_alu.ps1 -Repository C:\rk-alu-261206-afddab\merged -RunRoot C:\rk-alu-261206-afddab\merged-validation -ExpectedRevision ea923ec7984a1bcf3936c2317245de5191f4392e
```

Those destinations are occupied. For a new reproduction, use unused short paths and the qualified installed tools. Set clone-local newline configuration before checkout. Keep at least8GiB free on C: and estimate2GiB for this run. Preparation (check every Git command exit):

```powershell
$repo='C:\alu-reproduce-new\repo'
$root='C:\alu-reproduce-new'
git clone --config core.autocrlf=false --config core.longpaths=true --no-checkout https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification.git $repo
git -C $repo sparse-checkout init --cone
git -C $repo sparse-checkout set scripts verification docs tools reports/alu-owned-merged-2026-12-06
git -C $repo checkout main
Copy-Item -LiteralPath "$repo\reports\alu-owned-merged-2026-12-06\REPRODUCE.ps1" -Destination "$root\reproduce.ps1"
git -C $repo checkout --detach ea923ec7984a1bcf3936c2317245de5191f4392e
```

One execution command, with an unused output directory:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\alu-reproduce-new\reproduce.ps1 -Repository C:\alu-reproduce-new\repo -RunRoot C:\alu-reproduce-new\run -ExpectedRevision ea923ec7984a1bcf3936c2317245de5191f4392e
if ($LASTEXITCODE -ne 0) { throw 'A required ALU gate failed or was incomplete' }
```

The script requires clean detached source and exact revision, sets process-local TEMP/TMP, PYTHONOPTIMIZE=0 and PYTHONDONTWRITEBYTECODE=1, and preserves raw outputs/actual exits. It requires the unchanged installed Python/Questa/UVM/ModelSim paths recorded in RESULTS.json, network access for a fresh locked DUT clone, and existing licence availability. No coverage/randomization/original advanced environment is implied. Do not use the historical unsafe direct-run command for this closeout.

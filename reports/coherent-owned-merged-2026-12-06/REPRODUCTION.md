# Reproduce the accepted merged-source milestone

Tested source: `7d9ddd743248532fb390c48d6dff6425803e4492`; DUT lock remains `5f7837cc04f20689db64f1a2fc1264f86b6b44f2`. This one entry point runs 32 unchanged executor controls, 35 Coherent integration controls, then all 46 semantic substeps serially. It stops dependent execution on failure and requires accepted process/persistence records.

Use fresh short internal-drive paths, adequate free space, and the installed qualified Python 3.14.3, Questa 2025.2/UVM-1.2 and ModelSim 2020.1 paths recorded in `full/results.json`. The launcher sets task-local TEMP/TMP, PYTHONOPTIMIZE=0 and PYTHONDONTWRITEBYTECODE=1. Do not reuse an existing output folder.

```powershell
git clone --filter=blob:none --no-checkout --config core.autocrlf=false --config core.longpaths=true https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification.git C:\coherent-env-new
git -C C:\coherent-env-new sparse-checkout set scripts verification tools docs
git -C C:\coherent-env-new checkout --detach 7d9ddd743248532fb390c48d6dff6425803e4492
powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\coherent-env-new\scripts\run_coherent_milestone.ps1 -OutputDir C:\coherent-run-new -ExpectedEnvironmentSha 7d9ddd743248532fb390c48d6dff6425803e4492
if ($LASTEXITCODE -ne 0) { throw 'Required Coherent milestone failed or was incomplete' }
```

The exact executed local command and actual terminal exit 0 are in [LAUNCH_RESULT.json](LAUNCH_RESULT.json). Every native simulator argv, source/hash, exit and process/persistence receipt is retained separately. [SOURCE_IDENTITIES.json](SOURCE_IDENTITIES.json) separates the tested environment from the unchanged executor origin, DUT and inventory revisions. Evidence-only later commits do not change these execution inputs.

Functional coverage, constrained randomization and original advanced ALU/APB environments remain NOT RUN. This does not establish complete coherence/AXI/ISA compliance, dirty writeback, synthesis, timing, FPGA or hardware results.

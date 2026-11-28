# Reproduce merged-source VGA execution

Actual tested source: `cfa22d34d5a14caf25c6ffc0e613c6d6264f1fbd`; runner `20c9eaa4d79209fb46323451be0783f1d8fe6df2`;
inventory `20c9eaa4d79209fb46323451be0783f1d8fe6df2`; retained executable DUT `8e257d11b1964fe82d4d4f3c3192b6a315d3b93d`.
Executable source and later evidence commits are separate identities.

## Actual executed command

~~~powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'D:\rk-vga-261128-513af4\vga-merged-source-20261128-sparse\scripts\run_vga_uvm.py' '--expected-env-sha' 'cfa22d34d5a14caf25c6ffc0e613c6d6264f1fbd' '--output' 'D:\rk-vga-261128-513af4\vga-merged-run-20261128-sparse'
~~~

Actual wrapper exit 0, timed_out false;
full required result 37/37 PASS, aggregate exit
0. The command is copied from [wrapper.json](wrapper.json),
not inferred from the expected result.

## Qualified tools and process-local paths

Python: `3.14.3 (tags/v3.14.3:323c59a, Feb  3 2026, 16:04:56) [MSC v.1944 64 bit (AMD64)]`.
Questa: `Questa Altera Starter FPGA Edition-64 vsim 2025.2 Simulator 2025.05 May 31 2025`; UVM `QUESTA_UVM-1.2.3`.
Executable directory: `C:\MXR\Quartus\25.1\questa_fse\win64`.
UVM library: `C:\MXR\Quartus\25.1\questa_fse\uvm-1.2`.
UVM includes: `C:\MXR\Quartus\25.1\questa_fse\verilog_src\uvm-1.2\src`.
Portable ModelSim: `Model Technology ModelSim - INTEL FPGA STARTER EDITION vsim 2020.1 Simulator 2020.02 Feb 28 2020`; its locked runner selects
C:/intelFPGA/20.1/modelsim_ase/win32aloem.
Installed C: executables/vendor libraries are inputs. Place new source, work
libraries, temporary files, logs and reports under a new USB task workspace.
Use non-optimized Python; sessions run serially. No package install is required.
The actual run used a sparse workingtree containing 14 required execution inputs
and .gitignore while retaining full Git objects/history. Its recorded preparation
reused objects from a successful fresh GitHub clone with --reference-if-able and
--dissociate; no ongoing alternate-object dependency remains per preparation
verification. See MERGES.json and the optional REVIEWED_INPUT_MATCH.json proof.

## Equivalent unused-path example — illustrative, not another executed run

Choose a suitable connected NTFS USB with working headroom. Preserve all existing
USB contents. These path adaptations are not additional execution evidence.

~~~powershell
$workspace = 'D:/rk-vga-261128-513af4'
if (-not (Test-Path -LiteralPath $workspace)) { throw 'Existing USB workspace required' }
$base = Join-Path $workspace ('reproduce-' + [guid]::NewGuid().ToString('N').Substring(0,8))
if (Test-Path -LiteralPath $base) { throw 'Fresh workspace required' }
New-Item -ItemType Directory -Path $base | Out-Null
$temp = Join-Path $base 'tmp'
New-Item -ItemType Directory -Path $temp | Out-Null
$env:TEMP = $temp
$env:TMP = $temp
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONOPTIMIZE = '0'
$python = 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe'
$source = Join-Path $base 'src'
$out = Join-Path $base 'run'
git clone --no-checkout --no-hardlinks --config core.longpaths=true --config core.autocrlf=false https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification.git $source
if ($LASTEXITCODE -ne 0) { throw 'Source clone failed' }
git -C $source sparse-checkout set --no-cone '/scripts/' '/verification/vga_uvm/' '/tools/' '/.gitignore'
if ($LASTEXITCODE -ne 0) { throw 'Sparse materialization failed' }
git -C $source checkout --detach cfa22d34d5a14caf25c6ffc0e613c6d6264f1fbd
if ($LASTEXITCODE -ne 0) { throw 'Detached checkout failed' }
& $python -B (Join-Path $source 'scripts\run_vga_uvm.py') --expected-env-sha cfa22d34d5a14caf25c6ffc0e613c6d6264f1fbd --output $out --sim-bin 'C:\MXR\Quartus\25.1\questa_fse\win64' --uvm-lib 'C:\MXR\Quartus\25.1\questa_fse\uvm-1.2' --uvm-include 'C:\MXR\Quartus\25.1\questa_fse\verilog_src\uvm-1.2\src' --timeout 180 --raster-timeout 900 --global-timeout 5400
if ($LASTEXITCODE -ne 0) { throw 'Required VGA milestone failed or was blocked' }
~~~

Environment changes apply only to this PowerShell process and its children.
Do not persist them or modify installed-tool configuration. Keep the host awake
for long raster runs without changing persistent power settings.
Seed: `0x28A6BEEF` / `682016495`.
Missing required markers, timeouts, source mismatch, missing tools/licences or
unexpected simulator failures must yield a nonzero result. Diagnostic selection
never establishes milestone_pass=true.

Check all required names, aggregate_exit_code=0, milestone_pass=true, actual
process exit 0 and source identities. Reuse evidence only for its exact inputs.
No HDL rerun is needed solely for later documentation/byte-audit commits when
the tested execution inputs remain unchanged.

Byte verification passed against immutable content `215f7e3958b46eb36dfd7fde09f0d607d35ee400`: 470 Git/checkout files, 450 original captures and 66 public raw downloads, including all 25 VCDs. The receipt states its exact subset; later audit metadata is outside that immutable snapshot.
See [audit scope/results](AUDIT_SUMMARY.md). Coverage, randomization and
original advanced ALU/APB execution remain NOT RUN.

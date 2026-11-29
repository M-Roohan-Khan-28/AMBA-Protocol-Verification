# Reproduce the executed ALU milestone

The actual passing command was:

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' -B 'D:\rk-alu-261129-3b13c9\fresh-env\scripts\run_alu_uvm.py' --output D:\rk-alu-261129-3b13c9\full-run --expected-env-sha 7dd69692af6f408e07908e44717c916fc1236717
```

Those paths already contain evidence: do not overwrite them. For reproduction,
choose unused USB directories and the same qualified installed simulator/UVM
configuration. Example (not a second execution recorded here):

```powershell
$env:PYTHONOPTIMIZE = '0'
$env:PYTHONDONTWRITEBYTECODE = '1'
$task = 'D:\alu-reproduce-new'
if (Test-Path $task) { throw 'Choose an unused USB workspace' }
New-Item -ItemType Directory -Path $task | Out-Null
New-Item -ItemType Directory -Path "$task\tmp" | Out-Null
$env:TEMP = "$task\tmp"
$env:TMP = $env:TEMP
git -c core.autocrlf=false -c core.longpaths=true clone --no-checkout https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification.git "$task\source"
git -C "$task\source" sparse-checkout set scripts verification/alu_uvm tools
git -C "$task\source" checkout --detach 7dd69692af6f408e07908e44717c916fc1236717
python -B "$task\source\scripts\run_alu_uvm.py" --expected-env-sha 7dd69692af6f408e07908e44717c916fc1236717 --output "$task\run"
if ($LASTEXITCODE -ne 0) { throw 'Required ALU milestone failed or was blocked' }
```

The single Python command serially runs all26required substeps and clones the
exact DUT lock. It creates child TEMP/TMP under the fresh output. For Git setup,
use an existing USB task temporary directory for TEMP/TMP as well. Use
`--sim-bin`, `--uvm-lib`, and `--uvm-include` together only for a separately
qualified installation. Defaults and five installed input hashes are in
SOURCE_LOCKS.json. The portable gate uses MODELSIM_BIN at the recorded2020.1
installation. Selected debug subsets cannot claim complete milestonePASS.

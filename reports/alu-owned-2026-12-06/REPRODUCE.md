# Exact accepted candidate command sequence

Source: clean detached `32a7120bed14a24d77906f61bf710afd927494d5` at `C:\rk-alu-261206-afddab\candidate`.
The actual command vectors, CWDs, bounds and enclosing exits are preserved in
[raw/records](raw/records/). Names below are already used; reproduction must
choose unused output paths. Each command must exit zero before the next.

```powershell
$env:TEMP='C:\rk-alu-261206-afddab\tmp'; $env:TMP=$env:TEMP
$env:PYTHONOPTIMIZE='0'; $env:PYTHONDONTWRITEBYTECODE='1'
$py='C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe'
$repo='C:\rk-alu-261206-afddab\candidate'
$root='C:\rk-alu-261206-afddab'
& $py -B "$repo\scripts\alu_executor\scripts\observe_execution.py" --output "$root\executor-03" --cwd $repo --budget 180 -- $py -B "$repo\scripts\alu_executor\scripts\soc_runner.py" qualification --output-dir "$root\executor-03" --existing-output
if ($LASTEXITCODE -ne 0) { throw 'Executor qualification failed' }
& $py -B "$repo\scripts\run_alu_owned.py" --output "$root\adapter-02" --expected-env-sha 32a7120bed14a24d77906f61bf710afd927494d5 --qualify --executor-qualification "$root\executor-03"
if ($LASTEXITCODE -ne 0) { throw 'ALU integration qualification failed' }
& $py -B "$repo\scripts\run_alu_owned.py" --output "$root\full-01" --expected-env-sha 32a7120bed14a24d77906f61bf710afd927494d5 --qualification-json "$root\adapter-02"
if ($LASTEXITCODE -ne 0) { throw 'ALU milestone failed' }
```

The independent predicate and smoke gates also ran first; exact selection commands
are in their `*-intent.json` records. Full execution repeats them as required
semantic entries. This is premerge evidence, not a merged-source claim.

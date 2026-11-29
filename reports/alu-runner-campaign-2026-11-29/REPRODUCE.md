# Predeclared commands and stopped execution

The exact original A/B/C/D commands, frozen full SHA and bounds are preserved in
[PLAN.md](provenance/PLAN.md) and [PLAN.json](provenance/PLAN.json).
Only Stage A was executed. It exited1; B/C/D were not launched. Do not run the
later stages from this failed campaign or retry an unchanged stage.

Actual Stage A command:

```powershell
$task = 'D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20'
$env:TEMP = Join-Path $task 'tmp'
$env:TMP = $env:TEMP
$env:PYTHONOPTIMIZE = '0'
$env:PYTHONDONTWRITEBYTECODE = '1'
$python = 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe'
& $python -B "$task\records\execute.py" --label stage-a --cwd "$task\repo" --bound 180 -- $python -B scripts/qualify_process_lifecycle.py --output "$task\stage-a-lifecycle"
if ($LASTEXITCODE -ne 0) { throw 'Stop campaign; later stages NOT RUN' }
```

Source `99786fd90edca1e623c1d1d873a5dd87efd1c812` was clean and detached.
For any separately authorized future campaign, use a new independent detached
checkout, new sibling output paths, preserved guard source/hash and the recorded
environment. Do not reuse these outputs or substitute prior results. The unchanged
selected runner command for the unexecuted C/D plan is recorded only as a plan;
no integrated result is claimed. No simulator or optimizer command belongs here.

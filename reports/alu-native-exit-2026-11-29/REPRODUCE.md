# Exact diagnostic commands

These are the two actual commands executed serially from the clean task repository,
under the independent existing owned-job outer guard. The first used source
`1ef11064098259be522635e6f5f2d27563dbb3d1`, the second `67696a52c7762f5898343f711333c18f057ac23d`. The second was authorized by the three passing
minimal conditions. No command below represents a full lifecycle or HDL regression.

```powershell
$task = 'D:\rk-alu-261129-3b13c9\native-exit-261129-4f2c8d'
$env:TEMP = Join-Path $task 'tmp'
$env:TMP = $env:TEMP
$env:PYTHONOPTIMIZE = '0'
$env:PYTHONDONTWRITEBYTECODE = '1'
$python = 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe'
& $python -B "$task\records\execute.py" --label minimal-native --cwd "$task\repo" --bound 90 -- $python -B scripts/diagnose_native_exit.py --source-revision 1ef11064098259be522635e6f5f2d27563dbb3d1 --output "$task\minimal-native"
# Actual outer exit 0. No duplicate execution was launched.
& $python -B "$task\records\execute.py" --label production-native --cwd "$task\repo" --bound 90 -- $python -B scripts/diagnose_native_fixture.py --source-revision 67696a52c7762f5898343f711333c18f057ac23d --output "$task\production-native"
# Actual outer exit 0; expected-failure qualifier 1/1 PASS.
```

Raw outer command arrays, guard revision/hash, actual exits and completion receipts:
[minimal](outer/minimal-native.json), [fixture](outer/production-native.json).
The existing guard is source `9b1f1967d7072e571446e8972c47272628654e0b`; its exact
helper hash is recorded in SOURCE_REVISIONS.json. The captured existing task guard
is [execute.py](provenance/execute.py). Its independent 90-second enclosing allowance
does not widen the inner original deadlines.

For a separately authorized reproduction, choose a new task directory under the
USB workspace, put a clean checkout at `repo` and TEMP/TMP at its sibling `tmp`.
Verify the relevant full source revision and input hashes before each command.
The direct diagnostic entry points are:

```powershell
# In the clean checkout at the minimal revision, with the USB environment above:
$newTask = 'D:\rk-alu-261129-3b13c9\native-exit-reproduction-UNUSED'
# Prepare its clean repo and tmp directories in a separately authorized task.
$env:TEMP = Join-Path $newTask 'tmp'
$env:TMP = $env:TEMP
Set-Location (Join-Path $newTask 'repo')
& $python -B scripts/diagnose_native_exit.py --source-revision 1ef11064098259be522635e6f5f2d27563dbb3d1 --output "$newTask\minimal-native"
if ($LASTEXITCODE -ne 0) { throw 'Stop: original-bound failure or unresolved ownership; no next condition' }
# Only after reconciling those results and checking out the fixture revision:
& $python -B scripts/diagnose_native_fixture.py --source-revision 67696a52c7762f5898343f711333c18f057ac23d --output "$newTask\production-native"
if ($LASTEXITCODE -ne 0) { throw 'Stop: retain original failure and late observations separately' }
```

Do not reuse the existing output paths or run repeated unchanged attempts seeking
a pass. Diagnostic scripts require fresh outputs inside the task directory. Use an
independent owned-process guard for reproduction as in the actual execution.

# Fixed runner-qualification campaign

Frozen clean detached source: `99786fd90edca1e623c1d1d873a5dd87efd1c812`. All 14 inputs match preserved production candidate `a0e7b6dcb5b0af9786edf66b10979587f134320f`.

Execute A, then B, then C, then D serially, once each. Stop at the first unexpected failure and mark every later stage NOT RUN. No code changes, retry, simulator, standalone diagnostic or HDL work.

Existing outer bounds: A180s, B120s, C600s, D600s. Existing nested command180s/global3600s/cleanup5s/drain2s/persistence15s remain unchanged; focused fixtures retain their own existing shorter bounds. Enclosing guard cleanup5s/drain5s.

This replaces the proposed OS-level trace for this task. Historical signalling cause remains unresolved regardless of campaign outcome.

Environment: task-owned USB TEMP/TMP, PYTHONOPTIMIZE=0, PYTHONDONTWRITEBYTECODE=1. Initial free space and all source/guard hashes are in PLAN.json.

## Stage A

Actual planned cwd: `D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20\repo`. Outer bound 180s.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20\records\execute.py' '--label' 'stage-a' '--cwd' 'D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20\repo' '--bound' '180' '--' 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_process_lifecycle.py' '--output' 'D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20\stage-a-lifecycle'
```

## Stage B

Actual planned cwd: `D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20\repo`. Outer bound 120s.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20\records\execute.py' '--label' 'stage-b' '--cwd' 'D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20\repo' '--bound' '120' '--' 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/qualify_alu_runner.py' '--output' 'D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20\stage-b-predicates'
```

## Stage C

Actual planned cwd: `D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20\repo`. Outer bound 600s.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20\records\execute.py' '--label' 'integrated-01' '--cwd' 'D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20\repo' '--bound' '600' '--' 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/run_alu_uvm.py' '--output' 'D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20\integrated-01' '--expected-env-sha' '99786fd90edca1e623c1d1d873a5dd87efd1c812' '--select' 'runner-qualification' 'process-lifecycle-qualification'
```

## Stage D

Actual planned cwd: `D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20\repo`. Outer bound 600s.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20\records\execute.py' '--label' 'integrated-02' '--cwd' 'D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20\repo' '--bound' '600' '--' 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'scripts/run_alu_uvm.py' '--output' 'D:\rk-alu-261129-3b13c9\campaign-261129-6d7a20\integrated-02' '--expected-env-sha' '99786fd90edca1e623c1d1d873a5dd87efd1c812' '--select' 'runner-qualification' 'process-lifecycle-qualification'
```

Expected A marker: `PROCESS_LIFECYCLE_QUALIFICATION_PASS checks=26 failures=0`.
Expected B marker: `ALU_RUNNER_QUALIFICATION_PASS checks=79 failures=0`.
Expected C/D: `ALU_AGGREGATE_RESULT run=<actual ID> required=2 passed=2 exit=0 milestone_pass=false`.

Only all four stages passing establishes the current observed campaign and limited repeatability. It does not fix or disprove historical intermittent signalling failure. Optimizer work, HDL, coverage, randomization, original advanced environments and physical implementation remain outside this task.

# Actual blocked attempt and reproduction boundary

The following command was actually attempted once. It did **not** pass:

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' '-B' 'D:\rk-alu-261129-3b13c9\closeout-261129-a61f3c\source\scripts\run_alu_uvm.py' '--output' 'D:\rk-alu-261129-3b13c9\closeout-261129-a61f3c\run' '--expected-env-sha' 'b91fbc60d3a37d89a071aa0fe9d0199f1a08a51c'
```

Actual outer-wrapper exit: **4294967295**. Saved aggregate field:
**1**, no complete passing result. Its original output
directory must remain unchanged. [Raw attempt](run/results.json) and
[controlled-stop receipt](CONTROLLED_STOP.json) record the blocker.

Do not rerun into these paths, remove the optimizer lock, or reinterpret the
historical review-stage pass as merged-source completion. Before a later
authorized retry, diagnose the optimizer/timeout-cleanup issue and verify that
no task processes remain active. Keep every existing output and choose unused
USB source/output/TEMP directories. Retain `PYTHONOPTIMIZE=0`,
`PYTHONDONTWRITEBYTECODE=1`, serial execution and qualified installations.

The future full-run entry point remains `scripts/run_alu_uvm.py` at explicit
detached environment `b91fbc60d3a37d89a071aa0fe9d0199f1a08a51c`, with executable DUT lock
`d87cb160e86f50f74b2836d247d3384e0c03fdba`. It requires all 26 substeps, including the standalone gate.
A selected subset or separately executed standalone gate cannot establish
aggregate PASS. No successful reproduction command is claimed for this blocked
merged-source attempt. The exact attempted command, configuration/input hashes
and actual process results are retained in [SOURCE_LOCKS.json](SOURCE_LOCKS.json).

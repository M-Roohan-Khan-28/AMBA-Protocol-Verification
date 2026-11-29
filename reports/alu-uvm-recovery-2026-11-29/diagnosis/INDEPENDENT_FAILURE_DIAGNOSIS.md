# Independent ALU failure diagnosis

Read-only diagnosis completed 2026-11-29T07:18:00.622679+00:00. Original merged implementation `b91fbc60d3a37d89a071aa0fe9d0199f1a08a51c` and blocked-evidence checkout `d9b4fc7a8b1fb8e24d9da8048b70e780b0a6c21d` were clean. All 12 recorded execution input SHA-256 values matched.

## Confirmed facts

- **A.** The initial 180-second smoke stall has no established root cause.
- **B.** After the main timeout, communicate(timeout=15) could raise TimeoutExpired outside the OSError-only handler, before Path(log).write_bytes(data) and command record creation.
- **C.** The taskkill CompletedProcess return value was discarded. Its return code/stdout/stderr were not saved. A taskkill TimeoutExpired was also uncaught.
- **D.** The per-suite Exception handler saved a FAIL and continued the suite loop against the same build library, rather than suppressing later launches.
- **E.** Later fault snapshots contained residual _lock and _opt__lock bytes; the raw fault child accepted snapshot equality as build eligibility.

The initial smoke stall remains unexplained. No RTL, licence, disk-capacity or USB-performance cause is asserted. Smoke's native exit is unknown because no completed command receipt survived. The partial attempt stays **11 PASS / 4 FAIL / 1 ABORTED / 10 NOT RUN**, saved aggregate **1**, actual controlled-stop outer exit **4294967295**; it has no `finished_utc`.

## Preservation and current process state

- Original helper SHA-256: `94170c9d30d48fb96ab698832062d078a7659f66b6b23c82c711d50b7d163d93`.
- Preserved lock bytes: `CG@DESKTOP-9KOU2NO, pid = 29048\r\n`; both lock hashes `fac502c144bb68853cecbf15266fbe2aca4c35ee84dd80c03d89f85de7c1f443`. No lock was edited or removed.
- Blocked report tree: `552c8355ee2b8c5a7f920a2d154b0701cc121a1f`; 66 current report files hashed in the accompanying JSON, canonical manifest SHA-256 `3f4a44fd1dff0d17095d3b43b3cfe40a9d39afd86293b14c2f4732000e2783dc`.
- Fresh read-only process observation at `2026-11-29T07:18:00.0181248Z` found **zero simulator or old-closeout Python processes**. PID 29048 had been reused by the read-only PowerShell inspection itself (created at `07:17:59.7681910Z`), not the old optimizer. No process was terminated; a historical PID alone is not process identity.

## Containment recommendation

The complete caller list was read from original merged Git objects because the retained source checkout is sparse. Eight runners import the shared subprocess helper and four mutation/qualification modules use only its utilities. The existing `(record, text)` interface exposes six keys used by callers; `None` return codes and additive cleanup fields can be misread by old predicates. Keep `advanced_sim.py` unchanged and add an ALU-specific lifecycle implementation, then require explicit complete-process and cleanup evidence for all ALU commands. Preserve intentional exact-diagnostic fault children exiting 1 as expected controls.

Durable partial logs and truthful command receipts must survive timeout/cleanup failures. Stop later simulator and fault-child launches after infrastructure uncertainty, reject unhealthy library reuse, and save a nonpassing final aggregate with remaining NOT RUN. Finite task-identified process fixtures qualify this behavior separately from HDL and do not establish the initial optimizer-stall cause.

The JSON contains the original input, receipt, lock and historical-report hashes, raw classification evidence, current scoped process query and caller list. No correction is claimed tested by this diagnosis.

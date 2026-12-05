# RV32I advanced capability attempt: FAILED / dependent milestone BLOCKED

Candidate `436d6cad3ba80100ead457e0ef57abc0061d8193`, AMBA base
`b91fbc60d3a37d89a071aa0fe9d0199f1a08a51c`.
Qualified SoC execution component / source lock:
`9bcad21cd10b8e2edc2d721a881f927645f7dcbb`.
[Separate SoC runner repair PR #6](https://github.com/M-Roohan-Khan-28/RV32I-AXI4-Lite-SoC/pull/6)
contains 16/16 qualification and detached 24-functional plus 1-legal/8-negative
portable results. Those are separate completed gates, not advanced SoC coverage.

## Actual outcomes

- Questa Altera Starter FPGA Edition-64 vsim 2025.2 Simulator 2025.05 May 31 2025.
- Seed 682016495; serial sessions; real precompiled UVM 1.2 library.
- Compile exit 0, 0 errors / 0 warnings.
- Legal UVM/SVA simulation: exit 0, required marker `negative=0 detections=0`.
- Expected SVA violation: exit 0, exactly one `CAP_ACK` detection and required
  marker `negative=1 detections=1`. The assertion action reports its expected
  detection; the parent requires the exact count and no unrelated fatal.
- Both simulations ended with 0 simulator errors and 0 warnings. Native owned
  process completion was confirmed for each command.
- **Worker exit 1, outer exit 1: advanced gate FAIL.** The worker log records
  `FAIL RuntimeError('FINALIZATION_UNCONFIRMED')`.
- Final report write/flush/fsync completion was not acknowledged within the
  predeclared five-second caller bound. The saved `results.json` contains
  provisional simulation status PASS / 2 controls, but is not an accepted gate
  result. `outer.json` and the actual caller exit establish failure. Later file
  presence or valid JSON does not upgrade it.
- Outer worker started at monotonic 3372024.1777367 and completed at
  3372122.9413169. Root and all retained process handles were signalled; no
  unresolved identities remained. No timeout/termination was needed for the
  outer worker.

## Measured boundary and uncertainty

Compilation command receipt: 3372026.3516044 to 3372029.2081738.
Legal simulation command receipt: 3372029.2344695 to 3372090.2592359
(61.0247664 seconds). Negative simulation: 3372090.3083704 to
3372109.6003503 (19.2919799 seconds).

The failure is after simulation checking, at `save_json(out/'results.json',
record)` -> `bounded_io(write)` in the qualified SoC executor. The callback
writes, flushes and calls fsync; the five-second Event-wait acknowledgement was
not accepted. No per-operation or scheduling trace was collected, so these
records cannot locate the delay within write/flush/fsync, worker scheduling or
acknowledgement handling. No USB, filesystem or scheduler root cause is claimed.
There was one capability attempt and no unchanged retry or deadline increase.

## Suppressed work and next action

The independent instruction-image/architectural UVM environment, SoC accounting,
reset/commit assertions, fault campaigns, advanced full inventory, measured
advanced waveforms and final detached advanced validation are **NOT RUN / NOT
IMPLEMENTED**. The source plan remains in documentation-only SoC PR #5.
Functional coverage, constrained randomization and original advanced ALU/APB
are NOT RUN. No full ISA/protocol compliance or physical implementation evidence.

Next action: a separately scoped review of this finalization acknowledgement
boundary and the existing failed evidence, before any further advanced launch.
No automatic metadata/OS/optimizer investigation is queued. Shared advanced_sim,
ALU recovery, previous releases, source locks and existing reports are unchanged.

## Exact attempted command (historical; NOT an instruction to retry)

```powershell
$env:TEMP = 'D:\rk-soc-261130-9d6c42\advanced-261130-c3a8e1\tmp'
$env:TMP = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONOPTIMIZE = '0'
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' -B scripts/run_rv32_uvm.py --soc-root 'D:\rk-soc-261130-9d6c42\repair-261130-a41e07\detached-03' --qualification-json 'D:\rk-soc-261130-9d6c42\repair-261130-a41e07\qualification-03\results.json' --output 'D:\rk-soc-261130-9d6c42\advanced-261130-c3a8e1\capability-01'
```

No validated aggregate reproduction command exists for the full advanced SoC
milestone. Captured logs/JSON retain exact bytes with scoped Git `-text`; hashes
are in MANIFEST.json. Build products remain on the task USB, not in this report.

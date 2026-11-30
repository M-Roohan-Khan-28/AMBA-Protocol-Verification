# RV32I SoC execution acceptance and advanced verification continuation

Status: **Stage 4 BLOCKED by an incomplete, unresolved simulator execution.** No PR is merged.

## Provenance correction and accepted execution evidence

The SoC loader now distinguishes a bounded read error from JSON parse failure and timeout and records stable code, member, operation, cause and bounded-I/O observations. The failed prerequisite control now identifies `BUNDLE_READ_FAILED`, member `observation.json`, operation `read`, preserves the underlying `FileNotFoundError` through the bounded `FinalizationError`, reports both simulator cases NOT RUN, and confirms zero simulator launches. The child/controller/observed wrapper exit 1 is the intended invalid-evidence result; the parent control passed with exit 0. The old failed control and its records remain unchanged.

On SoC source `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`, focused qualification passed **16/16**, then full versioned qualification passed **32/32** (all PASS; zero FAIL/NOT RUN). Finalization-only integration passed, explicitly **0 HDL invocations** and 2 simulator cases NOT RUN. A fresh capability gate on AMBA `77d4e44a00bd17b00fb047b6ac755dcaa0dc1822` passed **2/2**, worker/controller/observed wrapper exits **0/0/0**, owned completion confirmed. Questa Altera Starter FPGA Edition-64 2025.2, Simulator 2025.05 May 31 2025; seed 682016495. This capability gate is not the full SoC verification milestone.

## Targeted advanced SoC results

The first assertion/smoke attempt at AMBA `e848f1109b332e7fe7e3a2f26813bc71ac06877f` failed assertion qualification with `UNEXPECTED_EXIT`; smoke was NOT RUN. The UVM callback signatures were corrected in AMBA `c91b4b5aa12bb06596a5e88ced95813c56d30223`. On that later clean locked source, targeted assertion qualification and smoke both passed, worker/controller/observed wrapper exits 0. The assertion suite detected **11 individually named negative controls** and passed one legal control. Smoke reported **21 observations, 120 comparisons, 7 retired instructions, 2 requests accepted/completed, one AW/W/B and one AR/R**, with no fault/cancellation. The actual smoke VCD is retained separately.

## Stop condition in the broader advanced run

The subsequent `advanced-faults-01` output records a clean compile (0 errors, 0 warnings) and a Questa launch for `isa_varying_stalls`, seed 682016495. Its last retained simulator output, at 17:31:43 Pakistan local time on 30 November 2026, ends during design optimization startup. There is no completion marker, `$finish`, simulator error summary, VCD, `results.json`, `outer.json`, independent observation receipt, or captured exit. A process inventory after the attempt found no remaining task-owned simulator/Python process, but that does not explain how the run ended.

The declared advanced inventory contains **25 entries**: one assertion gate, 16 functional entries, seven fault parents and one portable baseline. This partial run does not provide accepted per-entry outcomes. `isa_varying_stalls` is **INCOMPLETE**, not PASS or a diagnosed FAIL. The other entries have no machine result from this attempt; their launch/suppression cannot be inferred from absent records. No unchanged retry was made. The original cause is unresolved, so Stage 4 stops here.

The partial raw logs and missing-result status are published together; absent outputs are described but not fabricated. The separate targeted smoke wave and earlier capability reports retain their own provenance.

## Limits

Coverage, constrained randomization, original advanced ALU/APB, full ISA and full AXI compliance remain NOT RUN/unverified as applicable. The targeted smoke and 11 assertion negatives do not establish the 25-entry advanced inventory. No synthesis, timing, FPGA or hardware result is claimed. Historical releases, RTL, licences, attribution and reports remain preserved.

## Highest fully validated command

From a clean detached SoC checkout at `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`, the 32-case execution qualification command is in the retained SoC acceptance report:
[`reports/execution-acceptance-2026-11-30/REPRODUCE.md`](../execution-acceptance-2026-11-30/REPRODUCE.md). It is a runner qualification, not HDL. The highest completed HDL evidence is the separate 2-case capability gate and targeted assertion/smoke pair above; the complete advanced SoC suite remains blocked.

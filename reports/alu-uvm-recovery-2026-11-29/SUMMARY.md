# Deterministic WIDTH=8 ALU runner recovery — BLOCKED at targeted smoke

Final correction candidate **`9b1f1967d7072e571446e8972c47272628654e0b`** has standalone process/predicate passes;
**integrated repeatability is BLOCKED** and **no HDL execution is claimed at that final revision**.
The earlier corrected candidate **`57c86c379966760fc05d56f8123c05625ef04943`** supplied the actual failed selected-smoke diagnostic.
**Standalone lifecycle-04: 14/14 PASS (not reproduced in the later integration run)**;
**retained predicate fixtures: 79/79 PASS**;
both actual outer native exits **0**. These are process/predicate tests, not successful HDL simulations.
The selected smoke **FAILed** before UVM startup, finalized aggregate **1**, `milestone_pass=false`,
actual outer native exit **1**. Its owned process tree completed and cleanup was confirmed.

**Second smoke NOT RUN. Full recovery NOT RUN: all 27 required substeps unexecuted in a full run.**
There is no full aggregate exit, full wrapper exit, or fabricated full `results.json`.
See [full-run NOT RUN record](run/NOT_RUN.json), [actual selected-smoke results](diagnostics/smoke-01/results.json),
[actual outer receipt](outer/smoke-01.json), [source locks](SOURCE_LOCKS.json), and [reproduction/gates](REPRODUCE.md).
The original 26 required steps are retained, with one explicit lifecycle qualification step added.
The portable gate, SVA controls, UVM functional cases and fault campaigns were not executed in a new full run.

## Exact candidate, tool and observed smoke result

- Actual selected-smoke source/runner/inventory revision: `57c86c379966760fc05d56f8123c05625ef04943`.
- Final correction candidate: `9b1f1967d7072e571446e8972c47272628654e0b`. Its execution input hashes and each qualification outcome are recorded separately;
  the failed smoke is not relabelled as an execution of later code.
- Unchanged DUT: `d87cb160e86f50f74b2836d247d3384e0c03fdba`; source was freshly cloned and detached at that lock.
- The selected result records all **14** corrected environment, **4** DUT execution and **5** installed-input hashes.
  Packaging rechecks the 14 probe-environment bytes against the retained tested checkout and records final implementation
  hashes separately. Post-failure preservation checks are separate evidence; blocked
  final Git inspection is not relabelled as having executed.
- Simulator: `Questa Altera Starter FPGA Edition-64 vsim 2025.2 Simulator 2025.05 May 31 2025`.
- Seed: `682016495` / `0x28A6BEEF`; no randomized stimulus was executed.
- Fresh `vlib` and `vlog` commands completed natively with exit 0; compilation reported **0 errors, 0 warnings**.
- The [945-byte simulator log](diagnostics/smoke-01/smoke/simulation.log) reached
  `Design is being optimized`, `vopt-10908` from `+acc`, and an INI-selection note. It contains no UVM startup,
  ALU identity/pass marker, fatal, licence error, or `vopt-6` lock-wait diagnostic. No `case.json` was generated.
- Configured command deadline: **180 seconds**. Timeout was recorded at
  **191.305303 seconds**; total command receipt duration was **195.878689 seconds**.
  The configured bound is not presented as exact wall duration; receipt/observation time is retained as measured.
- `TerminateJobObject` succeeded for the owned job; actual post-termination native exit **1** was observed.
  `active_processes=0`, `cleanup_complete=true`, `process_tree_complete=true`. The selected outer wrapper
  completed in **406.653650 seconds**, exit **1**, without an outer timeout.
- The read-only [live process snapshot](diagnosis/smoke-01-live-processes.json) records vsim/vsimk/vopt/voptk2
  during optimization. One CPU/I/O snapshot does not establish why optimization had not completed.

The launch gate stopped further affected work. No second selected smoke, longer-timeout retry,
same-library replay, full regression or new waveform generation was performed.

## Runner correction and qualification

The shared `advanced_sim.py` is unchanged. The new ALU-only helper starts each process suspended,
assigns it to a private Windows Job Object before resume, restricts inherited handles to stdin/log,
streams available output to a durable file, and records command, process creation identity and timing.
Cleanup uses owned job/process handles, never a historical PID or executable name. Native exits remain
unknown unless observed; failed cleanup stays nonpassing. Gate failures stop further simulator and
fault-wrapper launches, and `_lock` / `_opt__lock` artifacts are rejected independently of snapshot equality.
The late observed timeout in the selected probe also motivated a separate deadline-monitor correction.
Its standalone process-fixture pass and failed integrated repeat are reported separately below. Neither resolves the optimizer stall.

The [14 final lifecycle fixtures](diagnostics/lifecycle-04/results.json) covered native success/nonzero, owned
child/grandchild timeout, finite descendant drain, descendant drain timeout, injected cleanup error/deadline,
unknown exit for missing executable, suppressed follow-on launch, correctly qualified expected-fault continuation,
both synthetic lock forms, the old-helper receipt-loss demonstration, and the explicitly named final deadline-control inventory.
They recorded **16 unique finite fixture process identities**,
all independently confirmed complete. The injected cleanup failures retain their
incomplete cleanup/unknown-exit receipts; later independent fixture observations do not rewrite those receipts.
The [79 retained predicate fixtures](diagnostics/predicate-02/results.json) remain separately recorded.
Earlier lifecycle-01/predicate-01 results are preserved as separate pre-probe qualifications, not overwritten by the final ones.

Two failed development qualifications are preserved separately and are not folded into the standalone final pass:

- [lifecycle-02](diagnostics/lifecycle-02/results.json): **13/14 PASS**, actual qualifier/outer exit **1**.
  `cleanup-deadline` failed `PARTIAL_OUTPUT_LOST`: its log preserved the START line but not the second,
  separately flushed PARTIAL line before termination. The fixture was corrected to emit both required startup
  lines with one print/flush; the exact partial-output predicate was retained.
- [lifecycle-03](diagnostics/lifecycle-03/results.json): **13/14 PASS**, actual qualifier/outer exit **1**.
  `cleanup-terminate-error` failed `MISSING_FIXTURE_START`: its pre-resume receipt persistence had not returned
  until approximately **3.605775 seconds**, after the synthetic **1.5-second** deadline. The independent watchdog
  fired while the owned process was still suspended; no fixture startup text was produced. The incomplete
  cleanup receipt remains incomplete; independent final observations confirmed all fixture identities ended.
- For the final qualification, only the **two synthetic cleanup-control command deadlines (to permit startup)** changed to **5 seconds**,
  based on that observed setup time. Their 9-second hold and 12-second self-expiry stayed unchanged.
  Production simulator deadline **180 seconds** and the delayed-receipt watchdog fixture's **1.5-second**
  deadline were not increased. [Final lifecycle results](diagnostics/lifecycle-04/results.json) record
  **14/14 PASS**, independently from both failed attempts.

[lifecycle02 reconstructed inputs](development-inputs/lifecycle02/ORIGIN.json) and
[lifecycle03 reconstructed inputs](development-inputs/lifecycle03/ORIGIN.json) retain exact recorded hashes for
all four inspected scripts. Their qualifiers were reconstructed from the documented corrective patches and
verified against contemporaneous input hashes; they are **not represented as originally captured source**.
The provenance files distinguish those reconstructions from byte-identical copies of still-present scripts.

**Integrated repeatability: BLOCKED.** The separate [integrated selected gates](diagnostics/integration-gates/results.json) record aggregate `1`, actual outer native exit `1`, and `1/2` selected steps PASS. This runs the runner/lifecycle qualifications and simulator version inspection only; it is not a smoke simulation or complete milestone. Its internal lifecycle result is `FAIL`, `13/14` fixtures PASS. Recorded failing controls: `[{"name": "cleanup-terminate-error", "diagnostic": "ValueError: MISSING_FIXTURE_START"}]`. Internal process completion is `True`. The separate standalone 14/14 pass is retained with its own run identity; it does not override this failed integrated repeat or establish reliable repeatability.

The [failed integrated fixture receipt](diagnostics/integration-gates/process-lifecycle-qualification/fixtures/cleanup-terminate-error/command.log.receipt.json)
records suspended-and-assigned at **0.030945s** and the watchdog timeout at
**5.023948s**, against its **5.0s** synthetic command deadline.
Owned-job close ran at **5.024080–5.024161s**.
The receipt-persistence path returned to the exception handler at **10.803392s**;
there was **no resume event** and the raw fixture log was **0 bytes**.
The expected START marker therefore did not execute. The original receipt remains
`cleanup_complete=false` and
`process_tree_complete=false`; later independent identity observations do not rewrite it.
No further qualification retry, timeout increase, HDL launch or full run followed this integrated failure.


The [preservation snapshot](diagnosis/final-preservation.json) was taken before publication while three
integration/qualification Python processes were still active; it is not final inactivity proof.
The separate [post-integration process snapshot](diagnosis/post-integration-processes.json), taken after the
selected execution finished, records **zero simulator and zero task Python processes** at its recorded UTC time.
These are time-scoped observations, not claims that no unrelated applications were running.

The legacy demonstration explicitly injects a failed taskkill result and scales the old 15-second cleanup
wait to 0.2 seconds. It demonstrates the escaped timeout and lost old-helper log/receipt, **not the original
Questa optimizer stall**. No simulator was deliberately crashed to test runner behavior.

## What is known and unknown

The original attempt still establishes only: **A**, initial smoke stall cause unestablished;
**B**, later `communicate(timeout=15)` escaped before receipt/log creation; **C**, taskkill result discarded;
**D**, loop continued against the same library; **E**, later fault children accepted residual-lock snapshots.
The [independent diagnosis](diagnosis/INDEPENDENT_FAILURE_DIAGNOSIS.md) and [hash record](diagnosis/independent_failure_diagnosis.json)
preserve those observations. The new targeted run confirms fail-closed reporting and owned cleanup, but
does not establish a root cause for either optimizer stall. No RTL, licence, disk-full or USB-performance cause is inferred.

## Evidence, preservation and limitations

Raw logs, transcripts, JSON, command receipts and INI mappings are copied byte-for-byte. Compiler work
libraries, source clones, Git storage and vendor libraries remain local and are not published.
The two synthetic lifecycle lock fixtures are published as evidence; old real optimizer locks remain untouched.
`** -text` is scoped to this report. [Copied-byte manifest](COPIED_ARTIFACTS.json) and [capture manifest](CAPTURE_BYTES.json)
state the byte policy; **no current VCD or waveform figure is claimed**. A later Git/raw/fresh-checkout audit
verifies publication bytes independently. No newline difference is claimed to change behavior.

[Blocked-evidence PR #21](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/pull/21) and [its original report](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/tree/d9b4fc7a8b1fb8e24d9da8048b70e780b0a6c21d/reports/alu-uvm-merged-2026-11-29) remain byte-for-byte preserved:
**11 PASS / 4 FAIL / 1 ABORTED / 10 NOT RUN**, saved partial aggregate **1**, controlled-stop outer **4294967295**.
The [earlier review-stage 26/26 pass](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/tree/89c8fc3ccfd788e10c97acc1ea85727ee426c5ed/reports/alu-uvm-2026-11-29) and separately passing portable gate remain distinct history.
Neither original merge `b91fbc60d3a37d89a071aa0fe9d0199f1a08a51c`, the probed correction, nor the final correction is relabelled as a
successful merged/full execution.

Functional coverage, constrained randomization and original advanced ALU/APB remain **NOT RUN**.
WIDTH=8 known two-state input scope, combinational ALU semantics and existing attribution/licences are unchanged.
No synthesis, timing closure, FPGA or hardware result is claimed. Prior eleven-project and advanced releases
are unchanged. This focused correction/evidence remains for review; fixture repeatability and simulator optimization are unresolved blockers.

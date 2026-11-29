# ALU merged-source closeout — BLOCKED / INCOMPLETE

**This is not a successful merged-source closeout.** One full, unselected,
serial 26-substep attempt targeted actual AMBA merge `b91fbc60d3a37d89a071aa0fe9d0199f1a08a51c`. The saved
aggregate field is **1**, `milestone_pass` is **false**,
and the actual outer wrapper exited **4294967295**. The original
incomplete `results.json` is preserved byte-for-byte; no final result was invented.

## Completed normal merges

| Reviewed PR | Authorized head | Actual merge |
| --- | --- | --- |
| [AMBA-Protocol-Verification #20](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/pull/20) | `237c32e94e45cdf93c43751a7a1af82e149fc191` | `b91fbc60d3a37d89a071aa0fe9d0199f1a08a51c` |
| [ALU-RTL-Verification #4](https://github.com/M-Roohan-Khan-28/ALU-RTL-Verification/pull/4) | `68a978e8cd0c023af8855a5c70f34347e54f2539` | `20b9734b6e04c3cd979609426cd65358eb3f2c3e` |

Owner verification used the owner CLI for `M-Roohan-Khan-28`, ID `270144410`.
The later ALU documentation merge does not replace executable DUT lock
`d87cb160e86f50f74b2836d247d3384e0c03fdba`. These merges are complete; this separate evidence and
documentation PR remains for review.

## Actual attempt and blocker

The UVM smoke invocation did not return within its 180-second command bound. The subsequent
15-second pipe-collection cleanup also raised a timeout, so the smoke step has
**no native process exit receipt and no complete simulation log**. Its reason is
retained verbatim in [the untouched aggregate snapshot](run/results.json).

The next directed invocation recorded **exit 1 with `timed_out=true`**.
Its [raw simulator output](run/directed/simulation.log) repeatedly reports
`vopt-6` waiting for the work-library optimizer lock. The recorded lock refers
to PID 29048; the process inspection and subsequent controlled stop are retained
in [CONTROLLED_STOP.json](CONTROLLED_STOP.json). Exhaustive and the first fault
wrapper also failed; the next fault directory was entered without a qualified
completion. The saved raw outcomes, rather than an assumed earlier stop point,
determine the table below. Task-owned processes were stopped to prevent further
blocked launches. [Follow-up inspection](CONTROLLED_STOP_FOLLOWUP.json) found no
remaining task simulator processes. The [original stale lock bytes](diagnostics/stale-optimizer-lock.txt)
are retained as diagnostic evidence; the lock was not removed or changed. This report does not infer an ALU mismatch or a licence failure.
It does not claim that the underlying cause of the first optimization hang is
fully diagnosed, and no lock cleanup, source change or second full run is claimed.

Actual inventory classification: **11 PASS, 4 FAIL, 1 ABORTED / NOT COMPLETED, 10 NOT RUN**. All counts below come from
completed current receipts; remaining work is not assigned predicted outcomes.

| Required substep | Current outcome |
| --- | --- |
| runner-qualification | PASS |
| sva-result | PASS |
| sva-legal_result | PASS |
| sva-add_carry | PASS |
| sva-legal_add_carry | PASS |
| sva-nonadd_carry | PASS |
| sva-legal_nonadd_carry | PASS |
| sva-zero_flag | PASS |
| sva-legal_zero_flag | PASS |
| sva-known_outputs | PASS |
| sva-legal_known_outputs | PASS |
| smoke | FAIL |
| directed | FAIL |
| exhaustive | FAIL |
| fault-result | FAIL |
| fault-logic_result | ABORTED / NOT COMPLETED |
| fault-carry | NOT RUN |
| fault-zero | NOT RUN |
| fault-shift_alias | NOT RUN |
| fault-driver_operand | NOT RUN |
| fault-driver_opcode | NOT RUN |
| fault-missing_observation | NOT RUN |
| fault-duplicate_observation | NOT RUN |
| fault-premature_completion | NOT RUN |
| fault-missing_marker | NOT RUN |
| portable | NOT RUN |

The completed runner-predicate stage passed **79/79 synthetic
fixtures**; these are not HDL simulations. The completed SVA controls include
**5 negative and 5 legal controls**,
with their exact sampled-domain counts and diagnostics in [CLOSEOUT_STATUS.json](CLOSEOUT_STATUS.json).
No completed current UVM vector/comparison totals or fault qualifications are
claimed. A separately executed standalone gate is recorded as **PASS** in [its own evidence](standalone-independent/results.json). It is not counted as completion of the interrupted 26-substep aggregate. Its [selected-runner result](standalone-independent/selected-runner-results.json) explicitly has `milestone_pass=false`, with separate wrapper exit 0. Recorded simulator: `Model Technology ModelSim - INTEL FPGA STARTER EDITION vsim 2020.1 Simulator 2020.02 Feb 28 2020`. Actual markers: `PORTABLE_TEST_PASS ALU checks=1380`, `ALU_EXHAUSTIVE_PASS tuples=524288 directed=254 identities=1792 comparisons=1579002`.

## Source identity, versions and raw evidence

- Attempted environment: `b91fbc60d3a37d89a071aa0fe9d0199f1a08a51c`.
- Runner last change: `89962551ce6c327b340c2fc1803c11985cbb5f95`.
- Inventory last change: `251dcced6508b56389b472ea144db6d9947817d0`.
- DUT: `d87cb160e86f50f74b2836d247d3384e0c03fdba`.
- All 12 environment, four DUT and five qualified installed-input hashes still
  match the reviewed implementation in a post-stop read-only check. This check
  is separate from the interrupted runner's unexecuted final checks.
- Actual version probe: `Questa Altera Starter FPGA Edition-64 vsim 2025.2 Simulator 2025.05 May 31 2025`.
- The configured UVM library is the previously qualified Questa UVM setup;
  **no fresh `QUESTA_UVM-1.2.3` runtime-start marker was observed in the blocked
  directed log**. Historical UVM execution remains in the review-stage report.
- Recorded simulator seed: `682016495` / `0x28A6BEEF`; stimuli are deterministic.
- [Source locks and exact attempt command](SOURCE_LOCKS.json),
  [actual wrapper receipt](run/outer-wrapper.json), [wrapper transcript](run/outer-wrapper.log),
  [recorded command/log checks](CLOSEOUT_STATUS.json), [attempt/reproduction notes](REPRODUCE.md).

The earlier clone preparation also had a separate 180-second wrapper timeout,
with the native clone exit **not captured**. The completed retained clone was
then checked with `git fsck --full --strict` exit 0, correct origin/HEAD, detached
source identity and matching hashes before this HDL attempt. [Preparation receipt](PREPARATION_TIMEOUT.json)
and [recovery preflight](SOURCE_PREFLIGHT.json) are separate; the timed-out clone
command is not labelled successful and that preparation event was not an HDL failure.

## Captures and preservation

No valid completed directed capture was available, so **no new measured figures
were generated**. Any raw partial capture retained in this attempt is diagnostic
only. No exhaustive waveform or expected waveform diagram is published.
[Capture byte manifest](run/CAPTURE_BYTES.json) identifies exactly copied raw
logs/results/INI files. Report-scoped `** -text` preserves their original bytes;
the publication audit separately records Git/checkout/public-readback scope.
Compiler work libraries, vendor libraries and source clones are excluded.

The [review-stage 26/26 PASS](../alu-uvm-2026-11-29/SUMMARY.md) at
`7dd69692af6f408e07908e44717c916fc1236717` remains **historical review evidence**, not a pass
for this new merged-source attempt. Its reports, failed development attempts,
waveforms and original audit remain unchanged. All earlier releases, source
locks, VGA evidence, licences, attribution and unrelated USB data are preserved.

**Functional coverage, constrained randomization and original advanced ALU/APB
environments remain NOT RUN.** Scope remains WIDTH=8 known-input combinational
simulation. No other-width/XZ-input verification, clock/reset/handshake contract,
coverage closure, synthesis, timing, FPGA or hardware result is established.
No RISC-V milestone was started. A separately authorized diagnosis/recovery and
new complete merged-source execution are needed before a successful closeout
can be claimed; this report makes no such claim.

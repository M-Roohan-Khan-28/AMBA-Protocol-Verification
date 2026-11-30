# Execution acceptance attempt ? BLOCKED at Stage 2

No HDL ran in this attempt. No historical result is upgraded.

## Locked implementation and executed outcomes

- SoC candidate: `91c33f81f0f8817886a7618e25b2260efb01e540`.
- AMBA candidate: `8ebc14a6e898ddea77420622899db81d2bc70c1c`.
- Focused acceptance controls: **15 PASS / 0 FAIL / 0 NOT RUN**; actual worker,
  controller and observed-wrapper exits 0.
- Complete execution qualification: **31 PASS / 0 FAIL / 0 NOT RUN**; actual
  worker, controller and observed-wrapper exits 0; owned completion confirmed.
  This retains the historical 16 controls and adds 15 controls. Synthetic decision
  fixtures, actual I/O and controlled timing tests are separately labelled.
- Actual AMBA prerequisite-rejection control: **FAIL**, parent validation exit 1.
  Worker/controller/observed-wrapper exits were 1, owned completion confirmed,
  no unresolved identities. Only `evidence-head` and `evidence-clean` ran.
  Both simulation suites are **NOT RUN**, and no simulator was launched.
- FINALIZATION_ONLY integration: **NOT RUN** (suppressed).
- Fresh capability gate, full advanced SoC environment/faults/waves/final suite:
  **NOT RUN** (suppressed). No new portable/HDL baseline is claimed.

## Exact stopping boundary

The production consumer rejected the historical qualification bundle, but its
error was `FINALIZATION_ERROR: FileNotFoundError(2, 'No such file or directory')`.
The inline parent required the missing `observation.json` to be identified and
failed that assertion. The old bundle has results.json and outer.json, but no
observation.json or controller.log. The consumer's fixed read order reaches
observation.json first. `read_log` uses `bounded_io`, whose exception repr loses
FileNotFoundError's filename and labels this read error as FINALIZATION_ERROR.
This is a diagnostic/classification gap, not evidence of a new fsync timeout.
The intended rejection and suppression occurred, but the required precise
negative-control diagnostic did not. This control is **not** credited PASS.

The parent output in PARENT_OBSERVATION.txt (AMBA report) is explicitly a
transcription of the actual tool result. Worker/controller logs and JSON are raw.
No unchanged retry, replacement integration, simulator or OS investigation ran.

## Acceptance design and preservation

Qualification binds clean full revision, raw executor/qualifier/inventory hashes,
Python identity, exact ordered case outcomes and derived counts. Candidate JSON
cannot independently authorize downstream success. The controller emits the
hash-linked marker only after bounded write/flush/fsync/close/ACK. A separate
native enclosure records actual controller exit/owned completion. Consumers
validate that observed receipt and complete bundle, rather than trusting a
report's declaration about its own write. The observation file records completed
facts; it is not a self-persistence certificate or an endless ACK chain.

Production persistence remains five seconds, with fsync. Native ownership,
cleanup and execution deadlines are unchanged. The new phase timings do not
establish the historical finalization delay's cause. The previous two completed
capability simulations still have **overall gate FAIL**, worker/outer exits 1.
Historical 16/16 qualification and 24/24 portable + 1 legal/8 negative checker
results remain attached to their old tested source, not this revision.

A first local detached-clone preparation lacked promised historical blobs:
its source was a blob:none partial clone but its local clone had no promisor.
It was preserved incomplete. A GitHub-backed sparse checkout plus the local
candidate commit resolved preparation; all 76 execution files matched Git blobs
and six protected ALU/VGA records matched their saved hashes. No qualification
was launched from the incomplete checkout. Checkout exit was not separately
captured (the following status command returned 0); it is not called successful.

Coverage, constrained randomization and original advanced ALU/APB remain NOT RUN.
No complete ISA/AXI compliance, synthesis, timing, FPGA or hardware result.
No DUT RTL, old reports, source locks or other PRs were changed.

## Next action

Correct only prerequisite-read diagnostic propagation so a bounded read failure
identifies its exact bundle member and operation; preserve the failed control.
Requalify that concrete correction before FINALIZATION_ONLY or any fresh HDL gate.
No retry of this failed candidate is authorized by this report.

# Deterministic coherent-memory UVM/SVA milestone

This environment targets the existing bounded two-requester coherent word memory
and its actual inherited cores through `core_request_bridge`. It preserves the
original Apache-2.0 source, M. Roohan Khan and Talib attribution, ancestry and all
historical reports. The DUT source lock remains
`5f7837cc04f20689db64f1a2fc1264f86b6b44f2` unless a separately demonstrated RTL
defect requires a reviewed correction. No such correction has been made.

## Implemented contract

There is one globally outstanding request and round-robin arbitration. The memory
contains 4 KiB of behavioral RAM, two four-entry direct-mapped one-word caches,
byte strobes and the uncached word at `0x10000000`. Cache states are clean I/S/E,
with write-through commitment and acknowledged peer invalidation. There is no
dirty writeback, speculative refill or independently reset bridge contract.

The scoreboard treats acceptance, memory commitment, response availability and
response consumption as separate events. It uses pre-edge state: legal acceptance
does not commit data; a peer acknowledgement only leaves invalidation wait; memory
commitment requires a subsequent memory-ready edge. Read hits also wait for that
edge. Read misses fill S; a peer E becomes S on a shared read. Zero-strobe writes
preserve RAM bytes while still invalidating a matching peer and allocating E.
Invalid or unaligned addresses produce an error without memory/cache side effects.

Shared active-low asynchronous reset cancels outstanding responses and clears
caches, arbitration state and doorbell. Previously committed RAM persists. The
existing combinational `req_ready` is not reset-gated, so acceptance is counted
only while reset is deasserted. The environment makes no assertion that READY
must be zero during reset.

## Independent checking and finite stimulus

Two UVM agents contain sequencers, deterministic sequences, drivers and passive
lane monitors. A global monitor records pre-edge and settled post-edge public
pins, plus asynchronous reset events. Drivers hold complete requests until
acceptance and distinguish response completion from acceptance/reset cancellation.

The functional oracle owns a byte RAM and doorbell, shadow cache valid/tag/state
and data arrays, and a request-intent queue per lane. Expected read data comes from
its own byte memory and committed external requests. Required invalidations are
predicted from shadow peer metadata, independently of DUT `inv_valid`. Internal
cache probes are actual-only implementation invariants; they never supply expected
functional data. Passive lane counts reconcile with the global event stream.

The nine named plans cover both lanes; every RAM word and cache index; same-address
and same-index conflicts; all 16 strobe masks; shared reads and ownership transfer;
all four simultaneous read/write combinations; memory, acknowledgement and
response stalls; wrong-lane acknowledgements; address errors; doorbell masking;
and reset before acceptance, before commitment, after commitment with a held
response, and after consumption. A fixed-seed xorshift plan is deterministic;
it does not call constrained randomization. Request traces, exact accounting and
critical simultaneous-edge observations appear in the raw logs.

The two actual-core plans disable active requester drivers. Each core executes
four memory operations within ADDI/LW/SW/JAL, with shared-word contention and
visibility. Public core pulses are checked against the known program, buffered
payloads are retained until acceptance, PC is stable during memory stalls, and
load registers are compared with independently expected response values. This
does not qualify the complete RV32I ISA or the inherited full AXI/peripheral top.

Eight concurrent assertion families have separate legal and expected-negative
controls: request retention, response retention, invalidation retention, response
owner, response eligibility, invalidation owner, reset outputs and progress.
Eligibility is checked whenever VALID is sampled, including with READY low.
Standalone controls exercise lane 0/peer 1; functional tests also exercise lane 1.
The 80-cycle progress assumption is an environment bound under deterministic
memory/acknowledgement/response service, not a protocol latency requirement.

The declared semantic inventory contains 46 entries: 16 assertion controls, nine
functional scenarios, 14 disposable fault qualifications and seven original
baselines. Faults alter disposable copies only. Each requires a matching passing
control, successful compilation, exact intended diagnostic, native completion and
child-wrapper exit 1; the parent accepts that expected failure. Missing markers,
compile failures, timeouts and unrelated crashes cannot qualify an RTL mutation.

## Execution boundary

The eleven byte-pinned executor files remain unchanged from original SoC executor
`5fa85d0db3ec959defdf602d9c614fd145dfcb14`. A fresh 32-control dependency bundle
identifies the current clean AMBA revision separately from that origin. The
Coherent-specific adapter has its own finite integration inventory; prior ALU
qualification is not used as a substitute.

Each native command has an owned-process receipt, exact command/exit/CWD/log
binding, completed retained handles, log hash and bounded persistence receipt.
The controller rereads per-suite simulator logs and checks frozen names, counts,
source locks, expected markers and fault-child provenance. A separate unchanged
observer accepts only completed controller/worker processes and the unique
post-finalization marker. Expected-negative children use explicit nonzero
acceptance, not the observer's success-only predicate.

Cleanup and persistence retain their five-second bounds and fsync. Commands retain
the baseline 120-second simulation/compile bounds, with shared absolute deadlines
and cleanup/finalization reserves. Missing tools, wrong/incomplete receipts,
unconfirmed persistence, residual library locks or any failed prerequisite suppress
dependent launches. Simulator sessions are serial.

All seven original baseline HDL simulations are preserved: subsystem 71 scenarios
and 1,477 checks; staged core 135; concurrent core 106; bridge 159; reset/commit 163;
shared store/store 106; shared read/write 106. Their original semantic marker
contracts are executed through the owned executor, not the old parent-only
PowerShell launcher.

## Results, reproduction and limits

Exact tested revisions, accepted outputs,
immutable report links and the tested reproduction command are published only
after the declared gates execute. See the milestone report for accepted evidence; individual development passes do not substitute for a complete fresh run. The public entry point is
`scripts/run_coherent_milestone.ps1 -OutputDir <unused-path> -ExpectedEnvironmentSha <full-SHA>`.
It executes the dependency qualification, Coherent integration qualification and
complete required inventory in order and stops dependent work on failure.

Waveforms are measured simulator VCD values. Captured and committed byte hashes
are recorded explicitly, with no newline conversion in new evidence paths. The
renderer does not decide functional correctness and collapses same-tick changes
only for display. Figures do not establish timing closure.

Functional coverage, constrained randomization and the original licence-blocked
advanced ALU/APB environments remain NOT RUN. Scenario counters are not covergroup
results. Full coherence/AXI/ISA compliance, coverage closure, synthesis, timing,
FPGA and hardware remain separate milestones.

## Accepted candidate evidence

The [fresh detached candidate report](../reports/coherent-owned-2026-12-06/SUMMARY.md) records executor 32/32, integration 35/35 and full required 46/46, with actual enclosing exits 0 at `887a66d886f717dd655540ee3aff667adc092f69`. That candidate received independent exact-head oracle/executor review and merged normally through PR #26. The separate merged-source result follows.

## Accepted merged-source release

The [fresh detached merged-source report](../reports/coherent-owned-merged-2026-12-06/SUMMARY.md) records executor **32/32**, integration **35/35** and required inventory **46/46**, with worker/controller/enclosing and actual one-command launcher exits **0** at `7d9ddd743248532fb390c48d6dff6425803e4492`. All 37 execution inputs match the reviewed implementation. The nine functional scenarios made **1,392,273 comparisons**; all 14 fault children produced their intended exit **1**, and all seven unchanged baselines passed. Counts are separate measures, not coverage. [Source identities](../reports/coherent-owned-merged-2026-12-06/SOURCE_IDENTITIES.json), [one-command reproduction](../reports/coherent-owned-merged-2026-12-06/REPRODUCTION.md) and [measured VCD figures](../reports/coherent-owned-merged-2026-12-06/WAVEFORMS.md) retain exact inputs, outputs and bytes.

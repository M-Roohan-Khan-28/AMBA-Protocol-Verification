# ALU-specific owned execution

This adapter starts from AMBA main `f41d9daf1d7e7260113c3709c7c83ebcdc77102a`.
It preserves the original 26 ALU semantic entries, all 79 synthetic runner
predicates, WIDTH=8 RTL lock `d87cb160e86f50f74b2836d247d3384e0c03fdba`, and
all HDL/expected counts. No completed SoC source, lock or shared helper changes.

`scripts/alu_executor/SOURCE_PROVENANCE.json` pins eight exact executor and
qualification files plus three unchanged checker-preflight input fixtures from SoC `5fa85d0db3ec959defdf602d9c614fd145dfcb14`.
They retain the existing native Job Object containment, process identities,
retained signalled-handle requirements, bounded I/O acknowledgement and external
hash-linked acceptance mechanism. This dependency is copied, not redesigned.
Its generic 32-control qualification is rerun in the ALU environment. Those
controls alone do not qualify the adapter: 21 separate ALU controls exercise
normal/nonzero completion, timeout/tree cleanup, invalid evidence, persistence,
suppression, library locks and the shared absolute deadline. Both prerequisites
remain separate from the 26 semantic entries.

The ALU controller validates exact semantic inventory, source/input hashes,
expected aggregate marker, native command receipts and nested portable/fault
receipts before reusing the existing finalization/observation boundary.
`results.json` remains a candidate until that external acceptance completes.
Expected-fault children remain native complete exit-1 executions with the
original exact diagnostic checks; they are not passed through a success-only
observer.

ALU-specific persistence permits replacing the existing progress/result records,
but retains write, flush, fsync, close and the five-second acknowledgement bound.
A failed required write/read or native ownership operation closes the launch gate.
All planned cases are recorded before execution; dependent cases remain NOT RUN.
The semantic runner uses 180-second command, 900-second exhaustive and
3600-second global limits. Portable commands retain 120 seconds and the portable
entry 600 seconds. The enclosing budgets stay 180 seconds for qualification and
3600 seconds for the milestone. The inner worker shares an earlier absolute
deadline, reserving existing cleanup/finalization allowances; no clock is reset
to extend an enclosing deadline.

The portable gate uses `run_alu_portable_owned.py` with the unchanged locked
benches, original two top/command/marker contracts and counts: portable 1,380;
exhaustive 524,288 tuples, 254 directed, 1,792 identities, 1,579,002 comparisons.
It adapts execution explicitly; it does not claim execution of the unmodified
historical portable launcher. That launcher and all historical reports remain.

Historical AMBA PR #21 preserves a blocked merged-source attempt; PR #22
preserves the separate lifecycle recovery and its failures. Only its reviewed
ALU launch-gate, owned-Git-context and residual-lock checks are reused. Its
`process_lifecycle` implementation and lifecycle inventory are not merged.
The 26 semantic entries and independent comparisons are authoritative.

The public entry point is `scripts/run_alu_owned.py`. `--qualify` accepts a
fresh, externally accepted pinned-executor bundle through
`--executor-qualification`. Semantic execution requires that ALU bundle via
`--qualification-json`, plus the exact `--expected-env-sha`. Use fresh output
paths, clean committed source and a detached checkout for the full inventory.
Exact executed commands and accepted outcomes will be recorded separately;
this source document does not claim an unexecuted test passed.

Functional coverage, constrained randomization and the original advanced
ALU/APB environments remain NOT RUN. Known-input deterministic WIDTH=8 results
do not establish other widths, X/Z behavior, coverage closure, synthesis,
timing, FPGA or hardware validation. Passing in a new internal-drive environment
does not establish the cause of historical USB/native failures or general
lifecycle repeatability.

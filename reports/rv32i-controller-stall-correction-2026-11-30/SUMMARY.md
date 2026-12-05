# RV32I controller and stall-link correction: qualification blocked

**State: BLOCKED.** This report preserves one no-HDL controller qualification that failed and one separate focused Questa stall-link qualification that passed. The passing link test does not clear the controller gate. No new isolated ISA attempt, 25-entry inventory run, or full SoC regression was started.

## Revisions and scope

- Verified owner before remote writes: `M-Roohan-Khan-28`, account ID `270144410`.
- Starting AMBA PR #23 head: `653e80018aab77fa2cb6bdec04f496e4cff4cf84` (draft).
- Starting SoC PR #6 head: `d86c1594e973404c0c207dd5f9b7a240c13c5006` (open).
- SoC lock: `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`.
- No-HDL controller qualification source revision: `b9349ac8a96a43c870655eabb85d23fd24138d55`.
- Focused stall-link qualification snapshot: `c2379ae93c0b94474aec7e8129919ba02cf129ba`.

The tested controller and UVM-link files in the review worktree match the qualified snapshot by SHA-256. The correction scopes `RunJournal` to the parent, persists a worker receipt before reopening the journal only after confirmed child completion, and avoids parent journal writes while the worker owns it. The UVM delay function now receives mode, channel, and completed-transfer count as explicit inputs so its combinational gates reevaluate on a mode transition.

## No-HDL controller gate

Existing journal-fixture controls passed **4/4**, exit 0; simulator launches: **0**. The normal controller fixture completed with worker exit 0, controller/outer exit 0, a persisted receipt, and accepted process-completion evidence.

The intended-failure fixture did **not** launch its worker. It failed before acceptance with `WORKER_RECEIPT_NOT_PERSISTED` / `FINALIZATION_UNCONFIRMED`, outer exit 1. `run-intent.json` and `worker-receipt.json` are absent in that failure output; `progress.jsonl` is present but zero bytes. The bounded finalization observation for `outer.json` recorded a 5-second acknowledgement deadline. Its open returned 3.021 seconds after call start; write and flush then completed. Acknowledgement was still unreceived 14.5 ms past the deadline, and the helper thread was alive. This is evidence of delayed finalization for `outer.json`; the records do **not** identify which earlier prelaunch operation prevented the failure worker launch, so the causal link remains unproven.

The qualification totals are **2 PASS / 1 FAIL / 2 NOT RUN**, qualifier exit 1. The two controls for bookkeeping and unconfirmed completion were not executed. This failure is preserved and was not retried.

## Focused Questa stall-link qualification

Questa Altera Starter FPGA Edition-64: `vsim 2025.2 Simulator 2025.05 May 31 2025`; deterministic seed `682016495`.

The old checker control exited 1 with the expected `MODE4_GATE_DID_NOT_REEVALUATE` diagnostic. The corrected source passed with simulator and wrapper exits 0 and marker:

`STALL_LINK_PASS transfers_aw=2 transfers_w=2 transfers_b=2 transfers_ar=2 transfers_r=3 mode_transition=1 reset=1`

The test observes 11 accepted transfers, exact configured delay counts, five-channel mode transition behavior, payload passthrough, and reset followed by a new read. Stalled-edge counts were AW 5, W 15, B 14, AR 13, R 22. The corrected VCD is 21,103 bytes, SHA-256 `c34e4b014e676da7fba59f61ab6d660d3933d5b517787aa55202e78faf0312cc`. The test is a focused link-level qualification, not the selected SoC ISA case.

## Stopped work and limitations

Stage D's fresh isolated `isa_varying_stalls` attempt is **NOT RUN** because the required no-HDL controller gate failed. The remaining 24 global SoC inventory entries and the full inventory are **NOT RUN**. The historical `advanced-faults-01` result remains INCOMPLETE and cause-unresolved; no result from this report changes it. Coverage, constrained randomization, original advanced ALU/APB, complete RV32I/AXI verification, synthesis, timing, FPGA, and hardware remain NOT RUN or unverified.

## Focused reproduction commands

These commands reproduce the focused scripts, not the blocked full SoC milestone. Provide fresh output paths; keep outputs on the task-owned USB workspace.

```powershell
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' -B scripts/qualify_rv32_controller.py --soc-root <clean-SoC-4c50d22> --qualification-dir <existing-qualification-bundle> --output <fresh-controller-output>
& 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe' -B scripts/qualify_rv32_stall_link.py --soc-root <clean-SoC-4c50d22> --output <fresh-stall-link-output> --seed 682016495
```

Expected actual behavior is the recorded behavior above: the controller qualification exits 1 and the independent focused link qualification exits 0. Do not treat the latter as overall Stage 4 acceptance.

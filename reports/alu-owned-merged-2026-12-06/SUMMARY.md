# Accepted merged-source ALU closeout - 6 December 2026

**Accepted:** fresh detached GitHub AMBA merge `ea923ec7984a1bcf3936c2317245de5191f4392e`, [implementation PR #24](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/pull/24). The full unchanged 26-entry ALU semantic inventory passed with aggregate, worker, controller and actual enclosing exits **0**. The serial reproduction script also exited **0**. This is a new merged-source execution, separate from the accepted candidate and every historical failure.

DUT lock: `d87cb160e86f50f74b2836d247d3384e0c03fdba`. The eight executor files and three preflight fixtures retain exact SoC source provenance at `5fa85d0db3ec959defdf602d9c614fd145dfcb14`. The completed SoC itself is unchanged. No ALU RTL, verification HDL, original inventory or expected semantic count changed. All 28 environment and four DUT execution hashes matched before/after; the fresh source worktrees remained clean. The semantic runner's last-change revision is `27f1076b3e6149ce8b4fabedcc9e080b9c060596`; inventory revision remains `251dcced6508b56389b472ea144db6d9947817d0`. The adapter correction is tested candidate `32a7120bed14a24d77906f61bf710afd927494d5`; the reviewed publication head was `6ad2d24d02d253adb0ad3db3a93261b719f61213`.

| Serial gate / scope | Actual outcome | Actual enclosing exit / elapsed seconds |
| --- | --- | --- |
| Pinned executor qualification | 32/32 PASS | 0 / 19.3433092 |
| ALU integration qualification | 21/21 PASS | 0 / 4.6843676 |
| Fresh selected UVM smoke | 18 vectors / 54 comparisons PASS | 0 / 13.8189128 |
| Full semantic inventory | 26 PASS, 0 FAIL, 0 NOT RUN | 0 / 345.3590557 |

The full inventory includes **79/79 synthetic predicate fixtures**, **five individually identified negative SVA detections plus five legal controls**, UVM **18 / 482 / 524,288** generated/applied/observed/checked vectors and **54 / 1,446 / 1,572,864** independent comparisons respectively. Exhaustive opcode accounting is 65,536 per opcode. All **eleven fault parents PASS**: each child wrapper exited **1**, native simulation exited **0**, and only its intended diagnostic was accepted. The missing-marker control requires no simulator fatal; it fails the expected completion-marker predicate. The unmodified smoke passing control remains required. The portable gate passed **1,380 checks** and separate exhaustive **524,288 tuples, 254 directed vectors, 1,792 identity vectors, 1,579,002 comparisons**. These are different units, not coverage percentages.

[RESULTS.json](RESULTS.json) contains accounting, source/input/vendor hashes, exact counts and fault diagnostics. [Full raw bundle](raw/full/) contains logs, command/native receipts, candidate/finalization evidence, build input metadata and actual capture. [Execution records](raw/records/) preserve exact commands and actual enclosing exits. Candidate JSON alone is not acceptance: the external observer confirmed hash-linked finalization, native process completion and persisted evidence. No unresolved owned process remained after the run.

## Tools, seed and measured waveform

Questa Altera Starter FPGA Edition-64 `vsim 2025.2 Simulator 2025.05 May 31 2025`, installed `QUESTA_UVM-1.2.3`; Python 3.14.3. Seed **682016495 / 0x28A6BEEF** is recorded for repeatability; stimuli are deterministic. ModelSim Intel FPGA Starter 2020.1 runs the preserved portable tops. No tools, vendor libraries or licence settings were modified.

The [arithmetic/flags](raw/figures/arithmetic-flags.svg) and [shift-alias](raw/figures/shift-aliases.svg) figures derive from the actual directed [VCD](raw/full/worker/directed/capture.vcd). [Manifest](raw/figures/MANIFEST.json) records source revision, exact captured/committed SHA-256, bytes, newline counts, renderer and tick ranges. Raw capture SHA-256 is `ed2d6fa859c0ddfb346d931e091551cd4c5aa7ec138ea9d8fc5f1d07dd0788c7`. Report-scoped `** -text` preserves exact capture/log bytes. [RAW_COPY_MAP.json](RAW_COPY_MAP.json) records all 562 original-to-report copies; no compiled library or cloned source tree is archived. The renderer does not decide functional PASS.

## Reproduction and preserved history

[REPRODUCE.md](REPRODUCE.md) gives setup and the single tested serial [execution script](REPRODUCE.ps1). All deadlines remain original: command 180 seconds, exhaustive 900, global 3,600; portable commands 120, portable entry 600; persistence 5. The reviewed adapter uses an earlier shared absolute deadline with cleanup/finalization reserves. Fresh internal-drive outputs and task-local TEMP/TMP are required.

[Premerge evidence](../alu-owned-2026-12-06/SUMMARY.md) retains this task's failed missing-fixture and CRLF-marker attempts separately. The fresh merged-clone preparation initially converted text to CRLF because a process-local Git setting was not persistent. [Mismatch record](merged-checkout-input-mismatch.json) and [resolved preflight](merged-preflight.json) show byte normalization and an identical Git tree before any execution. No simulation-behavior change is attributed to newlines.

Historical [AMBA #21](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/pull/21) and [#22](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/pull/22) retain the blocked merged-source and lifecycle/native investigations. The current qualified path supersedes that implementation approach without merging its obsolete lifecycle framework or erasing evidence. Historical native/USB/optimizer causes remain unresolved; this new accepted arrangement does not establish general lifecycle repeatability. Old policy-denied USB root records remain unchanged. New records are separate task-local records.

**NOT RUN:** functional coverage, constrained randomization and the original advanced ALU/APB environments. Scope is WIDTH=8 known-input deterministic simulation. Other widths, X/Z behavior, coverage closure, synthesis, timing, FPGA and hardware remain unverified. Prior portfolio and completed SoC releases, source locks, licences and attribution remain unchanged.

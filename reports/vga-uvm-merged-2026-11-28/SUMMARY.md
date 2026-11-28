# Deterministic VGA UVM/SVA merged-source closeout

## Merges and tested identities

| Merged PR | Reviewed full head | Actual merge commit |
| --- | --- | --- |
| [M-Roohan-Khan-28/AMBA-Protocol-Verification #18](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/pull/18) | `4ca72a17e0dca3ffed9edf5b65ffa025ee8740af` | `cfa22d34d5a14caf25c6ffc0e613c6d6264f1fbd` |
| [M-Roohan-Khan-28/VGA-SRAM-Framebuffer #3](https://github.com/M-Roohan-Khan-28/VGA-SRAM-Framebuffer/pull/3) | `5d72b9b79e1b3323e56441cdbd5b3616965d269a` | `f962b006680522c5be4b5b035848f48146b34545` |

[Curated merge/checkout receipts](MERGES.json).
Fresh detached source: `cfa22d34d5a14caf25c6ffc0e613c6d6264f1fbd`.
Runner last-change: `20c9eaa4d79209fb46323451be0783f1d8fe6df2`.
Inventory last-change: `20c9eaa4d79209fb46323451be0783f1d8fe6df2`.
The executable VGA lock remains `8e257d11b1964fe82d4d4f3c3192b6a315d3b93d`; the separate documentation merge does
not replace it. Successful packaging checked all 14 reviewed
execution inputs and DUT identities. Source/DUT cleanliness and serial execution
are recorded by the runner.

## Actual required outcomes

**37/37 required substeps PASS**; aggregate exit
**0**, actual outer wrapper exit **0**,
timed_out **false**, milestone_pass
**true**. This was a full unselected run.
Checkout transport: **GitHub HTTPS**. Its command receipt includes
**0** nonzero checkout outcomes; none is
counted as passing HDL evidence.

The execution workingtree was sparse: only the 14 execution inputs and .gitignore
were materialized. Full Git objects/history were retained. Actual preparation
used --reference-if-able with --dissociate and --no-checkout; exact clone and
sparse-checkout commands are in MERGES.json. Sparse materialization avoids copying
historical reports into an execution tree; it does not remove their Git history.
[Reviewed input proof](REVIEWED_INPUT_MATCH.json) records actual matches for 14 environment, 6 DUT and 4 installed qualified tool/library inputs.

Earlier full-materialization preparation attempts in this closeout were
interrupted before any HDL execution. Their original USB task records remain
preserved separately; they are not passing simulation evidence. They are
referenced here in plain prose rather than copied into this new report.
Authentication and private network diagnostics are not publication artifacts.

| Named substep | Actual status | Recorded reason |
| --- | --- | --- |
| `runner-qualification` | PASS | `SYNTHETIC_RECORD_FIXTURES` |
| `sva-hsync` | PASS | `EXECUTED` |
| `sva-vsync` | PASS | `EXECUTED` |
| `sva-active` | PASS | `EXECUTED` |
| `sva-blank` | PASS | `EXECUTED` |
| `sva-rgb` | PASS | `EXECUTED` |
| `sva-reset` | PASS | `EXECUTED` |
| `sva-legal_reset_write` | PASS | `EXECUTED` |
| `sva-legal_reset_nonblack` | PASS | `EXECUTED` |
| `sva-legal_current_write` | PASS | `EXECUTED` |
| `sva-legal_inactive_inputs` | PASS | `EXECUTED` |
| `smoke` | PASS | `EXECUTED` |
| `functional` | PASS | `EXECUTED` |
| `control-framewrap` | PASS | `EXECUTED` |
| `control-horizontal` | PASS | `EXECUTED` |
| `control-intent` | PASS | `EXECUTED` |
| `control-invalid` | PASS | `EXECUTED` |
| `control-phase` | PASS | `EXECUTED` |
| `control-scale` | PASS | `EXECUTED` |
| `control-vertical` | PASS | `EXECUTED` |
| `control-row` | PASS | `EXECUTED` |
| `fault-hsync` | PASS | `EXPECTED_CHILD_FAILURE` |
| `fault-vsync` | PASS | `EXPECTED_CHILD_FAILURE` |
| `fault-frame_wrap` | PASS | `EXPECTED_CHILD_FAILURE` |
| `fault-divider` | PASS | `EXPECTED_CHILD_FAILURE` |
| `fault-scale` | PASS | `EXPECTED_CHILD_FAILURE` |
| `fault-row_stride` | PASS | `EXPECTED_CHILD_FAILURE` |
| `fault-rgb` | PASS | `EXPECTED_CHILD_FAILURE` |
| `fault-blank` | PASS | `EXPECTED_CHILD_FAILURE` |
| `fault-invalid_alias` | PASS | `EXPECTED_CHILD_FAILURE` |
| `fault-clear_reset` | PASS | `EXPECTED_CHILD_FAILURE` |
| `fault-disabled_reset_write` | PASS | `EXPECTED_CHILD_FAILURE` |
| `fault-gated_write` | PASS | `EXPECTED_CHILD_FAILURE` |
| `fault-driver_alias` | PASS | `EXPECTED_CHILD_FAILURE` |
| `fault-missing_marker` | PASS | `EXPECTED_CHILD_FAILURE` |
| `portable` | PASS | `EXECUTED` |
| `measured-evidence` | PASS | `ACTUAL_PIN_EVIDENCE` |

## Independent functional accounting

**30 principal scenarios:** `smoke`, `initial_image`, `horizontal_boundaries`, `line_wrap`, `vertical_active_boundary`, `vertical_sync_boundaries`, `frame_wrap`, `consecutive_second_frame`, `pattern_low_load`, `invalid_low_sideeffects`, `pattern_low_scan`, `pattern_high_load`, `invalid_high_sideeffects`, `pattern_high_scan`, `all_rgb332`, `back_to_back_edges`, `held_enable`, `inactive_input_changes`, `divider_phase_writes`, `current_previous_future`, `horizontal_blanking_write`, `active_reset`, `hsync_reset`, `vertical_blanking_write_and_sync_reset`, `asynchronous_pending_write`, `held_reset_writes`, `coincident_reset_write`, `release_first_four_clocks`, `repeated_reset_retention`, `post_reset_operation`.

**8 additional unmodified control scenarios:** `framewrap`, `horizontal`, `intent`, `invalid`, `phase`, `scale`, `vertical`, `row`.
Their counts are separate from the principal counts below.

| Principal procedural measure | Actual count |
| --- | ---: |
| observations | 8,622,612 |
| clocks | 8,612,680 |
| control_only | 9,930 |
| initial_samples | 2 |
| comparisons | 51,735,672 |
| enabled_writes | 9,896 |
| valid_writes | 9,882 |
| ignored_writes | 14 |
| reset_writes | 9,886 |
| pixel_advances | 2,150,691 |
| pixel_samples | 2,150,693 |
| active_samples | 1,599,152 |
| hs_low | 257,956 |
| vs_low | 6,401 |
| complete_lines | 2,687 |
| complete_frames | 4 |
| reset_edges | 14 |

Observations reconcile clocks, control-only and initial samples; comparisons
equal six times observations. Enabled writes equal valid plus ignored writes.
Independent CSV write-window checking reconciles each accepted address/data edge,
held enable, ignored address and reset state. Unlike measures are not combined
coverage.

## Assertion and fault qualification

**49 synthetic runner-record/write-accounting fixtures PASS**;
these are validation-record controls, not induced simulator crashes.
**6 expected-negative and 4 legal SVA controls PASS**:

| SVA control | Class | Observed detections | Result |
| --- | --- | --- | --- |
| `sva-hsync` | expected negative | `HSYNC` | PASS |
| `sva-vsync` | expected negative | `VSYNC` | PASS |
| `sva-active` | expected negative | `ACTIVE` | PASS |
| `sva-blank` | expected negative | `BLANK` | PASS |
| `sva-rgb` | expected negative | `RGB` | PASS |
| `sva-reset` | expected negative | `RESET` | PASS |
| `sva-legal_reset_write` | legal | `none` | PASS |
| `sva-legal_reset_nonblack` | legal | `none` | PASS |
| `sva-legal_current_write` | legal | `none` | PASS |
| `sva-legal_inactive_inputs` | legal | `none` | PASS |

**14 real fault parents PASS**. Each expected child wrapper exits 1;
underlying vlib/vlog/vsim commands exit 0 without timeout, with exact intended
diagnostics/SVA and matching inputs. Unmodified controls remain separate.

| Fault | Parent | Child exit | vlib/vlog/vsim exits | Diagnostic | SVA | Passing control |
| --- | --- | ---: | --- | --- | --- | --- |
| `fault-hsync` | PASS | 1 | 0/0/0 | `VGA_HSYNC` | `HSYNC` | `control-horizontal` |
| `fault-vsync` | PASS | 1 | 0/0/0 | `VGA_VSYNC` | `VSYNC` | `control-vertical` |
| `fault-frame_wrap` | PASS | 1 | 0/0/0 | `VGA_ACTIVE` | `ACTIVE,BLANK` | `control-framewrap` |
| `fault-divider` | PASS | 1 | 0/0/0 | `VGA_RGB` | `RGB` | `control-scale` |
| `fault-scale` | PASS | 1 | 0/0/0 | `VGA_RGB` | `RGB` | `control-scale` |
| `fault-row_stride` | PASS | 1 | 0/0/0 | `VGA_RGB` | `RGB` | `control-row` |
| `fault-rgb` | PASS | 1 | 0/0/0 | `VGA_RESET` | `RESET` | `smoke` |
| `fault-blank` | PASS | 1 | 0/0/0 | `VGA_BLANK` | `BLANK` | `control-horizontal` |
| `fault-invalid_alias` | PASS | 1 | 0/0/0 | `VGA_RESET` | `RESET` | `control-invalid` |
| `fault-clear_reset` | PASS | 1 | 0/0/0 | `VGA_RESET` | `RESET` | `smoke` |
| `fault-disabled_reset_write` | PASS | 1 | 0/0/0 | `VGA_RESET` | `RESET` | `smoke` |
| `fault-gated_write` | PASS | 1 | 0/0/0 | `VGA_RGB` | `RGB` | `control-phase` |
| `fault-driver_alias` | PASS | 1 | 0/0/0 | `VGA_INTENT` | `none` | `control-intent` |
| `fault-missing_marker` | PASS | 1 | 0/0/0 | `MISSING_RESULT_MARKER` | `none` | `smoke` |

## Portable gate and actual tools

Portable result: **PASS**, with three passing simulator exits 0.
Raw markers confirm **7 legacy checks**, **8 reset-edge checks** and
**29,588,940 raster comparisons**.
Questa: `Questa Altera Starter FPGA Edition-64 vsim 2025.2 Simulator 2025.05 May 31 2025`; runtime `QUESTA_UVM-1.2.3`.
Portable simulator: `Model Technology ModelSim - INTEL FPGA STARTER EDITION vsim 2020.1 Simulator 2020.02 Feb 28 2020`.
Python: `3.14.3 (tags/v3.14.3:323c59a, Feb  3 2026, 16:04:56) [MSC v.1944 64 bit (AMD64)]`.
Seed: `0x28A6BEEF` / `682016495`.
Ordinary/raster/global bounds: 180 /
900 / 5400 seconds.

[Raw results](run/results.json), [actual wrapper receipt](wrapper.json),
[wrapper log](wrapper.log), [validation](VALIDATION.json),
[source/input locks](SOURCE_LOCKS.json), [command-log audit](COMMAND_HASH_AUDIT.json)
and [reproduction](REPRODUCE.md) are separate records.

## Measured captures and deliberate byte policy

The actual-run bundle has **450 captured artifacts**, **25 VCDs** and
**87,771,817 copied bytes**. Generated summary/receipt documents and old
attempts are not included in these capture counts.
[Manifest](CAPTURE_MANIFEST.json) separates original, staged and expected committed
hashes. Report-scoped `** -text` preserves original bytes deliberately;
no newline-only simulation-behavior change is claimed. Excluded source/work/vendor
and cache objects remain in the raw USB run; see [exclusions](EXCLUSIONS.json).

Five actual-pin figures retain source hashes, absolute windows and explicit
relative-axis offsets: [horizontal](run/measured-evidence/figures/horizontal.svg),
[vertical sync](run/measured-evidence/figures/vertical_sync.svg),
[frame wrap](run/measured-evidence/figures/frame_wrap.svg),
[current pixel](run/measured-evidence/figures/current_pixel.svg) and
[asynchronous reset](run/measured-evidence/figures/async_reset.svg).
The [reconstructed frame](run/measured-evidence/figures/simulation-reconstructed-frame.png)
uses recorded RGB4 public-pin samples multiplied by 17. The independent artwork
signature checks the result; it does not supply the PNG pixels.

**Public/Git/fresh-checkout byte audit: PASS.** Byte verification passed against immutable content `215f7e3958b46eb36dfd7fde09f0d607d35ee400`: 470 Git/checkout files, 450 original captures and 66 public raw downloads, including all 25 VCDs. The receipt states its exact subset; later audit metadata is outside that immutable snapshot.
See [audit scope/results](AUDIT_SUMMARY.md) and [raw receipt](BYTE_AUDIT.json).

## Preserved history and remaining limits

[Pre-merge VGA evidence](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/4ca72a17e0dca3ffed9edf5b65ffa025ee8740af/reports/vga-uvm-2026-11-11/SUMMARY.md) retains original controls, attempts and
provenance. It is linked, not copied or overwritten here. Previous releases,
source history, licences, Talib/Roohan attribution and DIL artwork are preserved.
The completed eleven-project inventory is unchanged.

Functional coverage, constrained randomization and original licence-blocked
advanced ALU/APB environments remain **NOT RUN**. This is a bounded internal
framebuffer/raster simulation contract. No external SRAM, exposed pixel clock,
double buffering or frame-update atomicity was added. Physical display/board
clocks, new resolutions, coverage closure, synthesis, timing, FPGA and hardware
remain separate milestones.

# ALU owned-execution candidate - 6 December 2026

Accepted premerge source: `32a7120bed14a24d77906f61bf710afd927494d5`.
DUT lock: `d87cb160e86f50f74b2836d247d3384e0c03fdba`; no RTL or verification HDL changes.
Pinned executor: `5fa85d0db3ec959defdf602d9c614fd145dfcb14` (eight unchanged code files, three unchanged qualification input fixtures).

The original 26 semantic entries passed with aggregate, worker, controller and actual enclosing exits 0. Full execution took 315.674 seconds. Separate prerequisites passed 32/32 executor controls and 21/21 ALU integration controls. All 79 predicate fixtures passed. The clean detached candidate used a fresh remote DUT clone at the full lock; all 28 environment and four DUT input hashes matched after execution.

| Executed scope | Actual result |
| --- | --- |
| SVA qualification | 5 individually identified negative detections and 5 legal controls |
| UVM smoke | 18 generated/applied/observed/checked, 54 comparisons |
| UVM directed | 482 generated/applied/observed/checked, 1,446 comparisons |
| UVM exhaustive | 524,288 generated/applied/observed/checked, 1,572,864 comparisons; 65,536 per opcode |
| Fault qualification | 11/11 parents PASS; each child wrapper 1 with its exact intended diagnostic; missing-marker control has no UVM fatal |
| Portable | 1,380 checks |
| Standalone exhaustive | 524,288 tuples, 254 directed vectors, 1,792 identities, 1,579,002 comparisons |

These are separate observation/comparison units, not functional coverage. Questa Altera Starter FPGA Edition-64 `vsim 2025.2 Simulator 2025.05 May 31 2025`; ModelSim 2020.1 is used only for the preserved portable tops. Exact installed paths, versions, seed, argv, run IDs, source locks, receipts and results are in [RESULTS.json](RESULTS.json) and [raw full execution](raw/full-01/). Actual enclosing exit is in [full-01-exit.json](raw/records/full-01-exit.json). A hash-linked external finalization marker accepted the candidate only after native process completion and evidence acknowledgement; all 184 reviewed command receipts and logs matched. No unresolved owned process remains.

## Failures preserved separately

`executor-01` failed 14 PASS / 1 FAIL / 17 NOT RUN because three pinned read-only preflight input files were absent. They were added byte-for-byte; no shared executor code or deadline changed. `executor-02` then passed. `predicates-01` passed 79 worker fixtures but failed enclosing acceptance because the exact aggregate-marker parser retained a CR from CRLF. It remains FAIL/outer 1. The corrected exact-line comparison has an added legal CRLF qualification; candidate controls and full execution above are fresh at the corrected commit. The packaging-only summary reader initially rejected the UTF-8 BOM in the actual exit record; byte copies were verified and the missing summary completed with explicit BOM-aware decoding. No simulation result changed.

## Waveform bytes

[Measured arithmetic/flags](raw/figures-premerge/arithmetic-flags.svg) and [measured shift/alias window](raw/figures-premerge/shift-aliases.svg) come from the actual directed [capture.vcd](raw/full-01/worker/directed/capture.vcd). The 32,261 captured bytes have SHA-256 `c27dd37afbdeef1c0710d8f4e9d1c8957b7c4dbfbee0b12231f0b00ee73825f3`. [Figure manifest](raw/figures-premerge/MANIFEST.json) records actual tick windows and renderer hash. Report-scoped `** -text` preserves captured/log bytes exactly; [RAW_COPY_MAP.json](RAW_COPY_MAP.json) maps originals to report copies. Figures illustrate observations; scoreboards/assertions decide PASS.

## History and scope

Historical [AMBA #21](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/pull/21) preserves the failed merged-source attempt. [AMBA #22](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/pull/22) preserves the separate lifecycle recovery/native investigations. Their evidence and branches remain; obsolete lifecycle code is not merged. This narrow adapter starts from completed SoC AMBA main and pins its existing executor without modifying the completed SoC. Passing on this internal-drive arrangement does not establish historical USB/native failure causes or general lifecycle repeatability.

Functional coverage, constrained randomization and original advanced ALU/APB environments: **NOT RUN**. Scope is deterministic WIDTH=8 known-input simulation, not other widths, X/Z behavior, coverage closure, synthesis, timing, FPGA or hardware. Merged-source validation is required separately before final closeout.

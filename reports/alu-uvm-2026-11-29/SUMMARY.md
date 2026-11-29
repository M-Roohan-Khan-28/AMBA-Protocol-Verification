# Deterministic WIDTH=8 ALU UVM/SVA - review milestone

Executed 29 November 2026 from a fresh, independent GitHub clone, clean and detached
at **`7dd69692af6f408e07908e44717c916fc1236717`**. **26/26 required PASS**, aggregate exit **0**,
actual outer wrapper exit **0**, no timeout. Elapsed **1182.547 seconds**.
This is a separate branch milestone, not a merge or update to the eleven-project release.

## Inputs and tools

- Environment: `7dd69692af6f408e07908e44717c916fc1236717`.
- Runner last change: `89962551ce6c327b340c2fc1803c11985cbb5f95`.
- Inventory last change: `251dcced6508b56389b472ea144db6d9947817d0`.
- Unchanged DUT: `d87cb160e86f50f74b2836d247d3384e0c03fdba`.
- All 12 environment, four DUT and five qualified installed-input hashes are in
  [raw results](run/results.json). Source and vendor inputs remained unchanged.
- Simulator: `Questa Altera Starter FPGA Edition-64 vsim 2025.2 Simulator 2025.05 May 31 2025`; runtime `QUESTA_UVM-1.2.3`.
- Portable simulator: ModelSim Intel FPGA Starter 2020.1 (2020.02 Feb 28).
- Seed: `682016495` / `0x28A6BEEF`; stimulus is deterministic and does not randomize.
- Sessions ran serially. Build/cache receipts record exact commands and bytes;
  compiler work libraries and vendor libraries are intentionally not published.

## Actual results

| UVM case | Generated | Applied | Observed | Checked | Output comparisons |
| --- | ---: | ---: | ---: | ---: | ---: |
| smoke | 18 | 18 | 18 | 18 | 54 |
| directed | 482 | 482 | 482 | 482 | 1446 |
| exhaustive | 524288 | 524288 | 524288 | 524288 | 1572864 |

Exhaustive enumerates every opcode/A/B tuple exactly once, with 65,536 observations
per opcode. Directed and smoke results are additional and separately counted;
directed includes the 18 smoke hand anchors. Intentional repeat labels are 2 in
smoke and 9 in directed; these are not counts of all incidental repeated values.
Every functional observation also has reconciled SVA domain/result/flag execution
receipts, all eight opcode antecedents and zero unexpected detections.

**79/79 synthetic predicate fixtures passed** (not HDL simulations).
Five individually identified SVA negatives and five matching legal controls each
executed 17 known-input samples. Negatives produced exactly one intended detection;
legal controls produced none. [Per-control logs and counters](run/results.json)
show executed antecedents, including the known-output control's intentional X
output; unsupported X/Z input semantics are not claimed.

The preserved standalone gate executed successfully: **1,380 portable checks**,
**524,288 exhaustive tuples**, **254 directed vectors**, **1,792 identity vectors**,
and **1,579,002 output comparisons**. Both actual simulation exits and the wrapper
were 0. [Portable logs and JSON](run/portable/run/results.json) retain their own
count units; they are not added to UVM counts or labelled coverage.

## Fault qualification

| Control | Intended diagnostic | Child wrapper | Simulator | Parent |
| --- | --- | ---: | ---: | --- |
| fault-result | ALU_RESULT_MISMATCH | 1 | 0 | PASS |
| fault-logic_result | ALU_RESULT_MISMATCH | 1 | 0 | PASS |
| fault-carry | ALU_CARRY_MISMATCH | 1 | 0 | PASS |
| fault-zero | ALU_ZERO_MISMATCH | 1 | 0 | PASS |
| fault-shift_alias | ALU_RESULT_MISMATCH | 1 | 0 | PASS |
| fault-driver_operand | ALU_STIMULUS_MISMATCH | 1 | 0 | PASS |
| fault-driver_opcode | ALU_STIMULUS_MISMATCH | 1 | 0 | PASS |
| fault-missing_observation | ALU_MISSING_OBSERVATION | 1 | 0 | PASS |
| fault-duplicate_observation | ALU_DUPLICATE_OBSERVATION | 1 | 0 | PASS |
| fault-premature_completion | ALU_COUNT_MISMATCH | 1 | 0 | PASS |
| fault-missing_marker | MISSING_REQUIRED_COMPLETION_MARKER | 1 | 0 | PASS |

Each fault uses the same unmodified passing smoke path and the same hashed build.
Ten isolated test-only controls disable SVA to expose the independent scoreboard;
the missing-marker control retains an otherwise passing simulation and fails the
production required-label predicate. Mutation manifests bind selectors, compiled
input hashes and execution identities. No production RTL bytes were changed.
An unrelated crash, timeout, wrong diagnostic or nonzero simulator exit cannot
qualify a fault. Exact child logs, JSON and actual process receipts are retained.

## Measured waveforms and byte policy

The [raw short directed VCD](run/directed/capture.vcd) is simulator output, not an
expected diagram. [Arithmetic/flags](figures/arithmetic-flags.svg) and
[shift aliases](figures/shift-aliases.svg) are rendered from its actual pins.
The [figure manifest](figures/MANIFEST.json) and its per-figure metadata record
exact time windows, signal definitions, renderer and source hashes. The entire exhaustive run has no VCD.

Report-scoped `** -text` deliberately preserves every copied capture byte.
Original-capture and committed-byte hashes must agree; no newline conversion is
claimed to change simulation behavior. `CAPTURE_BYTES.json` files identify raw
copies; the publication byte audit separately verifies Git blobs and a new
checkout. Generated figures have their own hashes. See [reproduction](REPRODUCE.md).

## Development attempts retained separately

Smoke-01 failed design loading (`vopt-2253`, physical Windows library argument).
Smoke-02 failed INI loading (`vsim-7`, backslash/deprecated-option parsing).
Smoke-03 passed after output-local `-ini` mappings with forward-slash paths.
Targeted-01 correctly exited 1: duplicate synthetic fixture names and five legal
SVA control crashes (`SIGSEGV` at a hierarchical string comparison). Its five
negative SVA, smoke/direct cases and all eleven oracle faults passed separately.
The corrected controls avoid that string construct without weakening properties;
fixture names now include tested values. The 11-substep assertions-fixed run
passed before this full fresh-source run. All attempts remain under
[development](development/); no crash is accepted as expected fault evidence.

The initial redundant literal warning and deprecated-option warnings belong to
their original failed attempts. Successful compilation has zero warnings. During
first optimization, `vopt-10908` is the counted `+acc` warning; the separate
`onerror` macro-use warning is retained in raw transcripts. No warning was hidden.

## Preservation and limitations

Prior releases, their runners/inventories/locks, historical reports, licences,
attribution and upstream history are unchanged. **Functional coverage,
constrained randomization and original advanced ALU/APB environments: NOT RUN.**
This is WIDTH=8 known-input combinational simulation. No reset/clock/handshake,
other-width or X/Z-input semantics, signed-overflow flag, coverage closure,
synthesis, timing, FPGA or hardware result is claimed. No RISC-V milestone started.

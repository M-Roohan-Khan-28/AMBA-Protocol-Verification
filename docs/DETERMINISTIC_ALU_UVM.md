# Deterministic WIDTH=8 ALU UVM/SVA

This separate milestone tests `ALU-RTL-Verification` at
`d87cb160e86f50f74b2836d247d3384e0c03fdba`. Production RTL is unchanged.
Prior portfolio, APB, AXI, DMA, AHB, cache and VGA releases retain their
inventories, runners, source locks and historical evidence.

## Supported contract

Known two-state 8-bit inputs `a`, `b` and 3-bit `op` produce `y`, `carry`
and `zero` combinationally. ADD returns the low byte and ninth sum bit;
SUB wraps modulo 256 with carry zero. AND, OR, XOR, logical left/right
shift and XNOR occupy the remaining opcodes. All non-ADD operations
clear carry. Shifts use only `b[2:0]`. Zero is true exactly for a zero
result. There is no DUT clock, reset, handshake or pipeline latency.

## Independent verification

The separate UVM item, sequence, sequencer, driver, passive public-pin
monitor, scoreboard, environment and test use deterministic assignment.
No `randomize()`, covergroup or solver-dependent sequence macro is needed.
The verification sample pulse and settle interval are testbench scheduling
infrastructure, not DUT timing requirements. Expected results are computed
from intended requests without reading DUT internals. The scoreboard also
compares intended operands/opcodes with observed public pins and reconciles
generated, applied, observed and checked counts. Observation identity makes
deliberate repeated identical vectors distinguishable from duplicate monitor
deliveries.

The complete 8 x 256 x 256 input space is enumerated once in the UVM
exhaustive case. Directed vectors and the preserved standalone portable/
exhaustive gate are counted separately. No exhaustive waveform is dumped.

External concurrent assertions sample settled values and check result,
ADD carry, non-ADD carry, zero consistency and known outputs. Each has an
individually identified negative control and a legal control, with executed
domain/antecedent counters. Standalone assertion controls have no scoreboard
that could abort before assertion evaluation. Test-only oracle faults are
separate from assertion qualification; they do not modify production RTL.

## Provenance and limits

The original RTL, class-based bench, portable tests, notices and source
history remain in the pinned source repository. Its provenance manifest and
original documentation retain the shared authorship and extraction record.
No blanket licence is assigned to inherited material. Installed proprietary
UVM libraries are consumed in place and are not published.

Functional coverage, constrained randomization, and the original advanced
ALU/APB environments remain **NOT RUN**. Deterministic enumeration and SVA
execution do not establish coverage closure. Other widths, X/Z-input
semantics, signed overflow flags, synthesis, timing, FPGA and hardware are
outside this bounded milestone.

## Runner and evidence

The named inventory is `verification/alu_uvm/inventory.json`; the one-command
entry point is `scripts/run_alu_uvm.py`. Complete execution requires a clean
detached environment at the explicitly supplied full SHA and a fresh output
directory. Subset debugging is labelled separately from a complete milestone.
Actual commands, counts, source identities, qualifications and reproduction
instructions will accompany the reviewed execution evidence.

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
The driver changes inputs with sample low, waits 2 ns, raises sample for 1 ns,
then waits another 1 ns before the next vector.
The verification sample pulse and settle interval are testbench scheduling
infrastructure, not DUT timing requirements. Expected results are computed
from intended requests without reading DUT internals. The scoreboard also
compares intended operands/opcodes with observed public pins and reconciles
generated, applied, observed and checked counts. Observation identity makes
deliberate repeated identical vectors distinguishable from duplicate monitor
deliveries. The sequence supplies intent before the driver sees the item;
the scoreboard copies it into one bounded outstanding slot. Observations must
match their ordinal and intended input pins before three four-state output
comparisons. In exhaustive mode `{op,a,b}` independently equals the 19-bit
request ordinal.

The complete 8 x 256 x 256 input space is enumerated once in the UVM
exhaustive case. Directed vectors and the preserved standalone portable/
exhaustive gate are counted separately. No exhaustive waveform is dumped.

The inventory has 26 required substeps: one synthetic runner qualification,
ten SVA controls, three UVM cases, eleven fault qualifications and one
preserved standalone gate. Smoke has 18 hand-calculated vectors; directed
has 482 (including those 18 anchors), all shift counts and upper-bit aliases,
logic identities, arithmetic boundaries, opcode transitions and labelled
repeats. Exhaustive has 524,288 tuples, 65,536 per opcode. These are observation
counts, not coverage bins. Labelled repeats distinguish explicit repeat tests
from incidental equal values elsewhere in the schedule.

External concurrent assertions sample settled values and check result,
ADD carry, non-ADD carry, zero consistency and known outputs. Each has an
individually identified negative control and a legal control, with executed
domain/antecedent counters. Standalone assertion controls have no scoreboard
that could abort before assertion evaluation. Test-only oracle faults are
separate from assertion qualification; they do not modify production RTL.

The eleven test-only faults are arithmetic result, logic result, suppressed
ADD carry, wrong zero, upper shift-count bits, driver operand and opcode
corruption, missing and duplicate monitor deliveries, premature completion,
and a missing required marker. Unmodified smoke is a required passing control
for every fault. Oracle-fault sessions explicitly disable SVA through the
test-only `active` flag to expose the independent scoreboard diagnostic;
normal functional sessions keep SVA active. Standalone assertion qualification
does not disable the properties it tests.

The missing-marker control first validates the unchanged passing simulation,
then asks the production predicate for a deliberately absent required label.
It must fail without simulator errors. Other fault children require exactly
the intended UVM fatal, actual child-wrapper exit 1 and simulator exit 0.
Timeouts, compile failures, wrong diagnostics and stale identities are rejected.
Mutation receipts identify the test-only selector, input hashes and compiled
build receipt; they do not claim changed production RTL bytes.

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

Current closeout: [fresh merged-source26/26 with32/21 execution prerequisites](../reports/alu-owned-merged-2026-12-06/SUMMARY.md), tested at `ea923ec7984a1bcf3936c2317245de5191f4392e`. Use the [serial reproduction script](../reports/alu-owned-merged-2026-12-06/REPRODUCE.md). All original semantic expectations and NOT RUN limitations below remain.

The current public entry point is `scripts/run_alu_owned.py`, with separately
required executor and ALU integration qualification. See the
[owned-execution contract](ALU_OWNED_EXECUTION.md) and [accepted candidate evidence](../reports/alu-owned-2026-12-06/SUMMARY.md).
The original 26-entry inventory, HDL, DUT lock and semantic expectations are
unchanged. The earlier direct-run command below is historical and is not the
current accepted execution path. New work uses fresh internal-drive directories;
historical USB outputs and optimizer locks remain untouched.

### Historical direct runner (November 2026)

The named inventory is `verification/alu_uvm/inventory.json`; the one-command
entry point is `scripts/run_alu_uvm.py`. Complete execution requires a clean
detached environment at the explicitly supplied full SHA and a fresh output
directory. Subset debugging is labelled separately from a complete milestone.
Qualified defaults are Questa Altera Starter FPGA Edition 2025.2, installed
`uvm-1.2` (runtime `QUESTA_UVM-1.2.3`) and ModelSim Intel FPGA Starter 2020.1
for the preserved gate. Per-command, exhaustive and global bounds default to
180, 900 and 3,600 seconds. Sessions run serially. Unique run IDs, result JSON,
exact markers and counts must agree. Selected subsets always have
`milestone_pass=false`. Output-local INI mappings leave installed configuration
untouched. Optimization-cache changes are recorded separately from immutable
source inputs. No vendor library is copied or published.

With clean detached source `7dd69692af6f408e07908e44717c916fc1236717` and the
qualified installations, the aggregate is one command:

```powershell
python -B scripts/run_alu_uvm.py --expected-env-sha 7dd69692af6f408e07908e44717c916fc1236717 --output D:\fresh-alu-output
```

Choose a fresh USB output directory and keep `PYTHONOPTIMIZE=0` and
`PYTHONDONTWRITEBYTECODE=1`. The runner places child TEMP/TMP in that output's
`tmp` directory. The [release report](../reports/alu-uvm-2026-11-29/SUMMARY.md)
records actual outcomes, raw data and the complete reproduction procedure.

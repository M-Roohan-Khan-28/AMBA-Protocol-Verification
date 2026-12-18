# ALU and APB constrained stimulus with exported functional checks

This standalone two-state experiment runs the unchanged 8-bit ALU and 64-word APB RAM together. Verilator 5.044 and Z3 4.8.12 generated **256 constrained transactions** at seed 2812. The [bench](exercise.sv) checks every generated constraint before driving the DUTs. The [wrapper](run.py) independently checks the logged inputs and reconstructs all 19 expected counts from the vectors, including arithmetic flags, wraparound, byte aliases and readback.

| Scope | Observed |
| --- | --- |
| ALU | 264 comparisons, eight directed vectors plus all 256 draws |
| APB | 900 transfers with three pin samples per transfer, 322 writes and 578 reads |
| Random address distribution | 25 distinct word addresses out of 64 |
| Additional directed tests | All 64 words populated together, all 256 byte addresses read, all 64 words read after reset |
| Functional checks | 12 ALU and 7 RAM named immediate cover statements, all hit |
| Negative controls | Flipped ALU result at vector 0 and flipped RAM sample at transfer 1, both rejected with child exit 1 |

The random draws are deliberately nonuniform. The low payload byte is constrained to A XOR B with A different from B, so randomly generated writes are nonzero. Shift operands use amounts 0 through 7. There are no distribution guarantees. The observations include directed stimuli. The [export](evidence/exercise.info) records hits by source line. [Results](evidence/results.json) match those lines to names, include the hashes and list every command exit. The wrapper exited 0.

## Run

Use Linux with Verilator and verilator_coverage on PATH, Python 3, GNU Make, a C++ compiler, Git and Z3. Supply a fresh output directory and two Git repositories containing the exact commits below. The wrapper reads pinned Git blobs and checks their SHA-256 digests.

```sh
set -e
git clone https://github.com/M-Roohan-Khan-28/ALU-RTL-Verification.git ../alu-check
git clone https://github.com/M-Roohan-Khan-28/APB-Interface-Verification.git ../ram-check
python3 -B studies/alu_apb/run.py ../solver-new ../alu-check ../ram-check
```

- [ALU input](https://github.com/M-Roohan-Khan-28/ALU-RTL-Verification/blob/8fd70ec675ff91707d707e19340fd98dd2928243/rtl/design.sv)
- [APB input](https://github.com/M-Roohan-Khan-28/APB-Interface-Verification/blob/f74d1f6796f782319e984b9dc956c1d0fe28e256/rtl/design.sv)
- [Draws](evidence/positive.log), [arithmetic control](evidence/flip_alu.log) and [RAM control](evidence/flip_read.log)

The original ALU and APB advanced environments remain **NOT RUN**. A separate lint inspection found unsupported weighted distribution semantics on the ALU and ignored coverpoints on the APB. No original constraint or covergroup was removed. These are user-defined Verilator cover counters with an LCOV export. No native covergroup database, coverage closure, UVM execution, new portfolio aggregate or hardware result is claimed.

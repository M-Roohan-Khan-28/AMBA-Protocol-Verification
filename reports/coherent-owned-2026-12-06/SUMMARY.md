# Coherent-memory deterministic UVM/SVA — fresh detached candidate

Accepted complete execution, independently enclosed. These counts are different measures, not combined coverage.

| Gate | Result | Worker / controller / enclosing native exits |
| --- | --- | --- |
| executor | 32 PASS; 0 FAIL; 0 NOT RUN | 0 / 0 / observer returned 0 (bundle accepted) |
| integration | 35 PASS; 0 FAIL; 0 NOT RUN | 0 / 0 / observer returned 0 (bundle accepted) |
| full | 46 PASS; 0 FAIL; 0 NOT RUN | 0 / 0 / observer returned 0 (bundle accepted) |

Tested AMBA revision: `887a66d886f717dd655540ee3aff667adc092f69`.
DUT lock: `5f7837cc04f20689db64f1a2fc1264f86b6b44f2`; all 13 pinned files match and the source remains clean.
Dependency origin: `5fa85d0db3ec959defdf602d9c614fd145dfcb14`; the unchanged 32-control qualification separately identifies this actual AMBA revision.
Execution inputs: 37; clean and unchanged before/after. Seed: `682016495` (`0x28A6BEEF`).

[Full JSON](full/results.json) | [raw worker log](full/worker.log) | [measured waveforms](WAVEFORMS.md) | [development failures](DEVELOPMENT_FAILURES.md) | [actual launch and exit](LAUNCH_RESULT.json)

## Functional results

| Scenario | Issued | Accepted | Committed | Available | Consumed | Reset aborted | Pre-accept cancelled | Comparisons |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| smoke | 16 | 16 | 16 | 16 | 16 | 0 | 0 | 8188 |
| ram_matrix | 1088 | 1088 | 1088 | 1088 | 1088 | 0 | 0 | 610092 |
| strobes | 128 | 128 | 128 | 128 | 128 | 0 | 0 | 71132 |
| coherence | 56 | 56 | 56 | 56 | 56 | 0 | 0 | 23184 |
| errors_doorbell | 1115 | 1115 | 1091 | 1115 | 1115 | 0 | 0 | 617426 |
| reset_edges | 18 | 17 | 14 | 14 | 13 | 4 | 1 | 6958 |
| fixed_seed | 128 | 128 | 128 | 128 | 128 | 0 | 0 | 48177 |
| core_stores | 8 | 8 | 8 | 8 | 8 | 0 | 0 | 3483 |
| core_read_write | 8 | 8 | 8 | 8 | 8 | 0 | 0 | 3633 |

Eight assertion families each passed an individually identified legal and negative control. All 14 fault parents passed; each intended child exited 1 after native simulator exit 0 and completed owned-process cleanup. Thirteen mutations produced their exact UVM fatal diagnostic; the separate missing-marker control retained otherwise passing functional output and exercised the mandatory-marker parser. No timeout, unrelated crash, compile or licence failure counted as a detection.

## Preserved baselines

- `PASS COHERENT cases=71 checks=1477 accepted=82 completed=81 aborted=1 contention_waits=26 seed=0x28a6beef`; native exit 0.
- `PASS TWO_CORE_PROGRAMS checks=135 accepted=6 completed=6 waits=31`; native exit 0.
- `PASS TWO_CORE_CONCURRENT checks=106 accepted=2/2 completed=2/2 simultaneous=1 busy_waits=26`; native exit 0.
- `BRIDGE_CONTRACT_PASS checks=159 accepted=4 completed=3 aborted=1 stalls=14`; native exit 0.
- `RESET_COMMIT_PASS checks=163 accepted=8 completed=5 aborted=3 commits=3 resets=5`; native exit 0.
- `PASS TWO_CORE_SHARED mode=store_store checks=106 accepted=2/2 completed=2/2 simultaneous=1 busy_waits=26 invalidation_waits=2 final=29 load0=29 load1=29`; native exit 0.
- `PASS TWO_CORE_SHARED mode=read_write checks=106 accepted=2/2 completed=2/2 simultaneous=1 busy_waits=25 invalidation_waits=2 final=29 load0=17 load1=17`; native exit 0.

## Tools, reproduction and byte provenance

- questa: `Questa Altera Starter FPGA Edition-64 vsim 2025.2 Simulator 2025.05 May 31 2025`.
- modelsim: `Model Technology ModelSim - INTEL FPGA STARTER EDITION vsim 2020.1 Simulator 2020.02 Feb 28 2020`.

Questa compilation reports `vlog-222` for the deprecated `-modelsimini` compile option. Optimization with `+acc` reports `vopt-10908`; the separate `onerror` warning is also retained in raw logs. These are not reported as zero-warning runs. Portable ModelSim runs retain their original zero-error/zero-warning requirement.

Run the exact tested entry point from a clean detached checkout of the tested revision, using an unused output directory:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/run_coherent_milestone.ps1 -OutputDir C:\coherent-reproduction-new -ExpectedEnvironmentSha 887a66d886f717dd655540ee3aff667adc092f69
if ($LASTEXITCODE -ne 0) { throw 'Coherent milestone failed or was incomplete' }
```

The original executed command paths and source/input hashes are in the retained JSON and command receipts. Raw VCDs retain captured bytes under the scoped `-text` policy; the capture crosswalk records original and committed SHA-256 separately. Figures derive from these VCDs and do not decide functional correctness.

## Limits

Functional coverage, constrained randomization and the original licence-blocked advanced ALU/APB environments: **NOT RUN**. Deterministic scenario counts are not covergroup coverage. The implemented scope is the bounded write-through I/S/E word-memory subsystem and ADDI/LW/SW/JAL core memory interaction. Full inherited AXI/peripheral SoC, full coherence/AXI/ISA compliance, dirty writeback, coverage closure, synthesis, timing, FPGA and hardware remain unverified separate milestones. Historical evidence, licences and attribution are preserved.

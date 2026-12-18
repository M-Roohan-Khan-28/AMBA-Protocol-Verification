# AMBA Protocol Verification

[Open-source constrained ALU and APB study](studies/alu_apb/README.md) runs 256 solver-generated draws and independently reconciles 19 exported functional counters. It is separate from the locked UVM/SVA milestones.

Reusable verification for bounded RTL interfaces and memory systems. The accepted deterministic UVM/SVA milestones are complete within their documented contracts. [Verified milestones, exact source locks, raw evidence and tested reproduction](docs/VERIFIED_MILESTONES.md) is the authoritative current index.

## Two distinct evidence layers

- **Original locked technical release:** eleven required suites passed from full-SHA detached source clones: ten DUT repositories plus this shared AMBA repository. Its own portable driver/monitor suite contains eleven internal simulations. [Immutable release and reproduction](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/73e948a3f9f200b590421afe5893d055a000d33b/reports/technical-release-2026-11-08/RELEASE_SUMMARY.md); [historical lock guide](docs/PORTFOLIO_REGRESSION.md).
- **Later deterministic UVM/SVA milestones:** individually executed and qualified environments for the targets below. There is no newly executed combined advanced aggregate. The shared APB environment covers two DUT repositories; its nine substeps are not counted twice.

| Environment | Accepted required inventory | Contract and current evidence |
| --- | --- | --- |
| WIDTH=8 ALU | 26 semantic entries; separate 32 executor / 21 integration controls | [Independent sampled ALU checks](docs/DETERMINISTIC_ALU_UVM.md), [accepted evidence](docs/VERIFIED_MILESTONES.md#alu) |
| Shared APB | 9 substeps across two real RAM adapters and a synthetic responder | [APB guide](docs/ADVANCED_APB.md), [accepted evidence](docs/VERIFIED_MILESTONES.md#apb-shared) |
| AXI4-Lite | 23 substeps | [Slave/master/integration guide](docs/DETERMINISTIC_AXIL_UVM.md), [accepted evidence](docs/VERIFIED_MILESTONES.md#axi4-lite) |
| AXI4 DMA | 47 substeps | [Independent channel and byte-oracle guide](docs/DETERMINISTIC_DMA_UVM.md), [accepted evidence](docs/VERIFIED_MILESTONES.md#dma) |
| AHB-Lite RAM | 44 substeps | [Pipelined address/data and ERROR contract](docs/DETERMINISTIC_AHB_UVM.md), [accepted evidence](docs/VERIFIED_MILESTONES.md#ahb) |
| Two-way cache array | 20 substeps | [Explicit-way storage/lookup guide](docs/DETERMINISTIC_CACHE_UVM.md), [accepted evidence](docs/VERIFIED_MILESTONES.md#cache) |
| VGA framebuffer/raster | 37 substeps | [Public-pin scheduling guide](docs/DETERMINISTIC_VGA_UVM.md), [accepted evidence](docs/VERIFIED_MILESTONES.md#vga) |
| RV32I AXI4-Lite subset SoC | 25 entries; separate 32 executor / 5 controller groups | [Accepted merged-source evidence](docs/VERIFIED_MILESTONES.md#rv32i-soc) |
| Coherent word-memory subsystem | 46 entries; separate 32 executor / 35 integration controls | [Independent memory/core guide](docs/COHERENT_UVM.md), [accepted evidence](docs/VERIFIED_MILESTONES.md#coherent) |

All listed accepted enclosing executions exited 0. Vectors, transactions, comparisons, assertion controls and runner fixtures are different measures; they are not added into a coverage total. Each immutable report identifies its exact tools, seed, DUT locks, inventory, raw logs, fault controls and reproduction command. Evidence-only documentation commits do not require an HDL rerun when execution inputs are unchanged.

## Scope, provenance and history

Functional coverage, constrained randomization and the **original licence-blocked advanced ALU/APB environments remain NOT RUN**. Those original environments are distinct from the completed deterministic ALU/APB UVM/SVA environments. Full protocol, coherence and ISA compliance, coverage closure, synthesis, timing, FPGA and hardware validation remain separate unverified work.

Source licences, notices, Talib/M. Roohan Khan attribution and source ancestry are preserved; see [provenance](docs/PROVENANCE.md). No current claim replaces a historical failed attempt or establishes an unproven USB, OS, optimizer or persistence root cause.

- [Historical README and dated investigations](docs/history/README_2026-12-06.md)
- [Historical RV32I journal records](docs/history/RV32I_RUN_JOURNAL_2026-12-06.md)
- [Original portable requirements matrix](docs/VERIFICATION_MATRIX.md) and [historical portable results](docs/RESULTS.md)
- [Addressed response-order backlog](docs/PORTFOLIO_REGRESSION.md#addressed-verification-backlog)

This closeout changes documentation and status only. No simulator, executor/controller qualification, fault campaign, WPR capture or decoder ran for it.

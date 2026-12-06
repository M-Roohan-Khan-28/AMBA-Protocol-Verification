# Verified bounded portfolio milestones

Current documentation reconciliation: 6 December 2026. This is a non-executable evidence index. It changes no runner, executable inventory, source lock, RTL, testbench or accepted report. Tested source, inventory and evidence/documentation commits are distinct identities. Follow each immutable reproduction link and use its pinned source, installed tools and fresh output paths.

## How to read these results

The original locked release below executed **eleven required suites: ten DUT repositories and the shared AMBA repository**. Later deterministic UVM/SVA milestones were executed individually. **No combined advanced aggregate has been executed or claimed.** Shared APB results cover two DUT adapters in one nine-substep environment; those nine substeps are counted once. Runner fixtures, assertion controls, transactions, vectors, scenarios and comparisons are different units, not a coverage percentage.

| Target | Current bounded advanced evidence |
| --- | --- |
| [ALU-RTL-Verification](https://github.com/M-Roohan-Khan-28/ALU-RTL-Verification) | [WIDTH=8 ALU](#alu): 26 semantic entries; separate 32 executor / 21 integration controls |
| [APB-Interface-Verification](https://github.com/M-Roohan-Khan-28/APB-Interface-Verification) | [Shared APB](#apb-shared): adapter 0, 1,280 transfers / 2,048 comparisons |
| [APB-Modports-Verification](https://github.com/M-Roohan-Khan-28/APB-Modports-Verification) | [Shared APB](#apb-shared): adapter 1, 560 transfers / 848 comparisons |
| [AHB-Lite-RAM-Interface](https://github.com/M-Roohan-Khan-28/AHB-Lite-RAM-Interface) | [AHB-Lite](#ahb): 44 required entries |
| [Two-Way-Cache-RTL](https://github.com/M-Roohan-Khan-28/Two-Way-Cache-RTL) | [Explicit-way cache](#cache): 20 required entries |
| [VGA-SRAM-Framebuffer](https://github.com/M-Roohan-Khan-28/VGA-SRAM-Framebuffer) | [Raster/framebuffer](#vga): 37 required entries |
| [AXI4-Lite-Memory-Interface](https://github.com/M-Roohan-Khan-28/AXI4-Lite-Memory-Interface) | [AXI4-Lite](#axi4-lite): 23 required entries across slave/master/integration |
| [AXI4-DMA-Subsystem](https://github.com/M-Roohan-Khan-28/AXI4-DMA-Subsystem) | [DMA](#dma): 47 required entries |
| [RV32I-AXI4-Lite-SoC](https://github.com/M-Roohan-Khan-28/RV32I-AXI4-Lite-SoC) | [RV32I subset SoC](#rv32i-soc): 25 entries; separate 32 executor / 5 controller groups |
| [RV32I-Coherent-Memory-SoC](https://github.com/M-Roohan-Khan-28/RV32I-Coherent-Memory-SoC) | [Coherent word memory](#coherent): 46 entries; separate 32 executor / 35 integration controls |
| [AMBA-Protocol-Verification](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification) | [Shared host](#amba-shared-host): original portable 11 internal simulations; hosts the environments above, not another advanced DUT result |

<a id="original-release"></a>
## A. Original locked eleven-project technical release

Tested runner checkout: `9820035daf9a63f5bbf4fa14c2621a65a746cd85`. Runner script revision: `d6a0c6129eee66e05cc19f67a6341e4ed6acec24`. `scripts/portfolio_suites.json` revision: `bc9197700d29e1e7291adf78975d8eaa1ce04acb`; SHA-256 `D55696EB9A301BC3A17A195BE1B4A9FE1CF88DC32EE6DB565F6CD0C8ED7A3CC0`. Accepted evidence commit: `73e948a3f9f200b590421afe5893d055a000d33b`. **11/11 required PASS; aggregate and actual wrapper exits 0**. Two original advanced ALU/APB environments were NOT RUN. These locks remain historical and unchanged; they are not retargeted to current main.

[Immutable summary and tested reproduction](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/73e948a3f9f200b590421afe5893d055a000d33b/reports/technical-release-2026-11-08/RELEASE_SUMMARY.md) · [Raw aggregate results](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/73e948a3f9f200b590421afe5893d055a000d33b/reports/technical-release-2026-11-08/portfolio-merged-main/results.json). ModelSim 2020.1; individual seeds and source checks are recorded there.

| Required suite | Tested source lock | Actual recorded result |
| --- | --- | --- |
| ALU-RTL-Verification | `d87cb160e86f50f74b2836d247d3384e0c03fdba` | 524288 tuples; 1579002 comparisons |
| APB-Interface-Verification | `e30fd5242a1e84be92107d6be75652220748a8a7` | 2697 checks |
| APB-Modports-Verification | `7fd99b382e13faa7a839610b63063a72748f4bf3` | 12488 checks |
| AHB-Lite-RAM-Interface | `659fba67ce85a01643cceca2c8d1e67ea3903995` | 924 checks |
| Two-Way-Cache-RTL | `b6246eff1380aa0fb7812de9fccaf12b849fa1ca` | 1639 checks |
| VGA-SRAM-Framebuffer | `8e257d11b1964fe82d4d4f3c3192b6a315d3b93d` | 29588940 comparisons; 7 original checks; 8 reset temporal checks |
| AXI4-Lite-Memory-Interface | `faf43379b24a524999eb2c8ad7e100cde35054c3` | 7 functional tests; 1 legal/8 negative checker controls |
| RV32I-AXI4-Lite-SoC | `dd574d8fa19810db110844d8f79b3862a7a93190` | 24 functional runs; 1 legal/8 negative checker controls |
| AXI4-DMA-Subsystem | `a2d3d57edaa9eb441f3289bf5320f4df2f074144` | 40 cases |
| AMBA-Protocol-Verification | `c5f75cb35b95b3f43da4da44e65df3ec675fb17e` | 11 internal simulations |
| RV32I-Coherent-Memory-SoC | `5f7837cc04f20689db64f1a2fc1264f86b6b44f2` | 71 subsystem scenarios; separate 135/106/159/163/106/106 core/bridge checks |

## B. Individually executed deterministic UVM/SVA milestones

All entries below have accepted complete merged-source evidence with enclosing exit 0. Only the executions named in those reports are claimed. Older passing candidate runs, fault campaigns and failed attempts remain separate; a later PASS does not establish the cause of an earlier USB, operating-system, optimizer or persistence failure.

<a id="alu"></a>
### ALU-RTL-Verification

WIDTH=8 known-input deterministic ALU UVM/SVA; all eight implemented opcodes; no clock/reset/handshake.

Tested AMBA environment: `ea923ec7984a1bcf3936c2317245de5191f4392e`. DUT lock: `d87cb160e86f50f74b2836d247d3384e0c03fdba`. Inventory `verification/alu_uvm/inventory.json`: `251dcced6508b56389b472ea144db6d9947817d0`. Executor origin: `5fa85d0db3ec959defdf602d9c614fd145dfcb14`. Evidence commit: `c6c921d147a79fd758306a8f2fc814829651bc53`; project documentation merge: `8c2fd4253e378d4ca6f55f3ca0ece6d2b565c00b`.

Accepted: **32 executor controls, 21 integration controls, 26 semantic entries**; aggregate/worker/controller/enclosing and serial reproduction exits **0**. The semantic inventory includes 79 predicates, five legal/five negative SVA controls and eleven fault parents (intended child exit 1). UVM smoke: 18 vectors / 54 comparisons; directed: 482 / 1,446; exhaustive: 524,288 / 1,572,864. The separate portable gate retains 1,380 checks and 524,288 exhaustive tuples / 1,579,002 comparisons. These counts are not added together.

[Summary](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/c6c921d147a79fd758306a8f2fc814829651bc53/reports/alu-owned-merged-2026-12-06/SUMMARY.md) · [Result record](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/c6c921d147a79fd758306a8f2fc814829651bc53/reports/alu-owned-merged-2026-12-06/RESULTS.json) · [Raw full-run records](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/tree/c6c921d147a79fd758306a8f2fc814829651bc53/reports/alu-owned-merged-2026-12-06/raw/full) · [Tested reproduction](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/c6c921d147a79fd758306a8f2fc814829651bc53/reports/alu-owned-merged-2026-12-06/REPRODUCE.md). Historical baseline: [original locked release](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/73e948a3f9f200b590421afe5893d055a000d33b/reports/technical-release-2026-11-08/RELEASE_SUMMARY.md).

Other widths and X/Z behavior unverified; functional coverage, constrained randomization, original advanced ALU/APB NOT RUN. No coverage closure or synthesis/timing/FPGA/hardware. Historical native/USB/optimizer causes unresolved; no general lifecycle-repeatability claim.

<a id="apb-shared"></a>
### APB-Interface-Verification and APB-Modports-Verification — shared environment

One shared deterministic UVM/SVA environment: two actual APB RAM adapters and a synthetic wait/error qualification responder; do not count its nine substeps twice.

Tested AMBA environment: `8b9e32171408eaa71fc8e5008128c8b0a8ee6709`. Accepted evidence merge: `d826c798bc7c1d07204a2db414128f6f0774d0fe`. Inventory: `scripts/run_apb_uvm.py (embedded finite substeps; no standalone inventory JSON)` at `a05127c3743eba62af2668adce3740c458fc060c`. Source-lock file: `verification/apb_uvm/sources.json` at the tested environment.

- APB-Interface-Verification DUT/source lock: `e30fd5242a1e84be92107d6be75652220748a8a7`.
- APB-Modports-Verification DUT/source lock: `7fd99b382e13faa7a839610b63063a72748f4bf3`.

Accepted **9/9 required substeps**, aggregate and actual wrapper exits **0**. Three UVM targets; five individually identified negative SVA controls plus one legal control.

| Shared target | Accepted transfers | Independent comparisons | Resets / aborts |
| --- | ---: | ---: | --- |
| APB interface, adapter 0 | 1,280 | 2,048 | 3 / 1 |
| APB modports, adapter 1 | 560 | 848 | 3 / 1 |
| Synthetic wait/error responder, adapter 2 | 554 | 840 | 4 / 2 |

The synthetic responder is a qualification target, not another published DUT. The shared assertion controls and nine-substep result are not duplicated per repository.

[Summary](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/d826c798bc7c1d07204a2db414128f6f0774d0fe/reports/advanced-apb-merged-2026-11-08/SUMMARY.md) · [Raw results](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/d826c798bc7c1d07204a2db414128f6f0774d0fe/reports/advanced-apb-merged-2026-11-08/run/results.json) · [Actual wrapper](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/d826c798bc7c1d07204a2db414128f6f0774d0fe/reports/advanced-apb-merged-2026-11-08/wrapper.json) · [Tested reproduction](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/d826c798bc7c1d07204a2db414128f6f0774d0fe/reports/advanced-apb-merged-2026-11-08/SUMMARY.md#tested-reproduction-command).

Original eleven-project release: interface 2,697 contract checks; modports 12,488 checks. Advanced merged closeout did not rerun portable inventory or earlier fault-data/capability campaigns. [Historical locked release](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/73e948a3f9f200b590421afe5893d055a000d33b/reports/technical-release-2026-11-08/RELEASE_SUMMARY.md).

Interface is 64x32-bit RAM with low-bit aliasing and zero wait; modports four aligned words with invalid-address errors; synthetic two-wait responder is not a third published DUT. Coverage-mode compile does not imply execution/export; no UCDB/exported functional coverage.

<a id="axi4-lite"></a>
### AXI4-Lite-Memory-Interface

UVM initiator for RTL slave, UVM responder for RTL master, existing RTL integration; request-to-bus exactly-once oracle and separate assertion controls.

Tested AMBA environment: `cdbb7b1d2e1ae73e621f9de884119c44b19efd99`. Accepted evidence merge: `60b2db25bf007b17d530389cb26a71578f5c28f8`. Inventory: `scripts/run_axil_uvm.py (embedded finite substeps; no standalone inventory JSON)` at `1263410134a27dda2c93741c3aa526001bf4469a`. Source-lock file: `verification/axil_uvm/sources.json` at the tested environment.

- AXI4-Lite-Memory-Interface DUT/source lock: `faf43379b24a524999eb2c8ad7e100cde35054c3`.

Accepted **23/23 required substeps**, aggregate and actual wrapper exits **0**. Three real-RTL UVM targets; 14 SVA controls (13 negative/one legal); six request-oracle controls (four duplicate negative/two legal reset-accounting).

Slave/master/integration: **274 / 240 / 208 completed transactions**, respectively; **1,577 / 1,207 / 1,044 comparisons**. Master accounting: 244 requests = 240 completions + 4 reset cancellations. Integration: 210 = 208 + 2. Old-versus-corrected duplicate controls and five data/address/progress faults remain separately preserved corrective evidence; that older campaign was not rerun by this merged 23-entry closeout.

[Summary](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/60b2db25bf007b17d530389cb26a71578f5c28f8/reports/axil-uvm-merged-2026-11-09/SUMMARY.md) · [Raw results](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/60b2db25bf007b17d530389cb26a71578f5c28f8/reports/axil-uvm-merged-2026-11-09/run/results.json) · [Actual wrapper](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/60b2db25bf007b17d530389cb26a71578f5c28f8/reports/axil-uvm-merged-2026-11-09/wrapper.json) · [Tested reproduction](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/60b2db25bf007b17d530389cb26a71578f5c28f8/reports/axil-uvm-merged-2026-11-09/SUMMARY.md#reproduce-the-merged-source).

Original technical release: seven functional tests and one legal/eight expected-negative portable checker controls. Old/corrected duplicate and five data/address/progress faults remain separately preserved corrective evidence, not rerun by this merged 23-entry closeout. [Historical locked release](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/73e948a3f9f200b590421afe5893d055a000d33b/reports/technical-release-2026-11-08/RELEASE_SUMMARY.md).

Bounded 16-word, 32-bit, single-clock contract. Master offers AW/W together and has no external B/R backpressure or completion-ready input. No multiple-outstanding/overlapping read-write arbitration or complete reset/parameter/PROT/unknown-value compliance claim.

<a id="dma"></a>
### AXI4-DMA-Subsystem

Bounded independent AW/W DMA channels, CSR controls, byte-masked oracle, ordered burst/beat/accounting and malformed-target controls.

Tested AMBA environment: `54833a559d7afbc741c08f41f7df6b3dd24a2b52`. Accepted evidence merge: `5fa38d68d56426fdc01388a5bd885316e867a457`. Inventory: `verification/dma_uvm/inventory.json` at `e6fbb510aa88b1f5aa8a7cc04926eeefbfb5be4d`. Source-lock file: `verification/dma_uvm/sources.json` at the tested environment.

- AXI4-DMA-Subsystem DUT/source lock: `a2d3d57edaa9eb441f3289bf5320f4df2f074144`.

Accepted **47/47 required substeps**, aggregate and actual wrapper exits **0**. 30 SVA (one legal/29 negative); seven functional groups with 68 scenarios; ten fault parents whose intended child wrappers exit one.

Functional groups: **68 scenarios / 150,777 comparisons**, 90 commands, 87 terminal outcomes and three reset cancellations; 69 successes and 18 errors. Those outcomes include intentional error cases and are not a count of passing DUT transfers.

[Summary](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/5fa38d68d56426fdc01388a5bd885316e867a457/reports/dma-uvm-merged-2026-11-10/SUMMARY.md) · [Raw results](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/5fa38d68d56426fdc01388a5bd885316e867a457/reports/dma-uvm-merged-2026-11-10/run/results.json) · [Actual wrapper](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/5fa38d68d56426fdc01388a5bd885316e867a457/reports/dma-uvm-merged-2026-11-10/run/wrapper.json) · [Tested reproduction](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/5fa38d68d56426fdc01388a5bd885316e867a457/reports/dma-uvm-merged-2026-11-10/REPRODUCE.md).

40-case portable DMA result remains historical and was not rerun during this merged closeout. Corrective 47-entry and original 43-entry reports remain distinct. [Historical locked release](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/73e948a3f9f200b590421afe5893d055a000d33b/reports/technical-release-2026-11-08/RELEASE_SUMMARY.md).

No archived multichannel DMA, descriptor/scatter-gather, peripheral handshake, multiple outstanding/reordered traffic or arbitrary malformed recovery qualification. memory_commits counts buffered events, including a named no-commit error-policy event; not a count of modified bytes.

<a id="ahb"></a>
### AHB-Lite-RAM-Interface

Bounded AHB-Lite RAM acceptance/retirement, address/data phases, wait/error handling, independent model and strict fault runner.

Tested AMBA environment: `e58c30428d2a6348d3983c8ee3fbf9e1905629d2`. Accepted evidence merge: `b41b309ec887c58c7187c96de4452741c9bee115`. Inventory: `verification/ahb_uvm/inventory.json` at `33f33d6034165085833d5f16390f6a625d15a2bc`. Source-lock file: `verification/ahb_uvm/sources.json` at the tested environment.

- AHB-Lite-RAM-Interface DUT/source lock: `659fba67ce85a01643cceca2c8d1e67ea3903995`.

Accepted **44/44 required substeps**, aggregate and actual wrapper exits **0**. One 48-fixture runner qualification; 23 SVA controls (15 negative/eight legal); six scoreboard controls (four expected fatal/two legal); two functional groups; 11 fault parents; one portable gate.

Functional groups: **45 scenarios / 10,497 comparisons**; 1,896 offered, 1,879 accepted, 1,858 successful and 17 error responses, with separately recorded withdrawals/reset cancellations.

[Summary](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/b41b309ec887c58c7187c96de4452741c9bee115/reports/ahb-uvm-merged-2026-11-10/SUMMARY.md) · [Raw results](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/b41b309ec887c58c7187c96de4452741c9bee115/reports/ahb-uvm-merged-2026-11-10/run/results.json) · [Actual wrapper](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/b41b309ec887c58c7187c96de4452741c9bee115/reports/ahb-uvm-merged-2026-11-10/run/wrapper.json) · [Tested reproduction](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/b41b309ec887c58c7187c96de4452741c9bee115/reports/ahb-uvm-merged-2026-11-10/REPRODUCE.md).

Portable gate reran: 924 pin comparisons, three malformed-master controls and one legal hold, exit zero. Obsolete single-cycle-ERROR legacy bench remains historical. First merged attempt failed across recorded host sleep; preserved separately from the passing second fresh clone. [Historical locked release](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/73e948a3f9f200b590421afe5893d055a000d33b/reports/technical-release-2026-11-08/RELEASE_SUMMARY.md).

48 altered-record fixtures are not induced simulator crashes. No full AHB, HBURST/interconnect expansion or additional transfer-size qualification.

<a id="cache"></a>
### Two-Way-Cache-RTL

Two ways/four sets/three-bit tags/eight-bit entries, explicit-way synchronous writes, asynchronous reset, combinational lookup and way-zero duplicate priority.

Tested AMBA environment: `b9c35a85113c99715ede572ab1f5dd94574b23e6`. Accepted evidence merge: `4496a567b852fb17c44b94ff8a23c1fccf9ffaa9`. Inventory: `verification/cache_uvm/inventory.json` at `9c74c35e0c2616a09af8824d2d85754738b5303a`. Source-lock file: `verification/cache_uvm/sources.json` at the tested environment.

- Two-Way-Cache-RTL DUT/source lock: `b6246eff1380aa0fb7812de9fccaf12b849fa1ca`.

Accepted **20/20 required substeps**, aggregate and actual wrapper exits **0**. One 27-fixture runner qualification; six negative/one legal SVA controls; smoke/functional groups; nine intended fault parents; portable gate.

Functional groups: **79 scenarios**, **5,111 settled observations / 10,222 comparisons**, 402 write commits and two reset-blocked write clocks.

[Summary](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/4496a567b852fb17c44b94ff8a23c1fccf9ffaa9/reports/cache-uvm-merged-2026-11-10/SUMMARY.md) · [Raw results](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/4496a567b852fb17c44b94ff8a23c1fccf9ffaa9/reports/cache-uvm-merged-2026-11-10/run/results.json) · [Actual wrapper](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/4496a567b852fb17c44b94ff8a23c1fccf9ffaa9/reports/cache-uvm-merged-2026-11-10/run/wrapper.json) · [Tested reproduction](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/4496a567b852fb17c44b94ff8a23c1fccf9ffaa9/reports/cache-uvm-merged-2026-11-10/REPRODUCE.md).

Portable gate reran: seven legacy checks and 1,639 contract comparisons (324 writes/two later resets), exit zero. [Historical locked release](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/73e948a3f9f200b590421afe5893d055a000d33b/reports/technical-release-2026-11-08/RELEASE_SUMMARY.md).

No automatic replacement, refill, writeback or coherence; no X-injection qualification for known-output guard.

<a id="vga"></a>
### VGA-SRAM-Framebuffer

Bounded internal framebuffer/raster public-pin oracle, writes and asynchronous reset, measured video captures and reconstructed frame.

Tested AMBA environment: `cfa22d34d5a14caf25c6ffc0e613c6d6264f1fbd`. Accepted evidence merge: `29779900d27981199c23325c9977911227f8c7a8`. Inventory: `verification/vga_uvm/inventory.json` at `20c9eaa4d79209fb46323451be0783f1d8fe6df2`. Source-lock file: `verification/vga_uvm/sources.json` at the tested environment.

- VGA-SRAM-Framebuffer DUT/source lock: `8e257d11b1964fe82d4d4f3c3192b6a315d3b93d`.

Accepted **37/37 required substeps**, aggregate and actual wrapper exits **0**. One 49-fixture runner qualification; six negative/four legal SVA; smoke/functional groups; eight extra unmodified controls; 14 intended fault parents; portable gate; measured-evidence gate.

Principal run: **30 scenarios**, **8,622,612 observations / 51,735,672 comparisons**, 9,882 valid write edges and 14 ignored attempts. Eight additional unmodified control scenarios and the portable baseline are separate.

[Summary](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/29779900d27981199c23325c9977911227f8c7a8/reports/vga-uvm-merged-2026-11-28/SUMMARY.md) · [Raw results](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/29779900d27981199c23325c9977911227f8c7a8/reports/vga-uvm-merged-2026-11-28/run/results.json) · [Actual wrapper](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/29779900d27981199c23325c9977911227f8c7a8/reports/vga-uvm-merged-2026-11-28/wrapper.json) · [Tested reproduction](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/29779900d27981199c23325c9977911227f8c7a8/reports/vga-uvm-merged-2026-11-28/REPRODUCE.md).

Portable gate reran: seven legacy checks, eight reset-edge checks and 29,588,940 raster comparisons; three simulator exits and wrapper exit zero. [Historical locked release](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/73e948a3f9f200b590421afe5893d055a000d33b/reports/technical-release-2026-11-08/RELEASE_SUMMARY.md).

No external SRAM, exposed pixel clock, double buffering/frame-update atomicity, physical display/board clocks or new-resolution qualification.

<a id="rv32i-soc"></a>
### RV32I-AXI4-Lite-SoC

Bounded 31-instruction RV32I subset, deterministic single-master AXI4-Lite SRAM, CPU/bus/reset accounting.

Tested AMBA environment: `f41d9daf1d7e7260113c3709c7c83ebcdc77102a`. SoC DUT/executor source: `5fa85d0db3ec959defdf602d9c614fd145dfcb14`. Inventory `verification/rv32_uvm/inventory.json`: `c37e96562aaaa6a0a3ee846add49057ff863065d`. Accepted evidence is in the SoC repository at `60401d070c85bf0729f392d038f21de47981d9b3`.

Accepted **32 executor controls, five controller groups, 25 required entries**; worker/controller/enclosing exits **0/0/0**, retained process handles signalled, no unresolved owned processes. The inventory includes 16 functional scenarios, one legal/eleven negative assertion controls, seven fault parents (intended child exit 1) and the preserved 24-functional-run plus one-legal/eight-negative checker baseline.

[Summary](https://github.com/M-Roohan-Khan-28/RV32I-AXI4-Lite-SoC/blob/60401d070c85bf0729f392d038f21de47981d9b3/reports/rv32i-uvm-merged-2026-12-05/SUMMARY.md) · [Result record](https://github.com/M-Roohan-Khan-28/RV32I-AXI4-Lite-SoC/blob/60401d070c85bf0729f392d038f21de47981d9b3/reports/rv32i-uvm-merged-2026-12-05/RESULTS.json) · [Raw inventory results](https://github.com/M-Roohan-Khan-28/RV32I-AXI4-Lite-SoC/blob/60401d070c85bf0729f392d038f21de47981d9b3/reports/rv32i-uvm-merged-2026-12-05/raw/inventory-merged/results.json) · [Acceptance record](https://github.com/M-Roohan-Khan-28/RV32I-AXI4-Lite-SoC/blob/60401d070c85bf0729f392d038f21de47981d9b3/reports/rv32i-uvm-merged-2026-12-05/raw/MERGED_ACCEPTANCE.json) · [Tested reproduction](https://github.com/M-Roohan-Khan-28/RV32I-AXI4-Lite-SoC/blob/60401d070c85bf0729f392d038f21de47981d9b3/reports/rv32i-uvm-merged-2026-12-05/REPRODUCE.md). Historical baseline: [original locked release](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/73e948a3f9f200b590421afe5893d055a000d33b/reports/technical-release-2026-11-08/RELEASE_SUMMARY.md).

Full ISA/AXI compliance, peripherals/cache/refill/replacement/coherence, coverage closure and physical implementation unverified. Coverage/randomization/original advanced ALU/APB NOT RUN. Internal-drive accepted runs do not identify historical USB/OS/persistence root cause.

The earlier [SoC PR #5](https://github.com/M-Roohan-Khan-28/RV32I-AXI4-Lite-SoC/pull/5) is superseded by this accepted release, not merged into it. Its exact head `260a095718b11e2130bbaebbf2fce8b6f729b48c` retains [proposed requirements](https://github.com/M-Roohan-Khan-28/RV32I-AXI4-Lite-SoC/blob/260a095718b11e2130bbaebbf2fce8b6f729b48c/docs/VERIFICATION_PLAN.md#advanced-deterministic-milestone-preparation-30-november-2026) and [static preflight evidence](https://github.com/M-Roohan-Khan-28/RV32I-AXI4-Lite-SoC/blob/260a095718b11e2130bbaebbf2fce8b6f729b48c/reports/rv32i-execution-preflight-2026-11-30/STATUS.json). Those proposals are historical/unverified where not independently covered by accepted evidence.

<a id="coherent"></a>
### RV32I-Coherent-Memory-SoC

Two requester lanes, one outstanding transaction, independent byte RAM and shadow cache model, acknowledged peer invalidation, write-through clean I/S/E word caches and actual-core/bridge checks within ADDI/LW/SW/JAL.

Tested AMBA environment: `7d9ddd743248532fb390c48d6dff6425803e4492`. Unchanged DUT lock: `5f7837cc04f20689db64f1a2fc1264f86b6b44f2`. Executor origin: `5fa85d0db3ec959defdf602d9c614fd145dfcb14`. Inventory `verification/coherent_uvm/inventory.json`: `e0d7c63cd5350a446a7c8b235b03acff38cdd3c3`. Accepted evidence merge: `3cbd851e9c3f036bde0ac66af6cd80a6b3d05db1`; project documentation merge: `35754311a15ae0c91e93d75ff20b4ee47d220d01`.

Accepted **32 executor controls, 35 integration controls, 46 required entries**, all worker/controller/enclosing and actual one-command exits **0**. The 46 entries comprise 16 assertion controls (eight legal/eight negative), nine functional scenarios, 14 fault parents and seven preserved baselines. Functional checking made **1,392,273 comparisons**; issued 2,565, accepted 2,564, committed 2,537, response-available 2,561, consumed 2,560; four accepted requests were reset-aborted and one cancelled before acceptance. Each intended fault child exited 1 and its parent passed.

[Summary](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/3cbd851e9c3f036bde0ac66af6cd80a6b3d05db1/reports/coherent-owned-merged-2026-12-06/SUMMARY.md) · [Raw results](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/3cbd851e9c3f036bde0ac66af6cd80a6b3d05db1/reports/coherent-owned-merged-2026-12-06/full/results.json) · [Source/input identities](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/3cbd851e9c3f036bde0ac66af6cd80a6b3d05db1/reports/coherent-owned-merged-2026-12-06/SOURCE_IDENTITIES.json) · [Actual launch](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/3cbd851e9c3f036bde0ac66af6cd80a6b3d05db1/reports/coherent-owned-merged-2026-12-06/LAUNCH_RESULT.json) · [Tested reproduction](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/3cbd851e9c3f036bde0ac66af6cd80a6b3d05db1/reports/coherent-owned-merged-2026-12-06/REPRODUCTION.md).

All seven original baselines reran: 71 subsystem scenarios / 1,477 checks; staged core 135; concurrent core 106; bridge 159; reset/commit 163; shared stores 106; shared read/write 106. [Original locked release](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/73e948a3f9f200b590421afe5893d055a000d33b/reports/technical-release-2026-11-08/RELEASE_SUMMARY.md). No full inherited AXI/peripheral top, dirty writeback or complete coherence/ISA compliance is claimed.

<a id="amba-shared-host"></a>
### AMBA-Protocol-Verification — shared host

AMBA hosts the nine separately executed deterministic environments above, including one shared APB environment for two DUT repositories. It is not a tenth advanced execution result. Its own original portable APB/AHB/AXI driver/monitor suite passed **11 internal simulations** at source `c5f75cb35b95b3f43da4da44e65df3ec675fb17e`, within the original eleven-project release. Its [raw portable result](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/73e948a3f9f200b590421afe5893d055a000d33b/reports/technical-release-2026-11-08/portfolio-merged-main/amba-reusable-verification/output/results.json) and [locked reproduction](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/73e948a3f9f200b590421afe5893d055a000d33b/reports/technical-release-2026-11-08/RELEASE_SUMMARY.md) remain separate from the later UVM/SVA runners.

## Limits and historical disposition

**Functional coverage: NOT RUN. Constrained randomization: NOT RUN. Original licence-blocked advanced ALU/APB environments: NOT RUN.** The completed deterministic ALU/APB UVM/SVA environments are different from those preserved original environments. Requirements counters and exhaustive deterministic inputs do not establish covergroup execution, export or coverage closure.

Full coherence, AXI and ISA compliance remain unestablished. Synthesis, timing, FPGA and hardware validation are separate unverified milestones. Original licences, Talib/M. Roohan Khan attribution, source ancestry and accepted/failed evidence are preserved. Later success does not identify a historical storage, OS, optimizer or persistence root cause.

The old same-edge AXI4 B/R isolation backlog is [addressed by existing executed evidence](PORTFOLIO_REGRESSION.md#addressed-verification-backlog). The [historical README snapshot](history/README_2026-12-06.md) and [historical journal investigations](history/RV32I_RUN_JOURNAL_2026-12-06.md) retain older dated status text. They do not supersede this index. No HDL, executor/controller qualification, fault campaign, coverage probe, WPR recording or decoder was run for this documentation reconciliation.

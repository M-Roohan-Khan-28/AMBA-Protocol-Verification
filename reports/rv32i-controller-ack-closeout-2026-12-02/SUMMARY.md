# RV32I controller ACK-scope closeout — BLOCKED

Date: 2 December 2026. Owner: `M-Roohan-Khan-28` / `270144410`.

- Tested AMBA implementation candidate: `37ac62839f9899953137d08b4a34f0c088421855`.
- SoC execution source lock: `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`.
- Prior evidence base for qualification inputs: `b196176ed49272a8207cc4045aef95d666bbc147`.
- AMBA PR #23 remains draft/open; SoC PR #6 remains open; neither is merged.

## Correction applied

The `finalization-ack` fixture now scopes its temporary `bounded_io` substitution to the `outer.json` save only. Candidate `results.json` reading and hashing remain on the ordinary path. The outer-save and bounded-I/O substitutions are restored in `finally` blocks. The runner does not emit `finalization-complete.json` after the deliberately unacknowledged outer write. The controller qualifiers report process completion, unresolved ownership, and enclosing log-finalization completion separately. The complete qualifier counts `INCOMPLETE` and permits PASS only when all expected entries pass and FAIL, INCOMPLETE, and NOT RUN are zero.

This change does not explain the earlier enclosing log-close delay and does not loosen acceptance.

For attempt 02, the recorded source-file SHA-256 map is: `run_rv32_soc.py` `b04a371d85c7716b7e1df28c95f04ba435fe109941799b96ed7410b6eac63782`; `run_journal.py` `3b7681301663ac6a7a2b38a5533fbafab546452435f9be043a416652282e9d30`; `qualify_rv32_controller.py` `25b9e69906aa3ab4129c09ecbb3d78d3960abc4a07456cb24bba252005a371c1`; `qualify_rv32_controller_controls.py` `b1039d577d6917ee088a1548ef647933a0c3aedd827d1f9c7c802e438a0a4c21`; and `controller_fixture_worker.py` `f08f1563da839d537c2ac4397ef57556a3cee2704665e60f10b34e7fd72c8333`.

## Targeted no-HDL controls

The selected inventory was: prelaunch journal failure; intended worker failure with lost outer-report acknowledgement; launched controller with missing outer report; and correctly finalized intended worker failure. There were zero simulator or decoder launches.

| Attempt | Tested AMBA commit | PASS | FAIL | INCOMPLETE | NOT RUN | Qualifier exit | Result |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 01 | `6839e002b7fd58937170b24e69ebff35fe26ba5f` | 1 | 1 | 0 | 2 | 1 | Checker compared candidate hash against the qualification bundle instead of the controller-local `results.json`; preserved as a checker failure. |
| 02 | `37ac62839f9899953137d08b4a34f0c088421855` | 1 | 0 | 1 | 2 | 1 | Stopped at the enclosing controller-log finalization guard. The last two controls were not run. |

Attempt 02's prelaunch journal failure passed with a COMPLETE receipt and exit 1, as expected. In the ACK-loss case, the worker receipt was COMPLETE with expected exit 23; `outer.json` was written (4,857 bytes, SHA-256 `963024bcb561f7f39820340b46ad4fee2bcc56e9e3366731ca0017dc686d7c48`), reports `worker_exit=23`, `primary_worker_error=CONTROLLED_WORKER_FAILURE`, and `acceptance=CANDIDATE_ONLY`. Its candidate SHA-256 `6beea6c7a0d5c0b475425e63c1abd1916678bc438a6b02198e16016d1f429ae5` matches the actual controller-local `results.json`. The fault-scope log records exactly one `outer.json` save and one injected missing acknowledgement. No `finalization-complete.json` exists.

The enclosing receipt separately records `process_complete=true`, `unresolved_owned=[]`, `status=FAIL`, `exit_code=1`, and `error=FINALIZATION_UNCONFIRMED`; `log_finalization_complete=false`. The parent control stopped before its production finalization-marker validator. Consequently this attempt did **not** execute the required parent rejection as `FINALIZATION_ACK_MISSING`, did not execute the old-predicate comparison as an accepted parent control, and did not complete the enclosing log-finalization requirement. A saved-record/source predicate comparison is not substituted for that gate.

Monotonic timestamps (seconds, as recorded): outer-save caller start `3525780.2047955`; `outer.json` operation complete `3525780.2171485`; injected missing ACK `3525780.2171532`; bounded ACK wait returned false `3525785.2160925`; root process completion was observed `3525785.247336`; receipt finalization returned `3525790.2564726`. The ACK-loss result remains INCOMPLETE despite confirmed process completion and zero unresolved owned identities. The timing does not establish why the enclosing log finalization was unconfirmed.

Attempt 01 and 02 JSON, controller logs, and case receipts are retained under `attempt-01/` and `attempt-02/`. `SHA256SUMS.txt` covers those raw files and the five pinned qualification-input files. The input map is copied from evidence commit `b196...`; it maps the AMBA and SoC execution inputs and the four qualification-bundle files. Its own SHA-256 is `af1a098f6c562819192a61ceced4bb2ec96961b803988dc74ae018b469440b1a`. Bundle SHA-256 values are:

- `controller.log`: `722f80346c6dd4fa30fd5350094cd8e7558538459608f868050dd3de93f72386`
- `observation.json`: `d86ddcf2f183a8a50bcc264fbe918b78f16f71f4879504d8d6913bfa5171055f`
- `outer.json`: `3ed05ebaec3fc561ba0da05d8731c544c4275a1057cb68b2d16f358b53baf726`
- `results.json`: `9d33d2ed90a56a0984084ee12f90858be71f7cdabfffbdc465c6070efc2841c8`

## Prior SoC and ISA evidence retained separately

The previous 32-case SoC qualification remains 32/32 PASS after provenance review and was reused, not rerun. The separate `isa_varying_stalls`, scenario 4, seed `682016495` PASS remains historical at its recorded revision. Neither result clears the current controller gate.

The prior full 25-entry run remains **0 PASS / 1 FAIL / 0 INCOMPLETE / 24 NOT RUN**, wrapper timeout exit 124 at `assertion_qualification` during Questa optimization; native Questa exit was not observed. The earlier `advanced-faults-01` result remains INCOMPLETE with unresolved cause; its other 24 entries were NOT RECORDED. These reports remain unchanged.

## Assertion comparison and stop

The reported simulator was Questa Altera Starter FPGA Edition-64 `vsim 2025.2 Simulator 2025.05 May 31 2025`. The earlier `advanced-targeted-02` assertion run used `work.rv32_sva_controls`, seed `682016495`, the same installation paths and 120-second command bound; it completed in 11.515 seconds with exit 0 (one legal and eleven expected-negative detections). The later full-inventory assertion command used the same top, arguments, seed, assertion source hash, reported `modelsim.ini` path, and UVM 1.2 installation. It compiled with zero errors/warnings, then timed out at 120 seconds while the log still reported optimization; wrapper exit was 124, process completion false, native Questa exit not observed, and three owned identities remained unconfirmed at the cleanup deadline.

The UVM source input differed: earlier passing `rv32_soc_uvm.sv` SHA-256 `2240b0a0e9c47c868e820ef5dc8a2ed2d86344bef2347997501385b280012939`; later timeout input `047265c8ef372ffb1804cda9bf6554d9a0acfb50d1cb8ee44fd9b8e1494ffe44`. The changed code made delay selection explicit. This is a real compile-input difference, but existing records do not establish it as the cause. Work libraries were separate and fresh. No recorded license/lock error identifies a cause. The old native simulator outcome and the roles of the unresolved descendants were not observed.

Both historical logs name the Questa installation and UVM 1.2 path, and the same `modelsim.ini` path (`C:\MXR\Quartus\25.1\questa_fse\win64\..\modelsim.ini`), but do not record hashes for those files or the UVM package; exact historical binary/configuration identity therefore cannot be established. The passing assertion command was `vsim -c -onfinish stop -sv_seed 682016495 -L C:\MXR\Quartus\25.1\questa_fse\uvm-1.2 work.rv32_sva_controls -do "onerror {quit -force -code 1}; run -all; quit -force -code 0"`; the failed inventory used the same top, arguments, seed and command bound. Current in-place hashes, measured after the attempts, are `modelsim.ini` `6ea1cb99b3396685b126b3353b35cdcafcc026ee97e5cb415a0585a9c5972b6f`, `vsim.exe` `f32b69f6a944f605ddba774c496a92ca13a3b1c86d7f984f9b6a0167a14e2bc8`, `vopt.exe` `7b0c16e8dd03f1c24e5fc838866ce1c620982d2013d3ecb2dd6ef19ad78acd01`, and `vlog.exe` `f3419a63d42323f11a61627a690dfc4f4877f7fa892a13cedffb4ddff83bc5d5`. These current hashes do not establish what was installed at either historical run. Historical TEMP/TMP values were not recorded.

The earlier passing work library's `_opt1` directory contained 79,818,635 bytes across 24 files. The timed-out work library was separate and fresh; its partial `_opt` directory held 1,017,674 bytes across 22 files. Its `_lock` file named `CG@DESKTOP-9KOU2NO, pid = 26468`; `_opt__lock` named `CG@DESKTOP-9KOU2NO, pid = 23772`. The logs contain no optimizer licence/lock diagnostic, and those lock-file contents alone do not establish a cause. At timeout the three unresolved identities were PID/creation-FILETIME `27976/134405342783172809`, `26468/134405343813740031`, and `45428/134405343826354592`; each last wait result was 258, wait error 0, and exit-code API success returned value 124. The records did not capture executable roles for these descendants. Later PID absence does not identify the cause.

Because the required controller acceptance gate did not pass, no corrected complete controller qualifier, new assertion-only diagnostic, or new 25-entry inventory run was launched. The earlier full-inventory failure remains the only full run. Current milestone status is **BLOCKED**, not fixed or repeatable.

Functional coverage, constrained randomization, original advanced ALU/APB environments, complete RV32I/AXI compliance, synthesis, timing, FPGA, and hardware remain NOT RUN or unverified.

## Reproduction

See [`REPRODUCTION.md`](REPRODUCTION.md). It places the pinned qualification bundle outside the source checkout before detaching the tested source, verifies full SHAs and clean worktrees, explicitly disables checkout newline conversion, and keeps historical successful scopes separate from the known-failing ACK diagnostic.

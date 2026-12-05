# Actual focused qualifier save observation ? BLOCKED

5 December 2026 (Pakistan time). One actual twelve-control execution was observed; there was no preliminary save-only probe and no retry. The native qualifier and its qualified outer process owner both exited **1**. The final report save was rejected under its unchanged five-second acceptance rule. The twelve PASS labels in the later-readable report are **candidate-only**, not an accepted qualification.

## Revisions and retained qualification

- Starting AMBA PR #23 head: `a42f38f094b8a41cd678d621a48bb80cbbb63501`.
- New tested observation implementation: `8becb65f9944ae459c2024f9ead5927a58534d0a`.
- Previous qualifier candidate: `2df17d09159f200d77bec4f80b1d1f2ef038d4e7`; classifier/control logic remains unchanged.
- Unchanged SoC/DUT/executor lock: `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`.
- Unchanged inventory revision: `e848f1109b332e7fe7e3a2f26813bc71ac06877f`.
- SoC PR #6 remains open at `d86c1594e973404c0c207dd5f9b7a240c13c5006`. AMBA PR #23 remains draft/open; no merge or force push.

The isolated USB checkout was materialized using command-scoped `core.autocrlf=false`, respecting existing attributes. No global Git setting changed. **107 exact comparisons** cover the accepted controller intent's AMBA/SoC/bundle inputs, the two prelaunch source hashes, five controller source hashes, and eight executor qualification inputs. These comparisons overlap; they are not 107 independent tests. The recorded Python executable hash and executor bundle's counts, identities, hashes, ownership receipts and finalization marker also matched. Thus the prior **16/16 prelaunch**, **4/4 controller controls**, and **32/32 executor** qualifications are legitimately reused, not rerun. They do not fill new aggregate entries.

All **95/95** recorded AMBA/SoC execution-input files matched pre-execution hashes, post-execution bytes and their Git blobs. The unchanged worker/journal now match the earlier accepted LF bytes; their previous CRLF working copies are preserved. No cause or behavior change is attributed to line endings. The old failed attempt and its unaccepted twelve labels remain intact.

## Observation scope

The small `observe_rv32_focused_controls.py` wrapper installs the existing `ReportingObserver` on the same imported `soc_exec` module used by the actual focused qualifier. It calls the unchanged `qualify_rv32_failure_controls.main()` and preserves its return or exception. The original `save_json` serializes the original report; the observer hashes that already-serialized callback payload before entering the timed write. It forwards the original callback, arguments, exceptions and five-second decision unchanged. No report compaction, alternate persistence, retry, deadline change, or join was added.

The optional three-control qualifier observer now remains installed through `finish_report()`. Its snapshots are printed to the enclosing log after the final save decision, not inserted into the measured report. This later three-control execution is **NOT RUN**, because the focused prerequisite failed.

The observer has at most 128 calls and 192 events per call. It records Python line boundaries and Python profiler C-call entry/return events, original executor observations/acceptance operands, and separate later nonblocking Python thread liveness. These are **not Win32 or kernel-call observations**. Instrumentation can perturb timing. This run recorded one observed save, zero dropped calls/events and zero recorded instrumentation errors. No diagnostic write occurred inside the measured callback; snapshots were retained in the existing enclosing command log afterward.

## Actual result and measured boundary

| Scope | Actual accounting | Acceptance / exits |
|---|---|---|
| Focused twelve-control qualifier | candidate 12 PASS / 0 FAIL | report NOT ACCEPTED; required `FAILURE_QUALIFIER_CONTROLS` completion output absent; native 1, outer 1 |
| Three-control failure-reporting qualifier | 3 NOT RUN | failed prerequisite |
| Complete five-group controller gate | 5 NOT RUN | failed prerequisite |
| W-first diagnostic | NOT RUN | failed prerequisite |
| Complete 25-entry SoC inventory | 25 NOT RUN | failed prerequisite |

The exact report payload was **140,095 bytes**, SHA-256 `223db846249871592e5d13f793807dfea7e14cc1ffdb5d239e9e82386c6c3462`; later file bytes match that payload. Readability and matching bytes do not establish timely persistence acceptance.

All timestamps below are the recorded monotonic clock values from this invocation, not wall-clock times:

| Boundary | Timestamp / result |
|---|---|
| Original caller start / deadline | 10342.073419 / 10347.0733858 |
| Worker operation start | 10342.0747428 |
| Python C `open` entry / return | 10342.075048 / 10342.0771196 |
| Python C `write` entry / return | 10342.0771882 / 10345.7059385 ? **3.6287503 s** |
| Python C `flush` entry / return | 10345.7060095 / 10345.7060205 |
| Python C `fsync` entry | 10345.7060689 ? **1.3673169 s** remaining to deadline |
| Original decision timestamp | 10347.0786159; `received=false`, completion and ACK timestamps absent |
| ACK receipt observation / helper | 10347.0786546; no ACK, thread alive |
| Original rejection event | 10347.0787224; `FINALIZATION_UNCONFIRMED` |
| Observer return boundary | 10347.0787745 |
| Separate later thread observation | 10348.9810155; Python thread still alive |

At the rejection and later snapshot, **no fsync return, close completion, callback completion or ACK emission was recorded**. All four original rejection terms were true: no receipt, missing/late completion, missing/late ACK, and caller past deadline. The callback was last observed inside the Python C call for `os.fsync`; this distinguishes the current failure from a completed callback whose ACK alone was delayed. The source cause beneath that C-call boundary remains unresolved. No USB, filesystem, antivirus, scheduler or kernel cause is inferred, and no production persistence correction is justified by these observations alone. The later native process exit does not prove a timely fsync return.

The outer receipt started at 10340.5999906 with its unchanged 180-second deadline 10520.5999906. It confirmed process completion at 10352.7418544, closed its owned job successfully at 10352.7431438, and finished at 10352.7510809. Root PID 23440 / creation FILETIME 134409172843438477 was signalled with exit API success/value 1; retained member PID 4424 / FILETIME 134409172843749775 was signalled with exit API success/value 0. No unresolved owned processes remained. The outer receipt's own save was accepted; the shell recorded its actual exit 1. These native exits are separate from synthetic in-process worker return values in the focused fixtures.

## Evidence and next decision

`raw/command.log` retains the original finalization observations, the observer snapshot and traceback. `raw/controls.candidate.json` is explicitly unaccepted. `raw/supervision.json` and `raw/outer-exit.json` retain independent native/outer outcomes. `OBSERVATION.json` extracts the same logged snapshot; it is not a second run. Source copies, input pre/post checks and the exact command are included. Python was **3.14.3**; execution was normal/non-elevated. No simulator, optimizer, WPR, TraceRpt, fixture campaign or dependent qualifier was launched.

**Highest accepted scope:** the exact-byte reused 16/4/32 prerequisite records. No newly accepted focused or full aggregate exists. The next narrow decision is whether to authorize one observation below the `os.fsync` Python C-call boundary for this same report-save workload. Do not rewrite reporting, remove fsync, relax acceptance or repeat unchanged execution on this evidence. Such a native observation was not performed or authorized by this report.

Functional coverage, constrained randomization and original advanced ALU/APB environments remain **NOT RUN**. Complete RV32I/AXI compliance, synthesis, timing, FPGA and hardware remain unverified. Prior releases, source locks, licences, attribution, historical reports and other workspaces are preserved.

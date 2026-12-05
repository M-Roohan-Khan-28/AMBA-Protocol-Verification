# Native-observed focused save accepted; fresh reporting gate blocked

5 December 2026, Pakistan time. This evidence-only continuation repaired the
demonstrated WPR profile defect, accepted one actual twelve-control qualification
under native observation, and stopped at the first failed dependent gate. No
production source, DUT, executor, source lock, deadline or acceptance rule changed.
No capture, decoder, controller or focused qualifier was restarted on resumption.

## Exact attempt and inspection/capture reconciliation

The earlier `OWNER_INSPECTION.ps1` was inspection-only. Its SHA-256 was
`5fe6440c87cb412b1597a022aaeb2d033b2241787f3a397932897f0ef78bf8bb`;
`records/admin-inspection-exit.json` records action `read-only-admin-inspection`,
native exit **0**, at **10:53:45 Pakistan**. It did not record or run a qualifier.

The later owner command ran the different `capture-01/OWNER_CAPTURE.ps1`, SHA-256
`3958b4f09272261b4298f3b68d0db3231c9b031da9a6155f5196805b2f12a7b0`, invoking
`capture-01/capture_handoff.py controller`, helper SHA-256
`8e35c5c0eb8f4a466eff15ed9f67b7d2bee2cc2e8c9a90862a0b747c3179cb23`.
The exact output root is
`D:\rk-soc-261130-9d6c42\capture-repair-20261205-d14fed\capture-01`.
Its nonce is `2d6ea362d255450db2773e73b39713d6`. Controller PID **7436**,
creation FILETIME **134409248833300183**, started at approximately **11:14:43**.
The saved owner exit record reports action
`guarded-old-session-cleanup-and-one-bounded-capture`, native exit **0**, at
**11:15:39.778 Pakistan**. This is the command that printed
`SOC_TRACE_CAPTURE_SAVED`. The already-running normal worker PID **5540**,
creation FILETIME **134409238531643297**, finished capture verification and
decoding at **11:16:01.524**, actual worker exit **0**. These are distinct
inspection, capture, decoder and qualification results.

## Demonstrated setup correction and readiness

Installed WPR `-profiledetails` resolved no providers with the old braced GUID
`Name="{GUID}"` values. A comparison changing only those values to brace-free
GUIDs resolved both required providers at the original levels and keywords.
The new task-local profile additionally sets `Strict="true"`. The old profile,
failed controller and zero-qualifier attempt remain unchanged. See the raw
[paired profile observations](raw/capture/profile-comparison.json) and
[executed strict profile](source/SoCFocused-strict.wprp).

The owner controller revalidated the old, empty task-owned collector and made
one successful exact-instance cancellation, then confirmed it absent. It did
not blanket-cancel. Before releasing the normal qualifier, detailed WPR status,
native ETW query and named `logman` query confirmed the new collector and both
providers active: Kernel-File keyword **0x2f0**, Kernel-Process **0x30**, level
**5**, performance-counter clock, **128 KiB x 256** buffers. The actual instance
was `RoohanSoCFocusedD14fed`. Recorded unrelated session names matched before
and after the new capture (44 each); those broad lists remain private.

## Actual outcomes and gates

| Executed scope | Actual outcome | Observed exits |
| --- | --- | --- |
| Owner capture controller | Recording saved and task session stopped | Native **0** |
| Existing normal capture worker | Capture verification and one decode completed | Native **0** |
| Existing TraceRpt XML decode | Native success, with schema/loss limitations below | Native **0** |
| Focused twelve-control qualifier | **12 PASS / 0 FAIL**, report accepted | Native qualifier **0**, actual outer **0** |
| Fresh three-control reporting qualifier | **0 PASS / 1 FAIL / 0 INCOMPLETE / 2 NOT RUN** | Native qualifier **1**, actual outer **1** |
| Complete five-group controller gate | **5 NOT RUN** | Failed prerequisite |
| Isolated W-first diagnostic | **NOT RUN** | Failed prerequisite |
| Complete 25-entry SoC inventory | **25 NOT RUN** | Failed prerequisite |

The focused inventory and complete failed-gate accounting are in
[RESULTS.json](RESULTS.json). Exactly one `FAILURE_QUALIFIER_CONTROLS` marker was
recorded for the accepted focused run. The failed three-control qualifier still
persisted its enclosing qualification report and emitted exactly one
`QUALIFICATION_REPORT_ACCEPTED`; that marker confirms reporting, not a passing
qualification. Both outer receipts report native process completion and no
unresolved owned processes. Synthetic in-process worker return values are
separate from native process exits. No simulator was launched.

## Focused save and native correlation

The new exclusive `controls.json` write was **140,095 bytes**, SHA-256
`223db846249871592e5d13f793807dfea7e14cc1ffdb5d239e9e82386c6c3462`.
Its bytes match the earlier deterministic candidate payload; the native trace
and new execution receipts show an actual new write, not a reused PASS report.
The unchanged five-second deadline was **17962.4131208** on the monotonic clock.

| Boundary | Observed monotonic times / duration |
| --- | --- |
| Python C write | 17957.4152716 to 17960.7194679; **3.3041963 s** |
| Native Write start / OperationEnd | QPC 179574153296 to 179607194093; **3.3040797 s**, status 0, 140095 bytes |
| Python C fsync | 17960.7195134 to 17960.8402485; **0.1207351 s** |
| Native Flush start / OperationEnd | QPC 179607195339 to 179608401730; **0.1206391 s**, status 0 |
| Close return | 17960.844622 |
| Callback completion / recorded ACK | 17960.8446859 / 17960.8447128 |
| Caller decision / ACK receipt observation | 17960.8451236 / 17960.8452456; received true, thread not alive |

The four original rejection terms were false. The observer reported zero
dropped calls/events and no instrumentation errors. The historical rejected
focused-save failure was **NOT REPRODUCED in this invocation**; its prior
failure remains valid. This accepted run establishes neither a root-cause fix
nor general lifecycle repeatability.

Native attribution matches PID **24188**, creation FILETIME
**134409249003672591**, and retained conhost PID **22696**, creation FILETIME
**134409249003913142**, to their receipts. Both ETL process records show
non-elevated tokens. The target I/O used fresh thread **24316**; its lifetime
brackets the operations. File-create path/object identity and chronological
IRP start/completion pairing identify this file. Five captured QPC samples,
frequency **10,000,000**, lie within their adjacent monotonic-clock samples.
See [SCOPED_NATIVE.json](SCOPED_NATIVE.json) and
[PYTHON_OBSERVATION.json](PYTHON_OBSERVATION.json).

## Saved trace and its limits

Private ETL `trace/focused.etl`: **8,781,824 bytes**, SHA-256
`1bdf331e5b1aa55e94bb798e85a5c7599e2191540832414fdc178f94c7c0d7cd`.
Size was stable before/after the final hash. WPR stop returned **0**; the named
native query returned **4201** afterward. Final read-only queries found both
old and new task collectors absent. No later recording change was made.

The existing TraceRpt invocation ran once with `-of XML -rts`, in **20.8996912 s**,
native exit **0**, no timeout. XML was **77,414,158 bytes**, containing **61,785**
events. The header reports **2 lost events / 0 lost buffers**. Seven processing
errors affect system metadata (three error 15005, four error 111); no such errors
were observed for the two required manifest providers. Decoder success does
not mean a lossless or completely decoded trace. The positive paired events
support the measured intervals; missing events cannot prove absence.

No scheduler/context-switch, stack or device-service attribution was captured.
The intervals do not establish a USB, filesystem, antivirus or scheduler cause.
Capture/observer overhead is not quantified. Broad ETL/XML, raw pointer extracts
and unrelated session listings remain private on the USB. Only scoped extracts
and their hashes are included here. Offline parsing adjustments for XML
fractional timestamp precision and the `Status` field did not rerun decoding
or any workload, and do not change an execution result.

## Exact new blocker

The fresh three-control gate started at **18713.4018581**, after recording had
ended, with its original **180-second** outer bound. Its first case,
`command_failure_and_journal_ack`, failed before the intended synthetic command
and journal fault injection. Neither was reached or armed.

The real `progress.jsonl` **append_event** operation started at
**18714.0360699**. Its bounded callback began at **18714.0363636**, deadline
**18719.0360798**. At **18719.0453434**, ACK receipt was false and the thread
remained alive; acceptance was false at **18719.0453474**. The journal recorded
**5.0092992 s** and
`JOURNAL_OPERATION_FAILED:append_event:...:FinalizationError:FINALIZATION_UNCONFIRMED`.
There is no sub-operation observation establishing which native call was
outstanding inside that append. This trace cannot explain the later failure.

The uninjected candidate result save also failed: deadline **18724.0493273**,
`open_start` **18719.0496865**, no recorded `open_complete` by rejection,
ACK false/thread alive at **18724.0616766**, rejected at **18724.0616883**.
Later-readable results are expressly **UNACCEPTED**. The enclosing qualification
report did save successfully. Cleanup confirmed root PID **18816** and retained
member PID **3248** signalled, closed the owned job, and finished at
**18729.0080322**. Both remaining planned controls are explicitly suppressed.
No unchanged retry or dependent launch followed.

The next focused decision is observation of this actual early journal-append
failure boundary under unchanged limits. That observation is **not executed**
by this report. No production correction is justified by these records alone.

## Provenance, preservation and status

- Execution checkout: `aaabefadc2c902c80238227abdf12c75f8455fd4`.
- Tested observer implementation: `8becb65f9944ae459c2024f9ead5927a58534d0a`.
- SoC/DUT/executor: `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`.
- Inventory: `e848f1109b332e7fe7e3a2f26813bc71ac06877f`.
- **107/107** pinned file hashes still match; **95/95** execution inputs also
  match their current Git blobs. Python **3.14.3**, native non-elevated qualifier.
- Prior 16/4/32 qualifications were provenance-verified reuse, not new tests.
- [AMBA PR #23](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/pull/23)
  remains draft/open. [SoC PR #6](https://github.com/M-Roohan-Khan-28/RV32I-AXI4-Lite-SoC/pull/6)
  remains open at `d86c1594e973404c0c207dd5f9b7a240c13c5006`. Neither merged.
- Root `HANDOFF.md`, `PORTFOLIO_STATUS.md` and `CHECKPOINT.json` remain stale:
  their previously policy-denied updates were not attempted by another route.

Raw copies are indexed in [RAW_COPY_MAP.json](RAW_COPY_MAP.json); the report-local
attributes preserve their bytes. Exact executed commands and tool identities
are in [EXECUTION.json](EXECUTION.json). These are historical command records,
not an instruction to repeat the failed gate. Existing reports, releases,
licences, attribution, DUT source, USB contents and unrelated workspaces remain
unchanged. Functional coverage, constrained randomization and original advanced
ALU/APB environments remain **NOT RUN**. Complete ISA/AXI compliance, synthesis,
timing, FPGA and hardware remain unverified.

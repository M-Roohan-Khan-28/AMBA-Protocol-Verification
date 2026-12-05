# Observed reporting gate accepted; five-group controller gate blocked

5 December 2026, Pakistan time. One complete three-control qualification ran
with the existing `--observe-io` option, followed by one complete five-group
controller qualification. No production code changed. The accepted focused
12/12 result and valid 16/4/32 prerequisites were retained, not rerun. No WPR,
capture controller, decoder, simulator, optimizer or full SoC inventory ran.

| Scope | Actual accounting | Native qualifier / actual outer exits |
| --- | --- | --- |
| Retained focused qualifier | 12 PASS, accepted previously | Previous 0 / 0; not rerun |
| Observed three-control qualifier | **3 PASS / 0 FAIL / 0 INCOMPLETE / 0 NOT RUN** | **0 / 0** |
| Five-group controller qualifier | **4 PASS / 1 FAIL / 0 INCOMPLETE / 0 NOT RUN** | **1 / 1** |
| Isolated W-first diagnostic | NOT RUN | Failed predecessor |
| Full 25-entry SoC inventory | 25 NOT RUN | Failed predecessor |

These are separate inventories, not combined verification coverage. The new
three-control run is accepted for its actual scope. Its earlier uninjected
journal and later result-save failures were **NOT REPRODUCED in this observed
run**. All historical failures remain valid; no root-cause fix or lifecycle
repeatability is claimed.

## Source and execution identity

- Actual AMBA checkout: `76be845c294008dd816e0ad546f6b7e59fde4cf0`.
- Unchanged tested observer implementation: `8becb65f9944ae459c2024f9ead5927a58534d0a`.
- SoC/DUT/executor lock: `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`.
- Inventory revision: `e848f1109b332e7fe7e3a2f26813bc71ac06877f`.
- Python 3.14.3; executable SHA-256
  `cce21c0e8710e304273e98ac4b2b0f5aceb639acbcd2343cbaa5c4e81619c45b`.
- Reviewed enclosure `run_bounded_command.py` SHA-256
  `ad40d9c3cc48568a9d712801fdd9f5b6eba618f81b320db6cb96949b3355f8a7`.
- New USB task: `D:\rk-soc-261130-9d6c42\observed-three-20261205-6d82ac`.

Both source worktrees were clean before execution. Preflight verified normal,
non-elevated context, 107 pinned files and 95 exact execution-input comparisons
against the tested Git revisions. The unchanged executor qualification bundle
also matched all four recorded hashes. All 111 file comparisons still matched
after both executions. These are provenance comparisons, not additional tests.
TEMP/TMP stayed in the task's USB `tmp`; bytecode was disabled and optimization
was zero. The existing **five-second persistence**, **180-second outer**,
**90-second journal-group** and **120-second controller-mode** bounds remained
unchanged. Exact argv and output destinations are in [INTENT.json](INTENT.json)
and [stage-c2-intent.json](stage-c2-intent.json).

## Existing observer and accepted three-control result

The existing observer intercepts only `append`, `write` and `create_progress`
callbacks. It forwards original callbacks, arguments, exceptions and acceptance
decisions. It remains installed through the final qualification report save.
Its snapshot was emitted once as `REPORTING_IO_OBSERVATION` into the enclosing
log after the decisions. No instrumentation was added or acceptance changed.
The preserved `raw/stage-c1/synthetic-bundle/` files contain the qualifier's
intentional fixture text; they are not real executor qualification reports.

All three intended synthetic `isa_w_first` commands were reached. All three
journal ACK-loss injections were armed and reached. The third case's separate
result-save ACK-loss injection was also reached. All classifiers returned PASS
with empty diagnostic lists. Synthetic worker returns are in-process values,
not native simulator exits.

| Case | Injected journal target | Separate result-save control |
| --- | --- | --- |
| `command_failure_and_journal_ack` | sequence **14**, `command_receipt_observed`, label `isa_w_first` | Ordinary save accepted |
| `unconfirmed_cleanup_and_journal_ack` | sequence **14**, same event/label | Ordinary save accepted |
| `primary_and_result_ack` | sequence **14**, same event/label | Intended missing ACK rejected |

Each journal path is `<task>\stage-c1\<case>\progress.jsonl`; the third result
path is `<task>\stage-c1\primary_and_result_ack\results.json`. The exact appended
bytes were matched by the observer's SHA-256 to their saved event/sequence.
[IO_TIMELINE.json](IO_TIMELINE.json) maps all **42 append observations** to exact
events and paths and records every observed I/O boundary, original acceptance
operand and later thread observation. [OBSERVATION.json](OBSERVATION.json)
retains the complete original snapshot from the enclosing log.

There were **52 observed callbacks**: 3 progress creates, 3 intent writes,
42 appends and 4 result/report saves. **48 accepted; four intentionally rejected
for missing ACK**. No uninjected callback was rejected. There were zero dropped
calls/events and zero instrumentation errors. All 52 later thread observations
reported not alive. These are nonblocking Python observations, not native
thread-exit proofs; enclosing process receipts separately confirm completion.

For the first intended journal rejection (all times monotonic seconds):

| Boundary | Entry / return or result |
| --- | --- |
| Python C open | 20621.2882953 / 20621.2884333 |
| Python C write | 20621.2884400 / 20621.2884815 |
| Python C flush | 20621.2884839 / 20621.2884852 |
| Python C fsync | 20621.2884896 / 20621.2971908 |
| Context exit (`__exit__`, close path) | 20621.2972008 / 20621.2995318 |
| Callback completion | 20621.2995423 |
| Original deadline / decision | 20626.2874244 / 20626.2990990 |
| ACK / helper state | intentionally absent / thread not alive |

For all four intended rejections, completion was timely; ACK was intentionally
absent. The original rejection terms were `not_received=true`,
`completion_missing_or_late=false`, `ack_missing_or_late=true`, `caller_late=true`.
This is the intended control outcome, not evidence of a filesystem failure.

The final qualification report's open, write, flush, fsync and context-exit
returns were observed. Callback completion was **20645.8924944**, recorded ACK
**20645.8925052**; its original decision accepted. Exactly one
`QUALIFICATION_REPORT_ACCEPTED` and one
`RV32_FAILURE_REPORTING_QUALIFICATION_PASS cases=3` were present. Native qualifier
and actual outer exits were 0, and the outer supervision save was accepted.
The outer interval was **20617.1905771 to 20645.9655882**.

## Dependent five-group gate and exact blocker

After revalidating the complete predecessor and executor-bundle hashes, the
unchanged five-group qualifier ran once. Results were:

| Group | Qualification | Controller/subject native exit |
| --- | --- | --- |
| Existing journal controls | PASS, all four subcontrols | Qualifier 0; fixtures 0, 23, 130, 75 |
| Normal | PASS | 0 |
| Intended worker failure | PASS | 1, as expected |
| Invalid bookkeeping | PASS | 1, as expected |
| Unconfirmed worker | **FAIL** | 1; required receipt persistence absent |

The exact diagnostic is **`unconfirmed:WORKER_RECEIPT_NOT_PERSISTED`**. The
controller retained `primary_worker_error=COMMAND_DEADLINE` and the independent
`secondary_reporting_error=WORKER_RECEIPT_PERSIST_FAILED:FinalizationError('FINALIZATION_UNCONFIRMED')`.

The receipt-save target is
`<task>\stage-c2\unconfirmed\worker-receipt.json`. Its original deadline was
**20758.1279611**. The callback began **20753.1283308**, reported `open_start` at
**20753.1283374**, and had no recorded `open_complete`, write/flush/fsync/close
completion or callback completion before rejection. ACK receipt was false with
the helper alive at **20758.1330977**; acceptance was false at **20758.1331053**.
No observations were dropped. This identifies the last recorded file-open
boundary; it does not establish which native call, scheduling condition or I/O
subsystem caused the delay. The five-group run did not use the optional
three-control Python C-call observer, so finer native attribution is unavailable.

The receipt file became readable, but that does not establish timely acceptance.
The controller's separate outer-report save and neutral finalization marker
were accepted. The five-group report and enclosing supervision also persisted;
native qualifier and actual outer exits were **1/1**. Its interval was
**20742.5610339 to 20758.7012738**. W-first and the full inventory were withheld;
no retry followed.

The nested worker receipt separately recorded the intended command deadline
and unconfirmed cleanup: root PID **22180**, creation FILETIME
**134409276913515169**, retained handle **536**, wait **258**, exit API successful
with value **124**, observed **20753.10656**. That exit value does not substitute
for a signalled handle. A later enclosing controller observation of the same
identity, handle **528**, saw wait **0** at **20758.5376986**. This is later
completion only and does not revise the inner cleanup or persistence failure.
See [CONTROLLER_FAILURE.json](CONTROLLER_FAILURE.json).

## Preservation, publication and next boundary

Both enclosing ownership receipts completed with no unresolved identities.
Final read-only checks of all **82** retained PID/creation identities found
OpenProcess error 87; saved signalled-handle receipts provide the completion
evidence, rather than inferring timely completion from later PID absence.
No unrelated process was terminated. Raw copied files are byte-checked in
[RAW_COPY_MAP.json](RAW_COPY_MAP.json); report-local attributes disable newline
conversion. [POSTCHECK.json](POSTCHECK.json) retains input and process checks.

The accepted focused 12/12 result and original capture remain in the immutable
[previous report](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/76be845c294008dd816e0ad546f6b7e59fde4cf0/reports/rv32i-native-capture-2026-12-05/SUMMARY.md).
Its failed uninjected three-control attempt remains separate. The present
accepted observed gate does not retroactively fix either earlier failure.

The next focused investigation is the five-group `unconfirmed` worker-receipt
save's file-open boundary, using existing diagnostic capability where feasible.
No new capture, persistence redesign, deadline increase or production correction
is proposed or performed on this evidence. There is no remaining unexpected
outstanding operation in the accepted three-control run to diagnose.

AMBA PR #23 remains draft/open and SoC PR #6 remains open/unmerged. Their leading
status descriptions will reference this result; prior descriptions are retained.
The previously denied root `HANDOFF.md`, `PORTFOLIO_STATUS.md` and `CHECKPOINT.json`
updates were not attempted. Historical reports, source locks, DUT RTL, licences,
attribution and unrelated USB/workspace contents remain unchanged. Functional
coverage, constrained randomization and original advanced ALU/APB environments
remain **NOT RUN**. Complete ISA/AXI compliance, synthesis, timing, FPGA and
hardware remain unverified.

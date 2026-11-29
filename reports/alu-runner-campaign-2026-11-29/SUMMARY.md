# Fixed runner-qualification campaign — BLOCKED

Frozen execution source: `99786fd90edca1e623c1d1d873a5dd87efd1c812`. One new independent,
clean detached USB checkout was used. All 14 production execution inputs
matched candidate `a0e7b6dcb5b0af9786edf66b10979587f134320f` and the published manifest,
before and after the single executed stage. No production code, cases,
predicates or deadlines changed. PR22 remains open and unmerged.

| Planned stage | Actual execution | Result | Actual exit |
| --- | --- | --- | --- |
| A: unchanged full 26-case lifecycle inventory | Once; all 26 accounted for, 1 executed | 0 PASS, 1 FAIL, 25 NOT RUN | qualifier 1 / outer 1 |
| B: 79 runner predicates | Not launched after A failed | NOT RUN | none |
| C: normal selected integrated-01 | Not launched | NOT RUN | none |
| D: same selection, integrated-02 | Not launched | NOT RUN | none |

The first case, **`success`**, failed `NATIVE_EXIT_OR_TIMEOUT` because its
normal fixture exceeded the unchanged three-second invocation budget.
The actual marker is `PROCESS_LIFECYCLE_QUALIFICATION_FAIL checks=26 failures=26`:
the legacy `failures` field counts all non-PASS slots, including the 25 suppressed
NOT RUN cases. It does not mean 26 executed failures. The full report finalized,
with one full-results write and no missing case. The outer wrapper ended at
15.136254s, exit 1, without an outer timeout or infrastructure failure; its
owned tree completed. There was no retry, diagnostic companion or later stage.

## Native and persistence observations

The fixture requested hold 0.1s and exit 0. The recorded START and PARTIAL markers
are present; END is absent. Resume was at0.037085s and timeout was observed at
3.023273s. Before termination, both verified root handles returned WAIT_TIMEOUT
(258), exit code 259 and exit FILETIME 0. The root was still active according to
these observations; the record does not show an already-completed exit whose
signal alone was late. Root PID 25508 / creation 134404354322956766 and additional
owned member PID 13920 / creation 134404354323275769 are retained in raw evidence.
The unchanged production runner did not query the additional member's image;
it must not be inferred from the prior diagnostic's conhost observations.

TerminateJobObject returned at3.023669s. Root signalling was observed at
3.630505s, owned-tree completion at3.630572s, and cleanup completed within its
unchanged one-second allowance. The actual terminated-child exit was1.
The returned receipt records `timed_out=true`, `infrastructure_failure=true`,
`cleanup_complete=true` and `persistence_complete=true`; cleanup and persistence
success do not convert the original timeout to PASS.

Final persistence sequence 3 was acknowledged at7.361228s; writer exit/join was
confirmed at7.362296s, within the existing acknowledgement deadline 18.632133s.
The raw receipt file intentionally does not attest its own persistence; the
returned receipt inside qualification.json/results.json carries that acknowledgement.
One measured receipt fsync spanned0.038924–3.591137s and overlapped the timeout.
This is timing correlation, not proof of a USB, flush, scheduler or console cause.
The pre-case progress write took3.558176s before the fixture invocation began;
that elapsed time is separate from the fixture's own three-second deadline.

## Interpretation and single next investigation

The current campaign is **BLOCKED**. The historical populated-exit-fields /
nonsignalled-root failure remains unresolved; this normal invocation timeout is
not an exact reproduction. No fix or limited repeatability is established.
The next investigation is one bounded OS process/thread-wait and file-I/O trace
of this normal fixture under the unchanged 3s invocation / 1s cleanup contract,
including actual image identities and stdout/receipt I/O correlation. No tracing
tool was installed or launched, and no system setting was changed here.

The original full 26-case and79-predicate expectations remain. The historical 79
predicate pass is not a current Stage B result. Both integrated outcomes are absent,
optimizer investigation remains ineligible, and the ALU milestone is incomplete.
No simulator, optimizer, ALU smoke, HDL regression or physical implementation ran.
Functional coverage, constrained randomization and original advanced ALU/APB remain
**NOT RUN**. Full compliance, synthesis, timing, FPGA and hardware are separate.

## Source and evidence

Runner file revision `2574f0051688bfc06c265899273c147663dfb840`; inventory file revision
`57c86c379966760fc05d56f8123c05625ef04943`; lifecycle qualifier revision
`a0e7b6dcb5b0af9786edf66b10979587f134320f`. Qualified Python 3.14.3; executable SHA-256
`cce21c0e8710e304273e98ac4b2b0f5aceb639acbcd2343cbaa5c4e81619c45b`. The unchanged independent outer guard is revision
`9b1f1967d7072e571446e8972c47272628654e0b`, SHA-256 `848858e9083a1219deee67d53b5ea9c4a1d0bcd9f7ddb0983a503042e5ee3887`.
Existing outer bounds A 180s / B 120s / C 600s / D 600s and all nested values were frozen
before execution in [PLAN.json](provenance/PLAN.json).

[Four-stage ledger](provenance/CAMPAIGN.json), [actual results](RESULT.json),
[raw lifecycle result](runs/stage-a-lifecycle/results.json),
[raw failing case](runs/stage-a-lifecycle/success/qualification.json),
[outer receipt](outer/stage-a.json), [native diagnosis](DIAGNOSIS.json),
[source/hash locks](SOURCE_REVISIONS.json), [reproduction commands](REPRODUCE.md),
and [exact-copy manifest](COPIED_ARTIFACTS.json).
All new raw bytes are preserved with `** -text`; historical reports are linked,
not duplicated or overwritten. Prior [native diagnostic](../alu-native-exit-2026-11-29/SUMMARY.md)
and [native cleanup failure](../alu-native-cleanup-2026-11-29/SUMMARY.md) retain their identities.

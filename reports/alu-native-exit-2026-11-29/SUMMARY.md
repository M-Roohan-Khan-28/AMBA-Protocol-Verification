# Native process-exit diagnostic — 29 November 2026

**Historical failure: NOT REPRODUCED. Production cause remains unresolved; no semantic correction or deadline change is claimed.**

Starting PR22 head `11922b4156df35eadef6c3f6cb2157379d4c9607`; preserved production candidate `a0e7b6dcb5b0af9786edf66b10979587f134320f`.
Minimal diagnostic source `1ef11064098259be522635e6f5f2d27563dbb3d1`; single production-fixture diagnostic source `67696a52c7762f5898343f711333c18f057ac23d`.
All 14 production execution inputs match the starting revision. PR22 remains open for review.

| Predeclared condition (one invocation each) | Original-bound observation | Outcome |
| --- | --- | --- |
| Minimal normal exit | 0.415893 s; three-second invocation bound | PASS, root exit 0 |
| Minimal explicit TerminateJobObject | 0.318702 s; 26.872 ms after action start, one-second bound | PASS, root exit 1 |
| Minimal kill-on-close | 0.311663 s; 26.130 ms after action start, one-second bound | PASS; actual root exit 0 |
| Original `focus-ready-cleanup-deadline` | Job close returned 1.459315 s; original root signal observed 1.510194 s; known retained members exited by 1.510412 s | Expected-failure qualifier 1/1 PASS, exit 0 |

The two enclosing wrappers exited **0** with native/owned-tree completion, respectively
25.738752 s and 5.739219 s. These outer durations are not the inner original deadlines.
The original fixture deliberately withholds termination and correctly records the
cleanup-deadline failure. Its native receipt remains `INFRASTRUCTURE_FAILURE`,
`cleanup_complete=false` and `process_tree_complete=false`; the qualifier passes
because that expected failure and bounded fallback observations were validated.
It is not a normal successful production cleanup. Persistence completed.

All newly observed additional owned members were identified through verified
handles as `C:\Windows\System32\conhost.exe`. In the original-fixture comparison,
root PID 45820 / creation 134404333393035201 was the qualified Python image;
member PID 22736 / creation 134404333393141129 was conhost. The older historical
PID 31704 has no recorded image, so it remains unidentified. No retroactive inference is made.

The passive fixture observer used the same three handles (176/540/544), first
observed them signalled at 1.515394 s and closed them successfully after the frozen
original receipt returned. Its absolute limit was 12.459315 s (job-close return +
original one-second fallback + ten diagnostic seconds). No extra waiting was needed
after that first sample. No later signal upgraded any original outcome. The frozen
receipt SHA-256 stayed `657a409d5607d45a3d59ca0bf5c3174b11bd099fe74cefc5f6db03b3a09ed3d2`.
No native API, ownership, image or handle-close error was recorded.

Python: `3.14.3`, executable SHA-256
`cce21c0e8710e304273e98ac4b2b0f5aceb639acbcd2343cbaa5c4e81619c45b`.
Conhost: file version `10.0.26100.1`, SHA-256
`c86146188b78e484f32cc29e2331689659943b47689a85570342044f499938ac`.
No simulator/version probe ran. Flags remain suspended + extended startup +
no-window (`0x08080004`), private job kill-on-close (`0x2000`), explicit inherited
NUL stdin and task USB output handles, with assignment before resume.

[Raw minimal observations](runs/minimal-native/results.json),
[raw original-fixture observations and frozen receipt](runs/production-native/results.json),
[actual outcomes](RESULT.json), [source and executable hashes](SOURCE_REVISIONS.json),
[predeclared plan](provenance/PREDECLARED_PLAN.md),
[conditional comparison plan](provenance/PRODUCTION_COMPARISON_PLAN.md),
[exact commands](REPRODUCE.md), and [captured-byte manifest](COPIED_ARTIFACTS.json).
All raw copies retain their original bytes; report `** -text` disables Git newline
conversion. Historical reports and source locks remain unchanged.

**Interpretation and next action:** the small comparison did not distinguish a
runner/fixture source defect from intermittent native execution behavior. It does
not establish USB, console-host, scheduling or security-software causation. No I/O
variation or unchanged retry was run. The evidence-supported next action is a
separately scoped OS-level process-exit/scheduling trace of the original fixture
under unchanged bounds. Obtain that trace before resuming the blocked full gate;
do not weaken retained-handle signalling or widen deadlines from these passing samples.

The full 26-case inventory, both integrated selections, optimizer investigation and
ALU closeout remain incomplete. The prior 79-predicate pass is historical and was
not rerun here. Functional coverage, constrained randomization and original advanced
ALU/APB environments remain **NOT RUN**. Full compliance, coverage closure, synthesis,
timing, FPGA and hardware remain separate milestones.

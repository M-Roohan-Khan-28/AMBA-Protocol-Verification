# Conditional production-fixture comparison

Precondition: the three predeclared minimal conditions at diagnostic source
`1ef11064098259be522635e6f5f2d27563dbb3d1` each passed their original bound,
with verified retained-handle signals. The historical failure is NOT REPRODUCED
by those conditions. Their extra observed member images were `conhost.exe`;
the old historical member's image is still unknown.

Execute exactly one existing `focus-ready-cleanup-deadline` qualifier case.
Keep production `process_lifecycle.py`, `qualify_process_lifecycle.py`, READY,
persistence, fixture and all their deadlines unchanged from the starting PR22
head `11922b4156df35eadef6c3f6cb2157379d4c9607` (production candidate
`a0e7b6dcb5b0af9786edf66b10979587f134320f`). No other case is selected.

An isolated diagnostic companion subclasses the existing native-job class to
query executable images through verified owned process handles and to defer
closing those exact process handles. It does not duplicate the job handle.
After the original cleanup/fallback decision and native/failsafe joins, a
separate passive observer polls those retained handles with raw WinAPI calls.
It must not mutate the original native trace or substitute exit fields for a
signalled wait. It runs concurrently with the unchanged final receipt writer,
so there is no added synchronous wait in the persistence acknowledgement path.

The separate observation ends no later than the actual job-close return plus
the original one-second fallback window plus ten diagnostic seconds. Record
all offsets and distinguish final original probes from diagnostic observations.
If the original path never reaches its safe handle-close point, or the job is
still open, record a diagnostic blocker instead of closing live shared handles.

Freeze and hash the original returned receipt before awaiting any remaining
diagnostic observation. Verify it is unchanged afterwards. Keep the original
case/qualifier outcome and exit separate from diagnostic completion. Late
signalling never converts the original result to PASS. Record the fixture's
finite natural/self-expiry paths without attributing them to kill-on-close.

Use the same qualified Python, task-owned USB TEMP/TMP and log destination.
The independent enclosing owned-job guard has a 90-second diagnostic-script
bound; this does not replace or widen any production/qualification deadline.
Preserve raw qualifier outputs, original receipt, exact commands and source
hashes. No next condition is permitted if prior ownership/exit is unresolved.

This is one instrumented comparison, not repeatability evidence. If it passes,
record NOT REPRODUCED and stop. A source correction or one-factor I/O comparison
requires a newly measured concrete reason; neither is automatically authorized
by a passing comparison. Do not run the full 26-case inventory, integrated
selections, optimizer or HDL work.

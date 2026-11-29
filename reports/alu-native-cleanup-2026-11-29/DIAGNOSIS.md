# Native cleanup and complete failure reporting

Status: **BLOCKED for lifecycle repeatability and optimizer investigation**.
Corrected candidate: `a0e7b6dcb5b0af9786edf66b10979587f134320f`.
The focused correction ran from frozen development inputs whose hashes match
this commit; the 79 predicates ran from the clean committed candidate.

The original partial 23-of-24 lifecycle report remains unchanged. Its
`KeyError: process_tree_complete_seconds` masked a real unconfirmed native exit.
Its 18 PASS, 1 FAIL, 4 recorded NOT RUN and one unrecorded case remain historical
facts. Neither the usage interruption nor later process disappearance makes it pass.

## Native observation

Instrumentation-only commit `37d947abf6fa9f0a48fced325a37e7a436439133`
ran `focus-ready-delayed-persistence` once. READY was accepted at 0.223440s;
TerminateJobObject returned success at 1.538796s. Job accounting was zero at
1.538854s while the immediately preceding root wait returned WAIT_TIMEOUT.
The root returned WAIT_OBJECT_0 at 1.589522s; completion was recorded at
1.589624s, within the existing cleanup bound. This diagnostic passed.

The later five-case focused selection failed its first case,
`focus-ready-cleanup-deadline`. This control deliberately withholds termination
to exercise the existing one-second cleanup deadline, then closes the owned
kill-on-close job. That close succeeded at 1.458891s. At 2.472s, both original
and retained root handles still returned **WAIT_TIMEOUT (258)**, although
GetExitCodeProcess returned 0 and GetProcessTimes supplied exit FILETIME
`134404301782952414`. Both handles identified PID `25520`, creation FILETIME
`134404301768368115`. The retained child PID `31704` was signalled. The root
remained unconfirmed through its final wait at 2.473571s. No API or identity
error was recorded. Numeric handle reuse after a close is permitted; identity
and lifetime were checked instead of assuming globally unique handle values.

The concrete limitation is **root-handle completion was not observable within
the existing cleanup/fallback bound despite populated exit fields**. The reason
for delayed native signalling remains unresolved. The observations do not
identify a semantic source defect or establish a USB, filesystem, security
software, or scheduler cause. No speculative native cleanup fix was applied.
Successful termination, zero job count, exit fields and later PID disappearance
remain insufficient substitutes for timely native exit observation.

Raw waits, conditional API errors, retained identities, creation/exit times,
paired job accounting, termination/fallback and handle-close timestamps are
bounded in memory (96 events, 32 transitions, four stages with up to 16 handle
probes each), then captured in receipts. Invocation, cleanup, fallback and
persistence budgets are unchanged. The API interpretation follows Microsoft's
[WaitForSingleObject](https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-waitforsingleobject),
[TerminateJobObject](https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-terminatejobobject),
and [TerminateProcess](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-terminateprocess)
documentation; those references do not diagnose this host's delay.

## Reporting correction and measurement

Both delayed-writer paths first require native exit, cleanup and tree completion.
An unconfirmed native result reports `NATIVE_CLEANUP_UNCONFIRMED`; a missing or
invalid completion timestamp reports `NATIVE_COMPLETION_TIMESTAMP_MISSING`.
Real positive controls also verify a paired signalled-root/empty-job sample
and exact retained identities. Correcting the diagnostic is not a cleanup fix.

The old writer repeatedly serialized and wrote the entire growing results
object, including suppressed cases. A new bounded benchmark of seven
representative prefixes measured 27.900571s writing 14,548,779 bytes versus
0.356605s serialization. One full retained object took 3.952181s to write.
These are new measurements, not reconstructed historical write timings; they
support removing repetition without proving the historical timeout's cause.

The qualifier now predeclares all selected cases and writes compact progress.
On failure it classifies every remaining case as NOT RUN before observation
and final packaging. Executed per-case files and raw receipts remain; the full
result is written once with the existing case/receipt schema. A separate timing
record measures fixture/predicate work, process observation, serialization and
writing; its own final write is explicitly excluded from self-measurement.

The focused failure finalized **0 PASS, 1 FAIL, 4 NOT RUN**, wrapper/outer exit 1.
Its failure inventory write finished at 3.845774s, before the one full-result
write finished at 7.298021s. Fixture/predicate work took 3.808372s; report writes
took 3.494828s. The actual outer record ended at 14.646948s without timeout and
with owned-tree completion. No selected case was lost.

Two independent reporting controls then passed (wrapper/outer 0). The native
guard rejected unobserved-root/empty-job, unconfirmed cleanup and missing
timestamp records with their exact diagnostics, and accepted the legal record.
The intentional-failure child executed a healthy first fixture, applied its
precise test-only failure, exited **1**, and finalized **1 FAIL + 1 NOT RUN**.
No second fixture directory or launch existed. Its failure checkpoint finished
at 0.437923s; its sole full-result write finished at 0.492661s. Source identities,
raw hashes, actual exits and required markers were verified.

All **79/79 predicate checks passed**, wrapper/outer 0, at the corrected commit.
All original 24 lifecycle cases remain; two necessary reporting controls make
the defined inventory 26. The complete 26-case run and both integrated
selections are **NOT RUN**: the native prerequisite failed, and unchanged code
was not retried hoping for PASS. There is no clean-detached integrated pass.
Optimizer investigation is **not eligible**.

READY/IPC, serialized lifecycle transitions, actual cleanup-deadline/removal
controls and corrected persistence acknowledgement are preserved. Source locks,
DUT RTL, licences, attribution and historical reports are unchanged. No
simulator, version probe, optimizer, ALU smoke or HDL regression was launched.
Functional coverage, constrained randomization and original advanced ALU/APB
remain NOT RUN; physical implementation and hardware remain separate milestones.

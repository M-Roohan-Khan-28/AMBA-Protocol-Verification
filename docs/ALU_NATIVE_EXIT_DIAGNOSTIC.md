# Native exit signalling diagnostic plan

Starting public PR22 head: `11922b4156df35eadef6c3f6cb2157379d4c9607`.
Production lifecycle implementation remains candidate
`a0e7b6dcb5b0af9786edf66b10979587f134320f`.
This plan is saved before any new diagnostic process is launched.

Three serial minimal conditions, **one invocation each**:

1. `normal-bounded-exit`: finite Python command exits normally; observe within the
   existing three-second invocation bound. This checks launch and natural exit.
2. `explicit-terminate-job`: the finite child remains alive; invoke TerminateJobObject
   once and observe native completion within one second of the action start.
3. `kill-on-close`: same live finite child, close the sole private kill-on-close job
   handle once and observe native completion within one second of action start.

The qualified executable remains
`C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe`.
Reuse the production suspended CreateProcessW, extended startup handle list,
CREATE_NO_WINDOW, assign-before-resume and private KILL_ON_JOB_CLOSE settings.
Only stdin/stdout handles are inherited. stdin is NUL; stdout/stderr initially
use a new task-owned USB log with the same unbuffered parent file opening.
TEMP/TMP stay under this task's USB tmp directory, PYTHONOPTIMIZE=0 and
PYTHONDONTWRITEBYTECODE=1.

The minimal child uses a finite safety timer, flushes a small start marker and
signals a task-specific native event. This independent startup observation has
the same absolute three-second setup bound; it does not use the production
UDP READY callback, full fixture imports, asynchronous receipt writer or large
qualification report. The live termination actions occur 0.2 seconds after
startup notification. The normal child sleeps 0.3 seconds, the two live children
sleep eight seconds, and their independent safety timer is nine seconds.
These are labelled diagnostic conditions, not replacement production fixtures.

Record every observed owned member's image through verified process handles,
PID and creation time, retaining handles before any termination or job close.
Preserve raw wait codes, API errors when meaningful, exit information, job
accounting while its sole handle is valid, action/close timings and handle
lifetimes in bounded memory. Hash executable files after native measurement,
not during the deadline window. No extra job handle may defeat kill-on-close.

Freeze the original-bound result. Retain the same process handles for a separate
maximum ten-second diagnostic window after that bound. A later signal measures
latency and never upgrades the original outcome. Stop remaining conditions if
any prior process identity, retained-handle exit or containment remains unresolved.
No PID/name-based process termination or broad process inspection is permitted.

The existing earlier owned-job guard encloses the diagnostic script. Record its
unchanged source/hash and actual exit separately; do not credit its late cleanup
as a minimal condition's timely completion.

Adaptation rules, not automatic additional runs:

- If all minimal conditions complete within their original bounds, record the
  prior failure as NOT REPRODUCED in this comparison, then perform exactly one
  instrumented production `focus-ready-cleanup-deadline` comparison. Preserve its
  original decision and observe the same handles for a separately bounded late
  window. Do not run the lifecycle inventory.
- A single-factor NUL-versus-USB comparison requires observed evidence making
  output handling a plausible differentiator. Predeclare its exact purpose and
  one run before execution. It cannot by itself prove a USB cause.
- A demonstrated source defect permits only a focused isolated correction and
  old/new control. No production deadline or qualification predicate is widened.

No simulator, optimizer, ALU smoke, full HDL regression, full 26-case lifecycle
inventory or integrated selections belong in this diagnostic task. No prior
failure is invalidated. PR22 remains open; AMBA21 and ALU5 remain unchanged.

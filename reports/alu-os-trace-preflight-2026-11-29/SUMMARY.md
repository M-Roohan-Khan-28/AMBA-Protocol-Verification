# Normal ALU fixture OS trace — blocked before capture

Source `ef0f183098727a769ee87f0689831e31f6d919fb` is frozen in a new independent clean detached USB
checkout. All 14 production execution inputs match candidate `a0e7b6dcb5b0af9786edf66b10979587f134320f`,
the failed campaign revision and its published manifest. No production code,
predicate, deadline, source lock, DUT, licence or historical report changed.

**Observed blocker:** the current Windows token is not elevated and lacks
`SeSystemProfilePrivilege`. The documented kernel capture prerequisite is unavailable
in this session. No WPR start was attempted, so this is **not** a claimed command
rejection or automatic-approval rejection. No privilege or security setting changed.

| Operation | Actual outcome / exit |
| --- | --- |
| Owner check | M-Roohan-Khan-28 / 270144410; PR22 head matched |
| Prior process reconciliation | 30 recorded identities complete |
| WPR status | Not recording; unrelated MSDTC session preserved |
| Proposed profile parse/details | Rejected, 0xc00ce169; raw output retained |
| Installed-profile parse/details | Both exit 0; 64 MiB memory mode |
| Decoder schema query | Exit 0; all 11 requested classes available |
| WPR capture start and stop/save | NOT RUN; no exit assigned |
| Selected success qualifier and outer guard | NOT RUN; zero invocations |
| ETL decode, event loss and timeline analysis | NOT RUN / not measured |

WPR CLI reports 10.0.26100 CoreSystem; its file version is
10.0.26100.9711 (WinBuild.160101.0800). TraceRpt help reports 10.0.26100.9711, while its
file version is 10.0.26100.1 (WinBuild.160101.0800); both observations are retained.
The usual WPT install directory was absent and xperf/WPA were not found on PATH;
this is not an exhaustive claim that no other copy exists. Installed TraceRpt and
WMI schemas provide a planned decode route, not an executed decoder qualification.
USB free space was 13554765824 bytes; available RAM was
4493104 KiB at capability inspection.

The documentation-derived `DiskIOInitialization` spelling failed this installed
WPR schema, whose error explicitly lists `DiskIOInit`. A separate corrected profile
parsed successfully; the initial profile and errors are preserved. Profile details
lists eight expanded keywords and does not separately print Filename; actual name
events still require runtime verification. No trace was started during validation.

The new clone initially inherited system CRLF conversion. Its input-byte gate
rejected the checkout. Exact frozen Git blob bytes were restored for the 14 inputs,
and the index was renormalized with no staged tree change; final raw hashes and
clean status passed. Earlier local preparation failures remain recorded separately.
This is byte preparation, not a simulation or production fix.

**Cause remains unknown.** With no fresh ETL or invocation, there is no new evidence
about child startup, stdout flush return, running/ready/waiting time, sleep/END,
interpreter shutdown, receipt-writer waits or file completion. There are no task
event extracts, ETL size/hash, new result counts or measured event-loss totals.
The reserved local ETL path `D:\rk-alu-261129-3b13c9\os-trace-261129-9c4e70\trace\success.etl` does not exist.
No whole-machine trace was published.

The [prior stopped campaign](../alu-runner-campaign-2026-11-29/SUMMARY.md) remains
0 PASS / 1 FAIL / 25 NOT RUN, qualifier/outer exits 1; it is not rerun or invalidated.
Its ordinary invocation timeout remains distinct from the historical populated-exit-
fields/nonsignalled-root incident. Timing overlap alone does not establish a cause.

**Single next action:** arrange an owner-operated, permitted elevated WPR
capture/control context for the [prepared bounded plan](CAPTURE_PLAN.md), retaining
the normal fixture context. Reconcile the checkpoint before the one selected
invocation. Do not start the fixture until capture, analysis and finalization are
available; do not change privileges or use another launcher to bypass a rejection.

PR22 remains open/unmerged; AMBA21 and ALU5 are untouched. The failed full campaign
and stages B/C/D stay unchanged. Optimizer investigation remains ineligible and ALU
recovery incomplete. HDL regression, functional coverage, constrained randomization
and original advanced ALU/APB environments are NOT RUN. No full compliance, coverage
closure, synthesis, timing, FPGA or hardware result is claimed.

See [actual status](RESULT.json), [source/tool identities](SOURCE_REVISIONS.json),
[capabilities](CAPABILITY.json), [profile qualification](PROFILE_VALIDATION.json),
and [exact prepared commands](CAPTURE_PLAN.md).

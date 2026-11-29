# Prepared capture and analysis commands — NOT EXECUTED

Task root: `D:\rk-alu-261129-3b13c9\os-trace-261129-9c4e70`. Frozen clean detached source: `ef0f183098727a769ee87f0689831e31f6d919fb`.
All 14 production inputs match the prior candidate. The selected qualifier command
below is the sole authorized diagnostic invocation; the failed campaign is not resumed.

## Prerequisites and budget

This session is blocked before capture: its token is not elevated and does not contain
SeSystemProfilePrivilege. Do not try another launcher or adjust privileges/security
policy. An owner-operated, permitted elevated **WPR capture/control context** is needed;
keep the normal fixture's token and behavior unchanged. No elevation was attempted.

The installed WPR parser accepts `ALUSuccess-installed.wprp` as
`ALUSuccess.Verbose.Memory`: 64 buffers × 1024 KiB = 64 MiB, circular memory, no stacks.
The File variant is a schema compatibility definition only; **do not use -filemode**.
The XML requests ProcessThread, Loader, CSwitch, ReadyThread, Filename, FileIO,
FileIOInit, DiskIO and DiskIOInit. WPR details does not separately list Filename;
actual filename/rundown events must be checked before accepting analysis.

Predeclared continuation budget: one interval, at most 210 seconds from successful
start to stop request; request stop immediately after the existing 180-second outer
guard returns. Allow at most 120 seconds for stop/save and 120 seconds per decoder
command. Reserve 128 MiB for ETL/merge artifacts and 1 GiB for decoded XML. These are
planned limits, **not exercised or claimed enforced here**. A permitted controller
must enforce the interval and stop/save finalization before running the fixture.
The fixed memory buffers bound in-memory recording, not the size of a merged file.
Do not discard evidence if export exceeds its budget; stop and report it.

Only the task instance `RoohanALUNormal9c4e70` may be stopped. Recheck its absence and
other sessions first. The observed unrelated MSDTC session must remain untouched.
Use try/finally around the diagnostic; stop only if this task successfully started
its own instance. An interrupted or timed-out start requires status reconciliation,
not a blanket cancel. No capture controller or fixture was launched in this task.

## Exact commands and paths

```powershell
$task = 'D:\rk-alu-261129-3b13c9\os-trace-261129-9c4e70'
$env:TEMP = "$task\tmp"
$env:TMP = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONOPTIMIZE = '0'
$wpr = 'C:\Windows\System32\wpr.exe'
$decoder = 'C:\Windows\System32\tracerpt.exe'
$python = 'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe'
# Read-only checks before a separately permitted recording:
& $wpr -status
& $wpr -status -instancename RoohanALUNormal9c4e70
& 'C:\Windows\System32\logman.exe' query -ets
& $wpr -profiles "$task\trace\ALUSuccess-installed.wprp"
& $wpr -profiledetails "$task\trace\ALUSuccess-installed.wprp!ALUSuccess.Verbose"
# In the permitted capture/control context, memory mode (no -filemode):
& $wpr -start "$task\trace\ALUSuccess-installed.wprp!ALUSuccess.Verbose" -recordtempto "$task\tmp" -instancename RoohanALUNormal9c4e70
# ONLY after capture/analysis prerequisites are established, unchanged normal context:
& $python -B "$task\records\execute.py" --label success-trace --cwd "$task\repo" --bound 180 -- $python -B scripts/qualify_process_lifecycle.py --output "$task\success-diagnostic" --select success
# Capture actual qualifier/outer exit before any later command.
# Finally, stop/save ONLY the successfully started task instance:
& $wpr -stop "$task\trace\success.etl" 'One unchanged normal ALU lifecycle fixture' -skipPdbGen -instancename RoohanALUNormal9c4e70
& $wpr -status -instancename RoohanALUNormal9c4e70
# Keep broad XML, ETL and reports LOCAL. Explicit destinations; no overwrite switch:
& $decoder "$task\trace\success.etl" -o "$task\analysis\events.xml" -of XML -summary "$task\analysis\summary.txt" -report "$task\analysis\report.xml" -export "$task\analysis\schema.man"
# Separate decode for raw trace timestamps; -rts cannot accompany summary/report:
& $decoder "$task\trace\success.etl" -o "$task\analysis\events-raw.xml" -of XML -rts
```

The independent guard is unchanged at `9b1f1967d7072e571446e8972c47272628654e0b`, SHA-256
`848858e9083a1219deee67d53b5ea9c4a1d0bcd9f7ddb0983a503042e5ee3887`. Its launcher is copied unchanged to records/execute.py.
The ordinary fixture retains hold 0.1s, exit 0, invocation 3s, cleanup 1s and existing
persistence allowance; no output suppression or durability change is authorized.

## Planned analysis and uncertainty gates

Installed WMI schemas expose Process/Thread lifetimes, CSwitch old/new TID and wait
state/reason, ReadyThread TThreadId, FileIO TTID/IrpPtr/FileObject/FileKey/IoSize,
File OpEnd IrpPtr/NtStatus and DiskIO flush IssuingThreadId/Irp/response time.
Use payload issuing TID, not blindly the event header TID. Match fresh process
creation identities and executable images to receipts; map the receipt-writer thread
through actual receipt-file I/O. Filter public extracts to verified task identities
and relevant paths. No broad trace data may be published.

Pair file write/flush requests to OpEnd by IRP, and disk flush events by IRP/issuing
thread. Correlate context switches and readiness with those operations. Retain the
ETL header clock type/frequency, raw timestamps and QPC/monotonic alignment samples
outside the fixture's deadline path; quantify alignment uncertainty. Without valid
alignment do not assert exact ordering against receipt-relative seconds.

Check actual decoded fields, trace start/end coverage, lost events/buffers, circular
overwrite and unmatched operations. A schema's presence is not proof that the fresh
trace decodes. No stacks are requested: kernel events may establish waits and I/O,
but cannot alone prove an exact Python source line, flush return, sleep call or
interpreter-shutdown phase. A passing invocation is NOT REPRODUCED, never a fix.

## Official references consulted

- [WPR command line](https://learn.microsoft.com/en-us/windows-hardware/test/wpt/wpr-command-line-options)
- [SystemCollector](https://learn.microsoft.com/en-us/windows-hardware/test/wpt/systemcollector)
- [Kernel keyword schema](https://learn.microsoft.com/en-us/windows-hardware/test/wpt/keyword--in-systemprovider-)
- [Kernel-session permissions](https://learn.microsoft.com/en-us/windows/win32/api/evntrace/nf-evntrace-starttracew)
- [System profiling privilege](https://learn.microsoft.com/en-us/windows/win32/secauthz/privilege-constants)
- [TraceRpt](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/tracerpt)
- [CSwitch](https://learn.microsoft.com/en-us/windows/win32/etw/cswitch), [ReadyThread](https://learn.microsoft.com/en-us/windows/win32/etw/readythread)
- [File I/O completion](https://learn.microsoft.com/en-us/windows/win32/etw/fileio-opend), [disk flush](https://learn.microsoft.com/en-us/windows/win32/etw/diskio-typegroup3)

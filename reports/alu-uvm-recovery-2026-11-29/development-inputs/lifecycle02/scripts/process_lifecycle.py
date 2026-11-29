"""ALU-only, bounded Windows process ownership and durable command evidence.

Each command starts suspended, joins a fresh kill-on-close Windows Job Object,
then resumes. No PID/name-based kill or stdout pipe is used. A normal root exit
is insufficient until the job has no active processes. The private cleanup
injections qualify failure reporting; they never change production defaults.

References: Microsoft Job Objects, CreateProcessW, and
UpdateProcThreadAttribute (PROC_THREAD_ATTRIBUTE_HANDLE_LIST) documentation.
"""
import ctypes
import copy
from ctypes import wintypes as wt
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import threading
import time
import uuid


def command_infrastructure_failed(record):
    """Native nonzero exits alone are not an infrastructure failure.

    Absent new keys remain compatible with the existing synthetic predicate
    fixtures. Every real command from this module always supplies those keys.
    """
    return bool(record.get('infrastructure_failure', False)
                or record.get('timed_out', False)
                or record.get('process_tree_complete', True) is not True
                or record.get('cleanup_complete', True) is not True
                or record.get('exit_code') is None)


def _utc():
    return datetime.now(timezone.utc).isoformat()


class _SI(ctypes.Structure):
    _fields_ = [('cb', wt.DWORD), ('lpReserved', wt.LPWSTR), ('lpDesktop', wt.LPWSTR),
                ('lpTitle', wt.LPWSTR), ('dwX', wt.DWORD), ('dwY', wt.DWORD),
                ('dwXSize', wt.DWORD), ('dwYSize', wt.DWORD), ('dwXCountChars', wt.DWORD),
                ('dwYCountChars', wt.DWORD), ('dwFillAttribute', wt.DWORD),
                ('dwFlags', wt.DWORD), ('wShowWindow', wt.WORD), ('cbReserved2', wt.WORD),
                ('lpReserved2', ctypes.POINTER(ctypes.c_byte)), ('hStdInput', wt.HANDLE),
                ('hStdOutput', wt.HANDLE), ('hStdError', wt.HANDLE)]


class _SIX(ctypes.Structure):
    _fields_ = [('StartupInfo', _SI), ('lpAttributeList', ctypes.c_void_p)]


class _PI(ctypes.Structure):
    _fields_ = [('hProcess', wt.HANDLE), ('hThread', wt.HANDLE),
                ('dwProcessId', wt.DWORD), ('dwThreadId', wt.DWORD)]


class _LIMIT(ctypes.Structure):
    _fields_ = [('PerProcessUserTimeLimit', ctypes.c_longlong),
                ('PerJobUserTimeLimit', ctypes.c_longlong), ('LimitFlags', wt.DWORD),
                ('MinimumWorkingSetSize', ctypes.c_size_t), ('MaximumWorkingSetSize', ctypes.c_size_t),
                ('ActiveProcessLimit', wt.DWORD), ('Affinity', ctypes.c_size_t),
                ('PriorityClass', wt.DWORD), ('SchedulingClass', wt.DWORD)]


class _IO(ctypes.Structure):
    _fields_ = [(name, ctypes.c_ulonglong) for name in
                ('ReadOperationCount', 'WriteOperationCount', 'OtherOperationCount',
                 'ReadTransferCount', 'WriteTransferCount', 'OtherTransferCount')]


class _EXTENDED_LIMIT(ctypes.Structure):
    _fields_ = [('BasicLimitInformation', _LIMIT), ('IoInfo', _IO),
                ('ProcessMemoryLimit', ctypes.c_size_t), ('JobMemoryLimit', ctypes.c_size_t),
                ('PeakProcessMemoryUsed', ctypes.c_size_t), ('PeakJobMemoryUsed', ctypes.c_size_t)]


class _ACCOUNTING(ctypes.Structure):
    _fields_ = [(name, ctypes.c_longlong) for name in
                ('TotalUserTime', 'TotalKernelTime', 'ThisPeriodTotalUserTime', 'ThisPeriodTotalKernelTime')]
    _fields_ += [(name, wt.DWORD) for name in
                 ('TotalPageFaultCount', 'TotalProcesses', 'ActiveProcesses', 'TotalTerminatedProcesses')]


class _WindowsJob:
    def __init__(self):
        self.k = ctypes.WinDLL('kernel32', use_last_error=True)
        signatures = {
            'CreateJobObjectW': ([ctypes.c_void_p, wt.LPCWSTR], wt.HANDLE),
            'SetInformationJobObject': ([wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD], wt.BOOL),
            'QueryInformationJobObject': ([wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD, ctypes.c_void_p], wt.BOOL),
            'AssignProcessToJobObject': ([wt.HANDLE, wt.HANDLE], wt.BOOL),
            'TerminateJobObject': ([wt.HANDLE, wt.UINT], wt.BOOL),
            'TerminateProcess': ([wt.HANDLE, wt.UINT], wt.BOOL),
            'CloseHandle': ([wt.HANDLE], wt.BOOL),
            'OpenProcess': ([wt.DWORD, wt.BOOL, wt.DWORD], wt.HANDLE),
            'IsProcessInJob': ([wt.HANDLE, wt.HANDLE, ctypes.POINTER(wt.BOOL)], wt.BOOL),
            'GetProcessTimes': ([wt.HANDLE] + [ctypes.POINTER(wt.FILETIME)] * 4, wt.BOOL),
            'GetExitCodeProcess': ([wt.HANDLE, ctypes.POINTER(wt.DWORD)], wt.BOOL),
            'WaitForSingleObject': ([wt.HANDLE, wt.DWORD], wt.DWORD),
            'ResumeThread': ([wt.HANDLE], wt.DWORD),
            'SetHandleInformation': ([wt.HANDLE, wt.DWORD, wt.DWORD], wt.BOOL),
            'InitializeProcThreadAttributeList': ([ctypes.c_void_p, wt.DWORD, wt.DWORD, ctypes.POINTER(ctypes.c_size_t)], wt.BOOL),
            'UpdateProcThreadAttribute': ([ctypes.c_void_p, wt.DWORD, ctypes.c_size_t, ctypes.c_void_p,
                                           ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p], wt.BOOL),
            'DeleteProcThreadAttributeList': ([ctypes.c_void_p], None),
            'CreateProcessW': ([wt.LPCWSTR, wt.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, wt.BOOL,
                                wt.DWORD, ctypes.c_void_p, wt.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(_PI)], wt.BOOL),
        }
        for name, (args, result) in signatures.items():
            fn = getattr(self.k, name)
            fn.argtypes, fn.restype = args, result
        self.job = self.k.CreateJobObjectW(None, None)
        self.process = self.thread = None
        self.identity = None
        self.assigned = False
        self.closed = False
        self.check(self.job, 'CreateJobObjectW')
        limits = _EXTENDED_LIMIT()
        limits.BasicLimitInformation.LimitFlags = 0x2000  # KILL_ON_JOB_CLOSE, no breakaway.
        try:
            self.check(self.k.SetInformationJobObject(self.job, 9, ctypes.byref(limits),
                                                     ctypes.sizeof(limits)), 'SetInformationJobObject')
        except BaseException:
            self.k.CloseHandle(self.job)
            self.job = None
            raise

    @staticmethod
    def check(value, api):
        if not value:
            raise ctypes.WinError(ctypes.get_last_error(), api)
        return value

    def launch(self, command, cwd, output, stdin):
        import msvcrt
        executable = shutil.which(command[0])
        if executable is None:
            raise FileNotFoundError('Executable not found: ' + command[0])
        handles = (wt.HANDLE * 2)(msvcrt.get_osfhandle(stdin.fileno()), msvcrt.get_osfhandle(output.fileno()))
        size = ctypes.c_size_t()
        self.k.InitializeProcThreadAttributeList(None, 1, 0, ctypes.byref(size))
        if not size.value:
            raise ctypes.WinError(ctypes.get_last_error(), 'InitializeProcThreadAttributeList(size)')
        attributes = ctypes.create_string_buffer(size.value)
        self.check(self.k.InitializeProcThreadAttributeList(attributes, 1, 0, ctypes.byref(size)),
                   'InitializeProcThreadAttributeList')
        inherited = []
        try:
            for handle in handles:
                self.check(self.k.SetHandleInformation(handle, 1, 1), 'SetHandleInformation(inherit)')
                inherited.append(handle)
            self.check(self.k.UpdateProcThreadAttribute(attributes, 0, 0x00020002, handles,
                         ctypes.sizeof(handles), None, None), 'UpdateProcThreadAttribute(HANDLE_LIST)')
            startup = _SIX()
            startup.StartupInfo.cb = ctypes.sizeof(startup)
            startup.StartupInfo.dwFlags = 0x00000100  # STARTF_USESTDHANDLES
            startup.StartupInfo.hStdInput = handles[0]
            startup.StartupInfo.hStdOutput = startup.StartupInfo.hStdError = handles[1]
            startup.lpAttributeList = ctypes.cast(attributes, ctypes.c_void_p)
            pi = _PI()
            command_line = ctypes.create_unicode_buffer(subprocess.list2cmdline(command))
            flags = 0x00000004 | 0x00080000 | 0x08000000  # suspended, extended startup, no window
            self.check(self.k.CreateProcessW(str(Path(executable).resolve()), command_line, None, None, True,
                       flags, None, str(cwd), ctypes.byref(startup), ctypes.byref(pi)), 'CreateProcessW')
            self.process, self.thread = pi.hProcess, pi.hThread
            self.identity = {'pid': pi.dwProcessId, 'tid': pi.dwThreadId,
                             'creation_time_100ns': None,
                             'executable': str(Path(executable).resolve())}
            creation, finish, kernel, user = [wt.FILETIME() for _ in range(4)]
            self.check(self.k.GetProcessTimes(self.process, ctypes.byref(creation), ctypes.byref(finish),
                                             ctypes.byref(kernel), ctypes.byref(user)), 'GetProcessTimes')
            self.identity['creation_time_100ns'] = (creation.dwHighDateTime << 32) | creation.dwLowDateTime
            self.check(self.k.AssignProcessToJobObject(self.job, self.process), 'AssignProcessToJobObject')
            self.assigned = True
            return self.identity
        finally:
            self.k.DeleteProcThreadAttributeList(attributes)
            for handle in inherited:
                self.k.SetHandleInformation(handle, 1, 0)

    def resume(self):
        if self.k.ResumeThread(self.thread) == 0xffffffff:
            raise ctypes.WinError(ctypes.get_last_error(), 'ResumeThread')
        self.k.CloseHandle(self.thread)
        self.thread = None

    def accounting(self):
        counters = _ACCOUNTING()
        self.check(self.k.QueryInformationJobObject(self.job, 1, ctypes.byref(counters),
                   ctypes.sizeof(counters), None), 'QueryInformationJobObject')
        return {'active_processes': counters.ActiveProcesses, 'total_processes': counters.TotalProcesses,
                'terminated_processes': counters.TotalTerminatedProcesses}

    def exit_code(self):
        if not self.process:
            return None
        state = self.k.WaitForSingleObject(self.process, 0)
        if state == 258:  # WAIT_TIMEOUT: actual exit is not yet observable.
            return None
        if state != 0:
            raise ctypes.WinError(ctypes.get_last_error(), 'WaitForSingleObject')
        code = wt.DWORD()
        self.check(self.k.GetExitCodeProcess(self.process, ctypes.byref(code)), 'GetExitCodeProcess')
        return code.value

    def members(self):
        """Read-only identity snapshot; termination authority remains the job.

        Exit races can remove a PID between enumeration and opening its handle.
        A reused PID is accepted only if its opened handle belongs to this job.
        """
        capacity = 32
        while capacity <= 4096:
            buffer = ctypes.create_string_buffer(8 + capacity * ctypes.sizeof(ctypes.c_size_t))
            if self.k.QueryInformationJobObject(self.job, 3, buffer, len(buffer), None):
                count = wt.DWORD.from_buffer(buffer, 4).value
                break
            if ctypes.get_last_error() != 234:  # ERROR_MORE_DATA: bounded resize.
                raise ctypes.WinError(ctypes.get_last_error(), 'QueryInformationJobObject(PIDs)')
            capacity *= 2
        else:
            raise OSError('Job member snapshot exceeds bounded 4096-process capacity')
        rows = []
        for index in range(count):
            pid = ctypes.c_size_t.from_buffer(buffer, 8+index*ctypes.sizeof(ctypes.c_size_t)).value
            handle = self.k.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION only
            if not handle:
                continue  # A member may have exited after the job snapshot.
            try:
                member = wt.BOOL()
                if not self.k.IsProcessInJob(handle, self.job, ctypes.byref(member)) or not member.value:
                    continue
                times = [wt.FILETIME() for _ in range(4)]
                if self.k.GetProcessTimes(handle, *[ctypes.byref(value) for value in times]):
                    rows.append({'pid': pid, 'creation_time_100ns':
                                 (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime,
                                 'verified_in_owned_job': True})
            finally:
                self.k.CloseHandle(handle)
        return rows

    def terminate(self):
        if self.assigned:
            self.check(self.k.TerminateJobObject(self.job, 1), 'TerminateJobObject')
            return 'TerminateJobObject'
        if self.process:
            # Assignment failed before ResumeThread: only our suspended process exists.
            self.check(self.k.TerminateProcess(self.process, 1), 'TerminateProcess(suspended-owned-root)')
            return 'TerminateProcess(suspended-owned-root)'
        return 'no-process-created'

    def close_job(self):
        if self.job:
            self.check(self.k.CloseHandle(self.job), 'CloseHandle(job:KILL_ON_JOB_CLOSE)')
            self.job = None

    def close_process_handles(self):
        for attr in ('thread', 'process'):
            handle = getattr(self, attr)
            if handle:
                self.k.CloseHandle(handle)
                setattr(self, attr, None)


class _DeadlineMonitor:
    """No filesystem work: monitor and terminate only the supplied owned job.

    This separates deadline enforcement from potentially slow receipt/log
    persistence. It is not a hard real-time guarantee about Windows scheduling
    or native API latency. The actual observed timestamps remain authoritative.
    """
    def __init__(self, owned, started, timeout, drain_timeout, cleanup_timeout,
                 poll_interval, injection):
        self.owned, self.started = owned, started
        self.timeout, self.drain_timeout = timeout, drain_timeout
        self.cleanup_timeout, self.poll_interval = cleanup_timeout, poll_interval
        self.injection = injection
        self.stop = threading.Event()
        self.done = threading.Event()
        self.lock = threading.Lock()
        self.state = {'thread_complete': False, 'timed_out': False,
                      'infrastructure_failure': False, 'reason': None,
                      'native_exit_code': None, 'process_tree_complete': False,
                      'cleanup_complete': False, 'cleanup_attempts': []}
        self.thread = threading.Thread(target=self._run, name='owned-job-deadline', daemon=True)

    def publish(self, **values):
        with self.lock:
            self.state.update(copy.deepcopy(values))

    def snapshot(self):
        with self.lock:
            return copy.deepcopy(self.state)

    def seconds(self):
        return time.monotonic()-self.started

    def observe(self):
        code = self.owned.exit_code()
        accounting = self.owned.accounting()
        values = {'job_accounting': accounting}
        if code is not None:
            values['native_exit_code'] = code
            if self.snapshot()['native_exit_code'] is None:
                values['native_exit_observed_seconds'] = self.seconds()
        self.publish(**values)
        return code, accounting

    def cleanup(self):
        begun = time.monotonic()
        attempt = {'started_utc': _utc(), 'started_seconds': self.seconds(),
                   'deadline_seconds': self.cleanup_timeout, 'strategy': 'TerminateJobObject',
                   'success': False, 'status': 'RUNNING',
                   'timing_scope': 'entire watchdog cleanup; no filesystem persistence'}
        self.publish(cleanup_started_seconds=attempt['started_seconds'], cleanup_attempts=[attempt])
        try:
            if self.injection == 'terminate_error':
                raise OSError('injected terminate_error; native terminate API withheld for this qualification')
            if self.injection == 'cleanup_timeout':
                time.sleep(self.cleanup_timeout)
                raise TimeoutError('injected cleanup_timeout; owned-job close fallback follows')
            api_started = self.seconds()
            self.publish(terminate_api_started_seconds=api_started, terminate_api_started_utc=_utc())
            try:
                attempt['strategy'] = self.owned.terminate()
            finally:
                self.publish(terminate_api_returned_seconds=self.seconds(), terminate_api_returned_utc=_utc())
            attempt['api_success'] = True
            while True:
                code, accounting = self.observe()
                if code is not None and accounting['active_processes'] == 0:
                    attempt['success'] = True
                    self.publish(cleanup_complete=True, process_tree_complete=True,
                                 process_tree_complete_seconds=self.seconds())
                    break
                if time.monotonic()-begun >= self.cleanup_timeout:
                    raise TimeoutError('Owned tree did not complete within cleanup deadline')
                time.sleep(self.poll_interval)
        except Exception as exc:
            attempt['error'] = type(exc).__name__+': '+str(exc)
            self.publish(infrastructure_failure=True, cleanup_complete=False, process_tree_complete=False)
            # Fallback also runs here, independently of the main receipt writer.
            fallback = {'strategy': 'CloseHandle(job:KILL_ON_JOB_CLOSE)', 'started_utc': _utc(),
                        'started_seconds': self.seconds(), 'success': False, 'completion_confirmed': False,
                        'scope': 'only this call-owned job'}
            try:
                self.owned.close_job()
                fallback['success'] = True
                code = self.owned.exit_code()
                if code is not None:
                    self.publish(native_exit_code=code, native_exit_observed_seconds=self.seconds())
            except Exception as close_error:
                fallback['error'] = type(close_error).__name__+': '+str(close_error)
            fallback.update(finished_utc=_utc(), finished_seconds=self.seconds())
            attempt['fallback'] = fallback
        finally:
            attempt.update(finished_utc=_utc(), finished_seconds=self.seconds(),
                           seconds=time.monotonic()-begun,
                           status='COMPLETE' if attempt['success'] else 'FAILED')
            self.publish(cleanup_attempts=[attempt], cleanup_finished_seconds=self.seconds())

    def _run(self):
        self.publish(started_utc=_utc(), started_seconds=self.seconds())
        root_finished = None
        try:
            while True:
                code, accounting = self.observe()
                now = time.monotonic()
                if code is not None and accounting['active_processes'] == 0:
                    self.publish(process_tree_complete=True, cleanup_complete=True,
                                 process_tree_complete_seconds=self.seconds())
                    break
                if code is not None and root_finished is None:
                    root_finished = now
                    self.publish(root_exit_descendants_pending_seconds=self.seconds())
                reason = ('COMMAND_TIMEOUT' if now-self.started >= self.timeout else
                          'DESCENDANT_DRAIN_TIMEOUT' if root_finished is not None and
                           now-root_finished >= self.drain_timeout else
                          'MAIN_REQUESTED_STOP' if self.stop.is_set() else None)
                if reason:
                    timeout = reason != 'MAIN_REQUESTED_STOP'
                    self.publish(reason=reason, timed_out=timeout, infrastructure_failure=True,
                                 timeout_observed_seconds=self.seconds() if timeout else None)
                    self.cleanup()
                    break
                self.stop.wait(self.poll_interval)
        except BaseException as exc:
            self.publish(infrastructure_failure=True, reason='WATCHDOG_OBSERVATION_FAILED',
                         exception=type(exc).__name__+': '+str(exc))
            self.cleanup()
        finally:
            self.publish(thread_complete=True, finished_utc=_utc(), finished_seconds=self.seconds())
            self.done.set()


def run(command, cwd, timeout, log, *, cleanup_timeout=5.0, drain_timeout=2.0,
        poll_interval=0.05, _test_cleanup=None, _test_receipt_delay=None):
    """Execute one Windows command, returning durable receipt and log snapshot.

    A dedicated thread monitors the configured process-tree and descendant
    drain deadlines without doing filesystem I/O. Windows scheduling/native API
    latency is not a hard real-time bound; observed timings are retained. The
    main thread may finish persisting receipts later than process termination.
    Unknown exits remain None, never a fabricated status.
    """
    command = [str(x) for x in command]
    cwd, log = Path(cwd).resolve(), Path(log).resolve()
    started = time.monotonic()
    run_id = uuid.uuid4().hex
    receipt = log.with_name(log.name + '.receipt.json')
    if receipt.exists():
        receipt = log.with_name(log.name + '.' + run_id + '.receipt.json')
    record = dict(schema=1, run_id=run_id, command=command, cwd=str(cwd),
                  exit_code=None, native_exit_observed=False, timed_out=False,
                  log=log.name, receipt=receipt.name, started_utc=_utc(), finished_utc=None,
                  seconds=0.0, timeout_seconds=timeout, drain_timeout_seconds=drain_timeout,
                  cleanup_timeout_seconds=cleanup_timeout, process=None,
                  job_identity=run_id, ownership='new suspended process assigned to fresh Windows Job Object before resume',
                  cleanup_attempts=[], cleanup_complete=False, process_tree_complete=False,
                  infrastructure_failure=False, status='PREPARING', reason=None,
                  events=[], receipt_errors=[], observed_job_members=[], sha256=None, log_complete=False)
    if _test_cleanup is not None:
        record['test_cleanup_injection'] = _test_cleanup
    if _test_receipt_delay is not None:
        record['test_receipt_delay'] = _test_receipt_delay
    monitor = None
    joined = True

    def sync_monitor():
        if monitor is None:
            return
        snapshot = monitor.snapshot()
        record['watchdog'] = snapshot
        for key in ('timed_out', 'process_tree_complete', 'cleanup_complete'):
            record[key] = snapshot[key]
        record['infrastructure_failure'] |= snapshot['infrastructure_failure']
        if snapshot['reason'] is not None:
            record['reason'] = snapshot['reason']
        if snapshot['native_exit_code'] is not None:
            record['exit_code'], record['native_exit_observed'] = snapshot['native_exit_code'], True
        if 'job_accounting' in snapshot:
            record['job_accounting'] = snapshot['job_accounting']
        record['cleanup_attempts'] = copy.deepcopy(snapshot['cleanup_attempts'])
        if record.get('watchdog_join', {}).get('completed') is False:
            record.update(infrastructure_failure=True, process_tree_complete=False,
                          cleanup_complete=False, reason='WATCHDOG_JOIN_INCOMPLETE')
    # Exclusive initial receipt reservation: existing evidence is never replaced.
    with receipt.open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())

    def save(event=None):
        if event:
            record['events'].append({'event': event, 'utc': _utc(), 'seconds': time.monotonic()-started})
        if event == 'resumed' and _test_receipt_delay is not None:
            record['test_receipt_delay_started_seconds'] = time.monotonic()-started
            time.sleep(_test_receipt_delay)
            record['test_receipt_delay_finished_seconds'] = time.monotonic()-started
        sync_monitor()
        record['seconds'] = time.monotonic()-started
        pending = receipt.with_name(receipt.name + '.pending-' + run_id)
        try:
            with pending.open('w', encoding='utf-8') as stream:
                json.dump(record, stream, indent=2)
                stream.write('\n')
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(pending, receipt)
            return True
        except Exception as exc:
            # Evidence storage trouble must never skip owned-process cleanup.
            record['receipt_errors'].append({'utc': _utc(), 'event': event,
                                             'error': type(exc).__name__ + ': ' + str(exc)})
            record['infrastructure_failure'] = True
            return False

    owned = None
    output = stdin = None
    output_created = False

    def observe_exit():
        code = owned.exit_code()
        if code is not None:
            record['exit_code'], record['native_exit_observed'] = code, True
        return code

    def observe_members():
        known = {(x['pid'], x['creation_time_100ns']) for x in record['observed_job_members']}
        for identity in owned.members():
            if (identity['pid'], identity['creation_time_100ns']) not in known:
                identity['observed_utc'] = _utc()
                record['observed_job_members'].append(identity)

    def cleanup_unmonitored():
        """Setup failed before the watchdog started; any root is still suspended."""
        begun = time.monotonic()
        record['status'] = 'CLEANING_UP'
        attempt = {'started_utc': _utc(), 'deadline_seconds': cleanup_timeout,
                   'strategy': 'TerminateJobObject' if owned.assigned else 'TerminateProcess(suspended-owned-root)',
                   'success': False, 'timing_scope': 'entire setup-failure cleanup before persistence'}
        record['cleanup_attempts'].append(attempt)
        try:
            attempt['strategy'] = owned.terminate()
            attempt['api_success'] = True
            while True:
                code = observe_exit()
                accounting = owned.accounting()
                record['job_accounting'] = accounting
                if code is not None and accounting['active_processes'] == 0:
                    record['cleanup_complete'] = record['process_tree_complete'] = True
                    attempt['success'] = True
                    break
                if time.monotonic()-begun >= cleanup_timeout:
                    raise TimeoutError('Owned process tree did not complete within cleanup deadline')
                time.sleep(poll_interval)
        except Exception as exc:
            attempt['error'] = type(exc).__name__ + ': ' + str(exc)
            record['infrastructure_failure'] = True
            record['cleanup_complete'] = record['process_tree_complete'] = False
        finally:
            attempt['finished_utc'] = _utc()
            attempt['seconds'] = time.monotonic()-begun
            save('cleanup-finished')

    try:
        for value in (timeout, cleanup_timeout, drain_timeout, poll_interval):
            if not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError('All timeout and polling values must be finite positive numbers')
        if _test_cleanup not in (None, 'terminate_error', 'cleanup_timeout'):
            raise ValueError('Unknown explicit cleanup test injection')
        if _test_receipt_delay is not None and (not isinstance(_test_receipt_delay, (int, float))
                or not math.isfinite(_test_receipt_delay) or not 0 < _test_receipt_delay <= 10):
            raise ValueError('Private receipt delay must be finite, positive and <=10 seconds')
        if not command:
            raise ValueError('Empty command')
        output = log.open('xb', buffering=0)
        output_created = True
        if os.name != 'nt':
            raise OSError('This qualified process lifecycle helper supports Windows only')
        stdin = open(os.devnull, 'rb', buffering=0)
        owned = _WindowsJob()
        record['process'] = owned.launch(command, cwd, output, stdin)
        record['status'] = 'SUSPENDED_AND_OWNED'
        observe_members()
        candidate_monitor = _DeadlineMonitor(owned, started, timeout, drain_timeout, cleanup_timeout,
                                            poll_interval, _test_cleanup)
        candidate_monitor.thread.start()
        monitor = candidate_monitor
        joined = False
        if not save('created-suspended-and-assigned'):
            raise OSError('Could not preserve suspended process receipt; command was not resumed')
        if monitor.done.is_set():
            raise RuntimeError('Process deadline completed while suspended receipt was being persisted')
        owned.resume()
        record['status'] = 'RUNNING'
        save('resumed')
        last_saved = time.monotonic()
        while not monitor.done.wait(poll_interval):
            if record['receipt_errors']:
                raise OSError('Durable receipt update failed; stopping owned command')
            now = time.monotonic()
            if now-last_saved >= 1.0:
                output.flush()
                os.fsync(output.fileno())
                save('running')
                last_saved = now
        sync_monitor()
        record['status'] = 'COMPLETED' if not record['infrastructure_failure'] else 'INFRASTRUCTURE_FAILURE'
        save('watchdog-completed')
    except Exception as exc:
        if owned and owned.identity:
            record['process'] = owned.identity
        record.update(infrastructure_failure=True, status='INFRASTRUCTURE_FAILURE',
                      reason=record['reason'] or 'COMMAND_SETUP_OR_OBSERVATION_FAILED',
                      exception=type(exc).__name__ + ': ' + str(exc))
        if monitor is not None:
            monitor.stop.set()
        elif owned and owned.process and not record['process_tree_complete']:
            cleanup_unmonitored()
        elif not owned or not owned.process:
            # No native child exists; exit remains explicitly unknown/unobserved.
            record['process_tree_complete'] = record['cleanup_complete'] = True
        save('exception')
    finally:
        if monitor is not None:
            monitor.stop.set()
            join_started = time.monotonic()
            monitor.thread.join(timeout=cleanup_timeout+poll_interval+1.0)
            joined = not monitor.thread.is_alive()
            sync_monitor()
            record['watchdog_join'] = {'completed': joined, 'seconds': time.monotonic()-join_started,
                                      'configured_bound': cleanup_timeout+poll_interval+1.0}
            if not joined:
                # Do not close handles while a native watchdog call may still use
                # them. Unknown state blocks all later launches; process teardown
                # still owns the job's kill-on-close containment.
                record.update(infrastructure_failure=True, process_tree_complete=False,
                              cleanup_complete=False, reason='WATCHDOG_JOIN_INCOMPLETE',
                              handles_retained_for_unjoined_watchdog=True)
        if owned and joined:
            if owned.job:
                fallback = None
                if owned.process and not record['process_tree_complete']:
                    fallback = {'strategy': 'CloseHandle(job:KILL_ON_JOB_CLOSE)', 'started_utc': _utc(),
                                'success': False, 'completion_confirmed': False,
                                'scope': 'only processes associated with this call-owned job'}
                    record['cleanup_attempts'].append(fallback)
                    save('job-close-fallback-started')
                try:
                    owned.close_job()
                    if fallback:
                        fallback['success'] = True
                except Exception as exc:
                    record['infrastructure_failure'] = True
                    if fallback:
                        fallback['error'] = type(exc).__name__ + ': ' + str(exc)
                if fallback:
                    fallback['finished_utc'] = _utc()
                    # Requesting job-close termination is not proof of completion.
                    record['cleanup_complete'] = record['process_tree_complete'] = False
                    record['infrastructure_failure'] = True
            try:
                observe_exit()
            except Exception as exc:
                record['exit_observation_error'] = type(exc).__name__ + ': ' + str(exc)
                record['infrastructure_failure'] = True
            owned.close_process_handles()
        if stdin:
            stdin.close()
        data = b''
        try:
            if output:
                try:
                    output.flush()
                    os.fsync(output.fileno())
                finally:
                    output.close()
            data = log.read_bytes() if output_created else b''
            record['sha256'] = hashlib.sha256(data).hexdigest()
        except Exception as exc:
            record['infrastructure_failure'] = True
            record['log_io_error'] = type(exc).__name__ + ': ' + str(exc)
        record['log_bytes'] = len(data)
        record['log_complete'] = record['process_tree_complete'] and 'log_io_error' not in record
        if not output_created:
            record['log_not_created'] = True
        if command_infrastructure_failed(record):
            record['infrastructure_failure'] = True
            record['status'] = 'INFRASTRUCTURE_FAILURE'
        record['finished_utc'] = _utc()
        save('final')
    return record, data.decode('utf-8', errors='replace')

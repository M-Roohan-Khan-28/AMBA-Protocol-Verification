"""ALU-only, bounded Windows process ownership and durable command evidence.

Each command starts suspended, joins a fresh kill-on-close Windows Job Object,
then resumes. No PID/name-based kill or stdout pipe is used. A normal root exit
is insufficient until the job has no active processes. The private cleanup
injections qualify failure reporting; they never change production defaults.

References: Microsoft Job Objects, CreateProcessW, and
UpdateProcThreadAttribute (PROC_THREAD_ATTRIBUTE_HANDLE_LIST) documentation.
"""
import ctypes
from ctypes import wintypes as wt
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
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


def run(command, cwd, timeout, log, *, cleanup_timeout=5.0, drain_timeout=2.0,
        poll_interval=0.05, _test_cleanup=None):
    """Execute one Windows command, returning durable receipt and log snapshot.

    `timeout` bounds the complete process tree. Once the root exits, descendants
    also have a separate finite `drain_timeout`. Cleanup uses only this call's
    job/process handles. Unknown exits remain None, never a fabricated status.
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
    # Exclusive initial receipt reservation: existing evidence is never replaced.
    with receipt.open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())

    def save(event=None):
        if event:
            record['events'].append({'event': event, 'utc': _utc(), 'seconds': time.monotonic()-started})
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

    def cleanup():
        record['status'] = 'CLEANING_UP'
        attempt = {'started_utc': _utc(), 'deadline_seconds': cleanup_timeout,
                   'strategy': 'TerminateJobObject' if owned.assigned else 'TerminateProcess(suspended-owned-root)',
                   'success': False}
        record['cleanup_attempts'].append(attempt)
        save('cleanup-started')
        begun = time.monotonic()
        try:
            if _test_cleanup == 'terminate_error':
                raise OSError('injected terminate_error; no native terminate API called in this attempt')
            if _test_cleanup == 'cleanup_timeout':
                # Deliberately withhold termination until the owned-job close fallback.
                time.sleep(cleanup_timeout)
                raise TimeoutError('injected cleanup_timeout; owned-job close fallback follows')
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
        if not save('created-suspended-and-assigned'):
            raise OSError('Could not preserve suspended process receipt; command was not resumed')
        owned.resume()
        record['status'] = 'RUNNING'
        save('resumed')
        root_finished = None
        last_saved = time.monotonic()
        while True:
            if record['receipt_errors']:
                raise OSError('Durable receipt update failed; stopping owned command')
            code = observe_exit()
            accounting = owned.accounting()
            record['job_accounting'] = accounting
            if code is not None and accounting['active_processes'] == 0:
                record['process_tree_complete'] = record['cleanup_complete'] = True
                record['status'] = 'COMPLETED'
                save('process-tree-complete')
                break
            now = time.monotonic()
            if code is not None and root_finished is None:
                root_finished = now
                save('root-exited-descendants-pending')
            reason = ('COMMAND_TIMEOUT' if now-started >= timeout else
                      'DESCENDANT_DRAIN_TIMEOUT' if root_finished is not None and now-root_finished >= drain_timeout else None)
            if reason:
                record.update(timed_out=True, infrastructure_failure=True, reason=reason)
                observe_members()
                save('original-timeout')
                cleanup()
                break
            if now-last_saved >= 1.0:
                observe_members()
                output.flush()
                os.fsync(output.fileno())
                save('running')
                last_saved = now
            time.sleep(poll_interval)
    except Exception as exc:
        if owned and owned.identity:
            record['process'] = owned.identity
        record.update(infrastructure_failure=True, status='INFRASTRUCTURE_FAILURE',
                      reason=record['reason'] or 'COMMAND_SETUP_OR_OBSERVATION_FAILED',
                      exception=type(exc).__name__ + ': ' + str(exc))
        save('exception')
        if owned and owned.process and not record['process_tree_complete']:
            cleanup()
        elif not owned or not owned.process:
            # No native child exists; exit remains explicitly unknown/unobserved.
            record['process_tree_complete'] = record['cleanup_complete'] = True
    finally:
        if owned:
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

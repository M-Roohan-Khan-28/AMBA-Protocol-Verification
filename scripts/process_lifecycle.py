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
import sys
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
                or record.get('persistence_complete', True) is not True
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
    def __init__(self,started=None):
        self.observation_started=time.monotonic() if started is None else started
        self.observation_lock=threading.Lock()
        self.observation=dict(event_limit=96,first_event_limit=16,events=[],dropped_events=0,
                              transition_limit=32,transitions=[],dropped_transitions=0,
                              identity_probe_handle_limit=16,identity_stage_limit=4,identity_stages={})
        self.last_observed_values={}
        self.last_root_wait=None;self.last_accounting=None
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
            'GetProcessId': ([wt.HANDLE], wt.DWORD),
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
        self.retained_members = []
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

    def trace(self,event,*,transition_key=None,transition_value=None,**fields):
        """Bounded memory-only observations; never hold this lock during an API."""
        row=dict(event=event,seconds=time.monotonic()-self.observation_started,
                 thread_ident=threading.get_ident(),**fields)
        with self.observation_lock:
            events=self.observation['events'];events.append(row)
            if len(events)>self.observation['event_limit']:
                events.pop(self.observation['first_event_limit'])
                self.observation['dropped_events']+=1
            if transition_key is not None:
                previous=self.last_observed_values.get(transition_key)
                if transition_key not in self.last_observed_values or previous!=transition_value:
                    self.last_observed_values[transition_key]=copy.deepcopy(transition_value)
                    transitions=self.observation['transitions']
                    transitions.append(dict(row,transition_key=transition_key,
                                            previous=previous,current=copy.deepcopy(transition_value)))
                    if len(transitions)>self.observation['transition_limit']:
                        transitions.pop(1);self.observation['dropped_transitions']+=1
        return row

    def native_observations(self):
        with self.observation_lock:result=copy.deepcopy(self.observation)
        result['captured_seconds']=time.monotonic()-self.observation_started
        return result

    def probe_handles(self,stage):
        """Diagnostic calls only: none of these values authorize completion.

        Reuse already-owned handles, rather than opening or acting on a PID.
        Capture errors immediately, before any other native API is called.
        """
        handles=[]
        if self.process:handles.append(('root',self.process,self.identity))
        handles.extend(('retained-member',row['handle'],row) for row in self.retained_members[:15])
        stage_result=dict(started_seconds=time.monotonic()-self.observation_started,
                          omitted_handles=max(0,len(self.retained_members)-15),probes=[])
        self.trace('identity-probes-begin',stage=stage,handle_count=len(handles),
                   omitted_handles=max(0,len(self.retained_members)-15))
        for role,handle,expected in handles:
            begun=time.monotonic()-self.observation_started
            pid=self.k.GetProcessId(handle);pid_error=ctypes.get_last_error() if not pid else None
            times=[wt.FILETIME() for _ in range(4)]
            times_ok=bool(self.k.GetProcessTimes(handle,*[ctypes.byref(value) for value in times]))
            times_error=ctypes.get_last_error() if not times_ok else None
            code=wt.DWORD()
            code_ok=bool(self.k.GetExitCodeProcess(handle,ctypes.byref(code)))
            code_error=ctypes.get_last_error() if not code_ok else None
            wait=self.k.WaitForSingleObject(handle,0)
            wait_error=ctypes.get_last_error() if wait==0xffffffff else None
            membership=None;membership_ok=None;membership_error=None
            if self.job:
                member=wt.BOOL()
                membership_ok=bool(self.k.IsProcessInJob(handle,self.job,ctypes.byref(member)))
                membership_error=ctypes.get_last_error() if not membership_ok else None
                membership=bool(member.value) if membership_ok else None
            probe=dict(stage=stage,role=role,handle_token=int(handle),
                       started_seconds=begun,finished_seconds=time.monotonic()-self.observation_started,
                       expected_pid=(expected or {}).get('pid'),
                       expected_creation_time_100ns=(expected or {}).get('creation_time_100ns'),
                       observed_pid=pid if pid else None,get_process_id_error=pid_error,
                       get_process_times_success=times_ok,get_process_times_error=times_error,
                       observed_creation_time_100ns=((times[0].dwHighDateTime<<32)|times[0].dwLowDateTime) if times_ok else None,
                       observed_exit_time_100ns=((times[1].dwHighDateTime<<32)|times[1].dwLowDateTime) if times_ok else None,
                       get_exit_code_success=code_ok,get_exit_code_error=code_error,
                       raw_exit_code=code.value if code_ok else None,raw_wait_result=wait,wait_error=wait_error,
                       membership_success=membership_ok,in_owned_job=membership,membership_error=membership_error)
            stage_result['probes'].append(probe)
        stage_result['finished_seconds']=time.monotonic()-self.observation_started
        with self.observation_lock:
            stages=self.observation['identity_stages']
            if stage in stages or len(stages)<self.observation['identity_stage_limit']:
                stages[stage]=stage_result
        self.trace('identity-probes-finished',stage=stage)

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
        self.close_observed(self.thread,'primary-thread-after-resume')
        self.thread = None

    def accounting(self):
        counters = _ACCOUNTING()
        begun=time.monotonic()-self.observation_started
        success=self.k.QueryInformationJobObject(self.job, 1, ctypes.byref(counters),ctypes.sizeof(counters), None)
        error=ctypes.get_last_error() if not success else None
        result={'active_processes': counters.ActiveProcesses, 'total_processes': counters.TotalProcesses,
                'terminated_processes': counters.TotalTerminatedProcesses} if success else None
        self.last_accounting=self.trace('job-accounting',transition_key='job-accounting',transition_value=result,
            started_seconds=begun,finished_seconds=time.monotonic()-self.observation_started,
            job_handle_token=int(self.job) if self.job else None,success=bool(success),error=error,accounting=result)
        if not success:raise ctypes.WinError(error,'QueryInformationJobObject')
        return result

    def exit_code(self):
        if not self.process:
            return None
        begun=time.monotonic()-self.observation_started
        state = self.k.WaitForSingleObject(self.process, 0)
        error=ctypes.get_last_error() if state not in (0,258) else None
        self.last_root_wait=self.trace('root-wait',transition_key='root-wait',transition_value=state,
            started_seconds=begun,finished_seconds=time.monotonic()-self.observation_started,
            handle_token=int(self.process),raw_wait_result=state,error=error)
        if state == 258:  # WAIT_TIMEOUT: actual exit is not yet observable.
            return None
        if state != 0:
            raise ctypes.WinError(error, 'WaitForSingleObject')
        code = wt.DWORD()
        begun=time.monotonic()-self.observation_started
        success=self.k.GetExitCodeProcess(self.process, ctypes.byref(code))
        error=ctypes.get_last_error() if not success else None
        self.trace('root-exit-code',started_seconds=begun,finished_seconds=time.monotonic()-self.observation_started,
                   handle_token=int(self.process),success=bool(success),raw_exit_code=code.value if success else None,error=error)
        if not success:raise ctypes.WinError(error,'GetExitCodeProcess')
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
            begun=time.monotonic()-self.observation_started
            self.trace('termination-begin',api='TerminateJobObject',handle_token=int(self.job))
            success=self.k.TerminateJobObject(self.job,1);error=ctypes.get_last_error() if not success else None
            self.trace('termination-return',api='TerminateJobObject',started_seconds=begun,
                       finished_seconds=time.monotonic()-self.observation_started,success=bool(success),error=error)
            if not success:raise ctypes.WinError(error,'TerminateJobObject')
            return 'TerminateJobObject'
        if self.process:
            # Assignment failed before ResumeThread: only our suspended process exists.
            begun=time.monotonic()-self.observation_started
            self.trace('termination-begin',api='TerminateProcess(suspended-owned-root)',handle_token=int(self.process))
            success=self.k.TerminateProcess(self.process,1);error=ctypes.get_last_error() if not success else None
            self.trace('termination-return',api='TerminateProcess(suspended-owned-root)',started_seconds=begun,
                       finished_seconds=time.monotonic()-self.observation_started,success=bool(success),error=error)
            if not success:raise ctypes.WinError(error,'TerminateProcess(suspended-owned-root)')
            return 'TerminateProcess(suspended-owned-root)'
        return 'no-process-created'

    def close_observed(self,handle,role):
        begun=time.monotonic()-self.observation_started
        self.trace('handle-close-begin',role=role,handle_token=int(handle))
        success=self.k.CloseHandle(handle);error=ctypes.get_last_error() if not success else None
        self.trace('handle-close-return',role=role,handle_token=int(handle),started_seconds=begun,
                   finished_seconds=time.monotonic()-self.observation_started,success=bool(success),error=error)
        return success,error

    def close_job(self):
        if self.job:
            success,error=self.close_observed(self.job,'job:KILL_ON_JOB_CLOSE')
            if not success:raise ctypes.WinError(error,'CloseHandle(job:KILL_ON_JOB_CLOSE)')
            self.job = None

    def close_process_handles(self):
        for row in self.retained_members:
            self.close_observed(row['handle'],'retained-member')
        self.retained_members.clear()
        for attr in ('thread', 'process'):
            handle = getattr(self, attr)
            if handle:
                self.close_observed(handle,attr)
                setattr(self, attr, None)

    def retain_member_handles(self):
        known = {(row['pid'], row['creation_time_100ns']) for row in self.retained_members}
        for identity in self.members():
            if (identity['pid'], identity['creation_time_100ns']) in known:
                continue
            handle = self.k.OpenProcess(0x1000 | 0x100000, False, identity['pid'])
            if not handle:
                continue
            member = wt.BOOL()
            times = [wt.FILETIME() for _ in range(4)]
            valid = (self.k.IsProcessInJob(handle, self.job, ctypes.byref(member)) and member.value
                     and self.k.GetProcessTimes(handle, *[ctypes.byref(value) for value in times])
                     and ((times[0].dwHighDateTime << 32) | times[0].dwLowDateTime) == identity['creation_time_100ns'])
            if valid:
                self.retained_members.append({**identity, 'handle': handle})
            else:
                self.k.CloseHandle(handle)

    def member_exit_observations(self):
        result = []
        for row in self.retained_members:
            code = wt.DWORD()
            begun=time.monotonic()-self.observation_started
            wait=self.k.WaitForSingleObject(row['handle'],0)
            wait_error=ctypes.get_last_error() if wait==0xffffffff else None
            complete = wait == 0
            observed = complete and self.k.GetExitCodeProcess(row['handle'], ctypes.byref(code))
            code_error=ctypes.get_last_error() if complete and not observed else None
            self.trace('retained-member-wait',started_seconds=begun,finished_seconds=time.monotonic()-self.observation_started,
                       handle_token=int(row['handle']),pid=row['pid'],creation_time_100ns=row['creation_time_100ns'],
                       raw_wait_result=wait,wait_error=wait_error,exit_code_api_called=complete,
                       get_exit_code_success=bool(observed) if complete else None,get_exit_code_error=code_error,
                       raw_exit_code=code.value if observed else None)
            result.append({key: value for key, value in row.items() if key != 'handle'} |
                          {'exit_observed': bool(observed), 'exit_code': code.value if observed else None})
        return result


class _DeadlineMonitor:
    """Only native ownership/transition operations; no evidence file I/O."""
    def __init__(self, owned, started, timeout, drain_timeout, cleanup_timeout,
                 poll_interval, injection, readiness_required=False, setup_timeout=None,
                 trigger_after_ready=None, remove_deadline=False, failsafe_seconds=2.0):
        self.owned,self.started=owned,started
        self.timeout,self.drain_timeout=timeout,drain_timeout
        self.cleanup_timeout,self.poll_interval=cleanup_timeout,poll_interval
        self.injection=injection
        self.readiness_required=readiness_required
        self.setup_timeout=min(setup_timeout or timeout,timeout)
        self.trigger_after_ready=trigger_after_ready
        self.remove_deadline,self.failsafe_seconds=remove_deadline,failsafe_seconds
        self.lock=threading.RLock()
        self.stop,self.done,self.ready_event=threading.Event(),threading.Event(),threading.Event()
        self.state=dict(thread_complete=False,timed_out=False,infrastructure_failure=False,
                        reason=None,native_exit_code=None,process_tree_complete=False,
                        cleanup_complete=False,cleanup_attempts=[],terminal=False,
                        phase='SUSPENDED_AND_OWNED',events=[],readiness=None)
        self.last_readiness_attempt=None
        self.thread=threading.Thread(target=self._run,name='owned-job-deadline',daemon=True)

    def seconds(self):return time.monotonic()-self.started
    def event(self,name):
        self.state['events'].append(dict(event=name,utc=_utc(),seconds=self.seconds()))
    def snapshot(self):
        if not self.lock.acquire(timeout=0.2):return None
        try:return copy.deepcopy(self.state)
        finally:self.lock.release()
    def resume(self):
        # Native resume and terminal-decision share one lock. No check/use gap.
        if not self.lock.acquire(timeout=0.2):return False
        try:
            if self.state['terminal'] or self.seconds()>=self.timeout:
                self.event('resume-refused-terminal-or-expired')
                return False
            self.owned.resume()
            self.state['phase']='RUNNING'
            self.event('resumed')
            return True
        finally:self.lock.release()

    def ready(self,details):
        # Only this caller writes the attempt; it remains available even when
        # the bounded transition-lock acquisition is rejected during cleanup.
        attempt=dict(started_seconds=self.seconds(),accepted=False,
                     invocation_deadline_seconds=self.timeout,
                     setup_deadline_seconds=self.setup_timeout)
        self.last_readiness_attempt=attempt
        if not self.lock.acquire(timeout=0.2):
            attempt.update(reason='TRANSITION_LOCK_TIMEOUT',finished_seconds=self.seconds())
            return False
        try:
            def reject(reason,stage):
                attempt.update(reason=reason,validation_stage=stage,phase=self.state['phase'],
                               terminal_reason=self.state['reason'],finished_seconds=self.seconds())
                self.state['readiness_rejection']=copy.deepcopy(attempt)
                return False
            if self.state['terminal']:return reject('TERMINAL','before-kernel-validation')
            if self.seconds()>=self.timeout:return reject('ABSOLUTE_INVOCATION_DEADLINE','before-kernel-validation')
            if self.seconds()>=self.setup_timeout:return reject('ABSOLUTE_SETUP_DEADLINE','before-kernel-validation')
            if self.state['phase']!='RUNNING':return reject('PHASE_NOT_RUNNING','before-kernel-validation')
            actual={(r['pid'],r['creation_time_100ns']) for r in self.owned.members()}
            expected={(r['pid'],r['creation_time_100ns']) for r in details['identities']}
            attempt.update(expected_identity_count=len(expected),actual_job_member_count=len(actual),
                           expected_identities=sorted(expected)[:64],actual_job_members=sorted(actual)[:64],
                           missing_expected_identities=sorted(expected-actual)[:64],
                           identity_snapshot_limit=64)
            # The job may also own native support processes. Require every
            # declared fixture identity; retain/account ALL job members.
            if not expected or not expected.issubset(actual):
                return reject('DECLARED_IDENTITIES_NOT_IN_OWNED_JOB','kernel-validation')
            self.owned.retain_member_handles()
            now=self.seconds()
            # Kernel identity validation also consumes the original deadline.
            # Never arm a ready injection after a slow validation exhausted it.
            if now>=self.timeout:return reject('ABSOLUTE_INVOCATION_DEADLINE','after-kernel-validation')
            if now>=self.setup_timeout:return reject('ABSOLUTE_SETUP_DEADLINE','after-kernel-validation')
            self.state['readiness']=dict(details=details,job_members_verified=True,
                                         actual_job_members=sorted(actual),additional_owned_members=sorted(actual-expected),
                                         ready_seconds=now,action_armed_seconds=now)
            self.state['phase']='READY'
            self.event('fixture-ready-and-injection-armed')
            self.ready_event.set()
            attempt.update(accepted=True,reason='ACCEPTED',validation_stage='after-kernel-validation',
                           phase='READY',finished_seconds=self.seconds())
            return True
        except Exception as exc:
            attempt.update(reason='READINESS_VALIDATION_EXCEPTION',error=repr(exc)[:1000],
                           finished_seconds=self.seconds())
            self.state['readiness_rejection']=copy.deepcopy(attempt)
            raise
        finally:self.lock.release()

    def observe(self):
        code=self.owned.exit_code();accounting=self.owned.accounting()
        root_wait=self.owned.last_root_wait;job_query=self.owned.last_accounting
        self.owned.trace('paired-root-and-job-observation',root_exit_code=code,
                         raw_root_wait=root_wait['raw_wait_result'],
                         root_wait_started_seconds=root_wait['started_seconds'],
                         root_wait_finished_seconds=root_wait['finished_seconds'],
                         accounting_started_seconds=job_query['started_seconds'],
                         accounting_finished_seconds=job_query['finished_seconds'],accounting=accounting)
        self.state['job_accounting']=accounting
        if code is not None:
            if self.state['native_exit_code'] is None:
                self.state['native_exit_observed_seconds']=self.seconds()
            self.state['native_exit_code']=code
        return code,accounting

    def cleanup(self):
        begun=time.monotonic()
        injection=self.injection if self.state['readiness'] is not None else None
        attempt=dict(started_utc=_utc(),started_seconds=self.seconds(),deadline_seconds=self.cleanup_timeout,
                     strategy='TerminateJobObject',success=False,status='RUNNING',native_termination_invoked=False,
                     injection_armed=injection is not None,timing_scope='common cleanup loop; no evidence I/O')
        self.state.update(phase='CLEANUP',cleanup_started_seconds=attempt['started_seconds'])
        cancel=threading.Event();failsafe_done=threading.Event();failsafe={}
        thread=None
        try:
            self.owned.retain_member_handles()
            self.owned.probe_handles('cleanup-entry')
            if injection=='terminate_error':
                raise OSError('injected terminate_error; native termination withheld, not a native success')
            if injection=='cleanup_timeout':
                # Exercise the COMMON observation/deadline loop with the real
                # owned process alive. No sleep/raise shortcut or fake API pass.
                attempt.update(strategy='TEST_WITHHOLD_NATIVE_TERMINATION',api_success=False,
                               controlled_deadline_check_removed=self.remove_deadline)
                if self.remove_deadline:
                    job=self.owned.job
                    def external_failsafe():
                        try:
                            if not cancel.wait(self.failsafe_seconds):
                                failsafe.update(started_seconds=self.seconds(),native_termination_invoked=True)
                                success=bool(self.owned.k.TerminateJobObject(job,1))
                                failsafe.update(native_api_success=success,finished_seconds=self.seconds())
                        except BaseException as exc:failsafe.update(native_api_success=False,error=repr(exc))
                        finally:failsafe_done.set()
                    thread=threading.Thread(target=external_failsafe,name='independent-cleanup-failsafe',daemon=True)
                    thread.start()
            else:
                self.state['terminate_api_started_seconds']=self.seconds()
                attempt['native_termination_invoked']=True
                try:attempt['strategy']=self.owned.terminate()
                finally:self.state['terminate_api_returned_seconds']=self.seconds()
                attempt['api_success']=True
            while True:
                code,accounting=self.observe()
                attempt['loop_observations']=attempt.get('loop_observations',0)+1
                if code is not None and accounting['active_processes']==0:
                    if injection=='cleanup_timeout':
                        raise RuntimeError('INDEPENDENT_FAILSAFE_FIRED_WITHOUT_CLEANUP_DEADLINE' if failsafe else 'TEST_PROCESS_EXITED_BEFORE_CLEANUP_DEADLINE')
                    attempt['success']=True
                    self.state.update(cleanup_complete=True,process_tree_complete=True,
                                      process_tree_complete_seconds=self.seconds())
                    break
                if failsafe_done.is_set() and not failsafe.get('native_api_success',False):
                    raise RuntimeError('INDEPENDENT_FAILSAFE_NATIVE_FAILURE')
                if not self.remove_deadline and time.monotonic()-begun>=self.cleanup_timeout:
                    attempt['deadline_observed_seconds']=self.seconds()
                    raise TimeoutError('CLEANUP_DEADLINE_EXCEEDED: owned tree remains active')
                time.sleep(self.poll_interval)
        except Exception as exc:
            attempt['error']=type(exc).__name__+': '+str(exc)
            self.state.update(infrastructure_failure=True,cleanup_complete=False,process_tree_complete=False)
            if thread:
                cancel.set();thread.join(0.5)
                attempt['external_failsafe']=dict(failsafe,configured_seconds=self.failsafe_seconds,thread_complete=not thread.is_alive())
                if thread.is_alive():
                    attempt['fallback_deferred']='Independent native failsafe has not returned; retain owned handles'
                    return
            fallback=dict(strategy='CloseHandle(job:KILL_ON_JOB_CLOSE)',started_seconds=self.seconds(),
                          started_utc=_utc(),success=False,completion_confirmed=False)
            self.owned.trace('fallback-begin',reason=attempt['error'])
            try:
                self.owned.probe_handles('cleanup-before-fallback')
                self.owned.close_job();fallback['success']=True
                until=time.monotonic()+min(self.cleanup_timeout,1.0)
                while self.owned.exit_code() is None and time.monotonic()<until:time.sleep(self.poll_interval)
                code=self.owned.exit_code()
                if code is not None:self.state['native_exit_code']=code
                fallback['known_member_exit_observations']=self.owned.member_exit_observations()
                # A closed job cannot supply whole-tree accounting. Never turn
                # this failed cleanup into PASS based on root/known members.
            except Exception as other:fallback['error']=repr(other)
            fallback.update(finished_seconds=self.seconds(),finished_utc=_utc())
            self.owned.trace('fallback-finished',close_succeeded=fallback['success'],
                             completion_confirmed=fallback['completion_confirmed'])
            attempt['fallback']=fallback
        finally:
            if thread:
                cancel.set();thread.join(0.5)
                attempt['external_failsafe']=dict(failsafe,configured_seconds=self.failsafe_seconds,thread_complete=not thread.is_alive())
            attempt.update(finished_seconds=self.seconds(),finished_utc=_utc(),seconds=time.monotonic()-begun,
                           status='COMPLETE' if attempt['success'] else 'FAILED')
            self.state.update(cleanup_attempts=[attempt],cleanup_finished_seconds=self.seconds())

    def _run(self):
        self.state.update(started_utc=_utc(),started_seconds=self.seconds())
        root_finished=None
        try:
            while True:
                with self.lock:
                    code,accounting=self.observe();now=self.seconds()
                    if code is not None and accounting['active_processes']==0 and now<self.timeout:
                        self.state.update(terminal=True,cleanup_complete=True,process_tree_complete=True,
                                          process_tree_complete_seconds=now,phase='NATIVE_COMPLETE')
                        break
                    if code is not None and root_finished is None:
                        root_finished=now;self.state['root_exit_descendants_pending_seconds']=now
                    ready=self.state['readiness']
                    reason=('COMMAND_TIMEOUT' if now>=self.timeout else
                            'SETUP_READINESS_TIMEOUT' if self.readiness_required and not ready and now>=self.setup_timeout else
                            'DESCENDANT_DRAIN_TIMEOUT' if root_finished is not None and now-root_finished>=self.drain_timeout else
                            'TEST_READY_TRIGGER' if ready and self.trigger_after_ready is not None and now>=ready['ready_seconds']+self.trigger_after_ready else
                            'MAIN_REQUESTED_STOP' if self.stop.is_set() else None)
                    if reason:
                        self.state.update(terminal=True,reason=reason,infrastructure_failure=True,
                                          timed_out=reason in ('COMMAND_TIMEOUT','SETUP_READINESS_TIMEOUT','DESCENDANT_DRAIN_TIMEOUT'),
                                          timeout_observed_seconds=now,phase='TERMINAL')
                        self.event('terminal-'+reason.lower());self.cleanup();break
                self.stop.wait(self.poll_interval)
        except BaseException as exc:
            with self.lock:
                self.state.update(terminal=True,infrastructure_failure=True,reason='WATCHDOG_OBSERVATION_FAILED',exception=repr(exc))
                self.cleanup()
        finally:
            self.state.update(thread_complete=True,finished_utc=_utc(),finished_seconds=self.seconds())
            self.done.set()


class _EvidenceWriter:
    """Coalesced durable snapshots, outside native lifecycle transition locks.

    The saved receipt states ACK_PENDING. The caller's returned command record
    supplies the actual fsync/replace acknowledgement and hashes that receipt.
    A file cannot truthfully attest the completion of its own final write.
    """
    def __init__(self,receipt,log,output,started,ready_event,pre_delay,ready_delay,test_control=None):
        self.receipt,self.log,self.output,self.started=receipt,log,output,started
        self.ready_event=ready_event;self.pre_delay=pre_delay;self.ready_delay=ready_delay
        self.condition=threading.Condition();self.latest=None;self.final=False
        self.done=threading.Event();self.delay_started=threading.Event();self.state={};self.data=b''
        # Diagnostic state only: no file I/O or native lifecycle operation is
        # performed while this short-lived observation lock is held.
        self.observation_lock=threading.Lock()
        self.sequence=0;self.latest_sequence=None
        self.observation=dict(event_limit=128,events=[],dropped_events=0,
                              submitted_sequence=0,final_submitted_sequence=None,
                              pending_sequence=None,in_flight_sequence=None,
                              last_done_sequence=None,pending_operation=None)
        self.thread=threading.Thread(target=self._run,name='command-evidence-writer',daemon=True)
        self.test_control=test_control
        if test_control is not None:test_control.attach(self)

    def _trace(self,event,**fields):
        row=dict(event=event,seconds=time.monotonic()-self.started,
                 thread_ident=threading.get_ident(),native_thread_id=threading.get_native_id(),**fields)
        with self.observation_lock:
            events=self.observation['events'];events.append(row)
            if len(events)>self.observation['event_limit']:
                events.pop(0);self.observation['dropped_events']+=1
            if event=='submitted':
                self.observation.update(submitted_sequence=fields['sequence'],
                                        pending_sequence=fields['sequence'])
                if fields['final']:self.observation['final_submitted_sequence']=fields['sequence']
            elif event=='consumed':
                self.observation.update(pending_sequence=None,in_flight_sequence=fields['sequence'])
            elif event=='snapshot-finished':
                self.observation.update(last_done_sequence=fields['sequence'],in_flight_sequence=None)
            elif event=='operation-begin':
                self.observation['pending_operation']=copy.deepcopy(row)
            elif event in ('operation-return','operation-error'):
                self.observation['last_operation']=copy.deepcopy(row)
                self.observation['pending_operation']=None
            return row

    def _operation(self,name,operation,*,sequence=None,final=None,**fields):
        self._trace('operation-begin',operation=name,sequence=sequence,final=final,**fields)
        try:
            if self.test_control is not None:
                self.test_control.before_operation(self,name,sequence,final)
            value=operation()
        except BaseException as exc:
            self._trace('operation-error',operation=name,sequence=sequence,final=final,
                        error=repr(exc)[:1000],**fields)
            raise
        self._trace('operation-return',operation=name,sequence=sequence,final=final,**fields)
        return value

    def diagnostics(self,budget_expired=False):
        # Snapshot inspection is bounded and contains no frame locals or data
        # buffers. In particular it never waits for the writer's filesystem I/O.
        with self.observation_lock:result=copy.deepcopy(self.observation)
        result.update(captured_seconds=time.monotonic()-self.started,
                      writer_thread_ident=self.thread.ident,
                      writer_native_thread_id=self.thread.native_id,
                      writer_alive=self.thread.is_alive(),done_event_set=self.done.is_set(),
                      available_writer_state=copy.deepcopy(self.state),
                      budget_expired=bool(budget_expired))
        if budget_expired:
            frame=sys._current_frames().get(self.thread.ident)
            stack=[]
            while frame is not None and len(stack)<16:
                stack.append(dict(file=frame.f_code.co_filename,function=frame.f_code.co_name,
                                  line=frame.f_lineno))
                frame=frame.f_back
            result.update(writer_stack=stack,writer_stack_limit=16,
                          writer_stack_truncated=frame is not None)
            del frame
        return result

    def submit(self,record,final=False):
        with self.condition:
            self.latest=copy.deepcopy(record);self.final|=final
            self.sequence+=1;self.latest_sequence=self.sequence
            self._trace('submitted',sequence=self.sequence,final=bool(final),
                        coalesced_final=bool(self.final))
            self.condition.notify()
        if self.test_control is not None:self.test_control.submitted(self,self.sequence,bool(final))
        return self.sequence
    def _run(self):
        reserved=False
        try:
            self._trace('writer-started')
            if self.ready_delay is not None:
                # Test-only barrier. Timeout monitoring continues while this
                # writer waits; the independent setup guard can cancel startup.
                if not self._operation('test-ready-event-wait',lambda:self.ready_event.wait(10)):
                    raise TimeoutError('TEST_WRITER_READINESS_NOT_REACHED')
            delay=self.pre_delay if self.pre_delay is not None else self.ready_delay
            if delay is not None:
                self.state['delay_started_seconds']=time.monotonic()-self.started;self.delay_started.set()
                self._operation('test-receipt-delay',lambda:time.sleep(delay),configured_seconds=delay)
                self.state['delay_finished_seconds']=time.monotonic()-self.started
            while True:
                with self.condition:
                    while self.latest is None:
                        self._trace('queue-wait-begin')
                        self.condition.wait()
                        self._trace('queue-wait-return')
                    row=self.latest;self.latest=None;final=self.final;sequence=self.latest_sequence
                    self._trace('consumed',sequence=sequence,final=bool(final))
                if final:
                    self._operation('output-flush',self.output.flush,sequence=sequence,final=final)
                    self._operation('output-fsync',lambda:os.fsync(self.output.fileno()),sequence=sequence,final=final)
                    self.data=self._operation('output-read',self.log.read_bytes,sequence=sequence,final=final,path=str(self.log))
                    log_hash=self._operation('output-hash',lambda:hashlib.sha256(self.data).hexdigest(),sequence=sequence,final=final)
                    row.update(sha256=log_hash,log_bytes=len(self.data),
                               log_complete=bool(row['process_tree_complete']))
                row.update(persistence_complete=None,persistence_state='ACK_PENDING',
                           evidence_snapshot=dict(sequence=sequence,final=bool(final)),
                           persistence_acknowledgement='Actual completion is recorded by caller; this receipt does not attest its own write')
                path=self.receipt if not reserved else self.receipt.with_name(self.receipt.name+'.pending-'+row['run_id'])
                stream=self._operation('receipt-open',lambda:path.open('x' if not reserved else 'w',encoding='utf-8',newline='\n'),
                                       sequence=sequence,final=final,path=str(path),mode='x' if not reserved else 'w')
                try:
                    # json.dump serializes and writes incrementally; keep that
                    # behavior unchanged and label this operation accordingly.
                    self._operation('receipt-json-serialize-and-write',lambda:json.dump(row,stream,indent=2),sequence=sequence,final=final)
                    self._operation('receipt-newline-write',lambda:stream.write('\n'),sequence=sequence,final=final)
                    self._operation('receipt-flush',stream.flush,sequence=sequence,final=final)
                    self._operation('receipt-fsync',lambda:os.fsync(stream.fileno()),sequence=sequence,final=final)
                finally:
                    self._operation('receipt-close',stream.close,sequence=sequence,final=final)
                if reserved:
                    self._operation('receipt-replace',lambda:os.replace(path,self.receipt),sequence=sequence,final=final,
                                    source=str(path),destination=str(self.receipt))
                reserved=True
                if final:
                    receipt_bytes=self._operation('receipt-readback',self.receipt.read_bytes,sequence=sequence,final=final,path=str(self.receipt))
                    receipt_hash=self._operation('receipt-hash',lambda:hashlib.sha256(receipt_bytes).hexdigest(),sequence=sequence,final=final)
                    self._operation('ack-state-publication',lambda:self.state.update(
                        complete=True,completed_seconds=time.monotonic()-self.started,
                        acknowledged_sequence=sequence,receipt_sha256=receipt_hash,
                        log_sha256=row['sha256'],log_bytes=len(self.data)),sequence=sequence,final=final)
                    self._trace('snapshot-finished',sequence=sequence,final=final)
                    break
                self._trace('snapshot-finished',sequence=sequence,final=final)
        except BaseException as exc:
            self._trace('writer-exception',error=repr(exc)[:1000])
            self.state.update(complete=False,error=repr(exc),failed_seconds=time.monotonic()-self.started)
        finally:
            self._operation('done-event-signal',self.done.set)


def run(command,cwd,timeout,log,*,cleanup_timeout=5.0,drain_timeout=2.0,poll_interval=0.05,
        persistence_timeout=15.0,_test_cleanup=None,_test_receipt_delay=None,
        _test_pre_resume_receipt_delay=None,_test_readiness=None,_test_setup_timeout=None,
        _test_trigger_after_ready=None,_test_remove_cleanup_deadline=False,_test_cleanup_failsafe=2.0,
        _test_ready_action=None,_test_persistence=None):
    """Invocation deadline never resets. Receipt I/O cannot block resume/cleanup.

    Native completion and evidence acknowledgement have separate finite budgets;
    Windows/native scheduling is not a hard real-time guarantee. An unconfirmed
    writer/cleanup result is nonpassing and must block subsequent commands.
    """
    started=time.monotonic();command=list(map(str,command));cwd,log=Path(cwd).resolve(),Path(log).resolve()
    run_id=uuid.uuid4().hex;receipt=log.with_name(log.name+'.receipt.json')
    if receipt.exists():receipt=log.with_name(log.name+'.'+run_id+'.receipt.json')
    record=dict(schema=2,run_id=run_id,command=command,cwd=str(cwd),exit_code=None,native_exit_observed=False,
                timed_out=False,log=log.name,receipt=receipt.name,started_utc=_utc(),finished_utc=None,seconds=0.0,
                invocation_monotonic_origin_seconds=started,
                monotonic_clock_implementation=time.get_clock_info('monotonic').implementation,
                timeout_seconds=timeout,drain_timeout_seconds=drain_timeout,cleanup_timeout_seconds=cleanup_timeout,
                persistence_timeout_seconds=persistence_timeout,process=None,job_identity=run_id,
                ownership='suspended root assigned to private job before serialized resume',
                cleanup_attempts=[],cleanup_complete=False,process_tree_complete=False,persistence_complete=False,
                infrastructure_failure=False,status='PREPARING',reason=None,events=[],receipt_errors=[],
                observed_job_members=[],sha256=None,log_complete=False)
    if _test_readiness is not None:
        record['readiness_probes']=dict(attempted=0,retained_limit=64,dropped=0,observations=[])
    def event(name):record['events'].append(dict(event=name,utc=_utc(),seconds=time.monotonic()-started))
    owned=monitor=writer=output=stdin=None
    joined=True;data=b''
    def sync():
        if monitor is None:return
        w=monitor.snapshot()
        if w is None:
            record.update(infrastructure_failure=True,reason='WATCHDOG_SNAPSHOT_UNCONFIRMED',
                          process_tree_complete=False,cleanup_complete=False)
            return
        record['watchdog']=w
        for key in ('timed_out','process_tree_complete','cleanup_complete','cleanup_attempts'):
            record[key]=copy.deepcopy(w[key])
        record['infrastructure_failure']|=w['infrastructure_failure']
        if w['reason']:record['reason']=w['reason']
        if w['native_exit_code'] is not None:record.update(exit_code=w['native_exit_code'],native_exit_observed=True)
        if 'job_accounting' in w:record['job_accounting']=w['job_accounting']
        if w['readiness']:record['readiness']=w['readiness']
        # Monitor owns serialized transition events; retain preparation events.
        record['events']=[e for e in record['events'] if not e.get('monitor_event')]+[
            dict(e,monitor_event=True) for e in w['events']]
    event('preparation-started')
    try:
        for value in (timeout,cleanup_timeout,drain_timeout,poll_interval,persistence_timeout):
            if not isinstance(value,(int,float)) or not math.isfinite(value) or value<=0:raise ValueError('Finite positive budgets required')
        if _test_cleanup not in (None,'terminate_error','cleanup_timeout'):raise ValueError('Unknown test injection')
        if _test_cleanup and _test_readiness is None:raise ValueError('Running cleanup injection requires verified readiness')
        if _test_remove_cleanup_deadline and _test_cleanup!='cleanup_timeout':raise ValueError('Deadline removal only in qualified finite cleanup control')
        if _test_readiness is not None and not callable(_test_readiness):raise ValueError('Readiness callback required')
        for delay in (_test_receipt_delay,_test_pre_resume_receipt_delay):
            if delay is not None and not 0<delay<=10:raise ValueError('Finite test writer delay <=10 required')
        if os.name!='nt' or not command:raise ValueError('Windows command required')
        output=log.open('xb',buffering=0);stdin=open(os.devnull,'rb',buffering=0)
        if time.monotonic()-started>=timeout:raise TimeoutError('Invocation budget exhausted during preparation')
        owned=_WindowsJob(started);record['process']=owned.launch(command,cwd,output,stdin)
        record['observed_job_members']=owned.members();event('created-suspended-and-assigned')
        monitor=_DeadlineMonitor(owned,started,timeout,drain_timeout,cleanup_timeout,poll_interval,
                                 _test_cleanup,_test_readiness is not None,_test_setup_timeout,
                                 _test_trigger_after_ready,_test_remove_cleanup_deadline,_test_cleanup_failsafe)
        monitor.thread.start();joined=False
        writer=_EvidenceWriter(receipt,log,output,started,monitor.ready_event,
                               _test_pre_resume_receipt_delay,_test_receipt_delay,_test_persistence)
        writer.submit(record);writer.thread.start()
        if _test_pre_resume_receipt_delay is not None:
            # Bounded scheduler handshake only, never waits for persistence.
            if not writer.delay_started.wait(min(0.25,max(0,timeout-(time.monotonic()-started)))):
                raise TimeoutError('Test writer did not start before setup guard')
        if not monitor.resume():raise TimeoutError('Resume refused after terminal deadline')
        sync();record['status']='RUNNING';writer.submit(record)
        while not monitor.done.wait(poll_interval):
            if writer.done.is_set() and writer.state.get('error'):raise OSError('Evidence writer failed: '+writer.state['error'])
            if _test_readiness is not None and not monitor.ready_event.is_set():
                probes=record['readiness_probes'];probes['attempted']+=1
                probe=dict(ordinal=probes['attempted'],started_seconds=time.monotonic()-started,
                           verdict='PROBE_STARTED')
                probes['observations'].append(probe)
                if len(probes['observations'])>probes['retained_limit']:
                    probes['observations'].pop(0);probes['dropped']+=1
                try:
                    # Callback owns a bounded nonblocking observation channel;
                    # it never runs under the native transition lock.
                    details=_test_readiness()
                    probe.update(callback_finished_seconds=time.monotonic()-started,
                                 details_returned=bool(details))
                    accepted=bool(details) and monitor.ready(details)
                    probe['verdict']=str(getattr(_test_readiness,'verdict','NO_READY_DETAILS'))[:200] if not details else monitor.last_readiness_attempt['reason']
                    if details:probe['validation']=copy.deepcopy(monitor.last_readiness_attempt)
                except Exception as exc:
                    probe.update(verdict='PROBE_EXCEPTION',error=repr(exc)[:1000])
                    raise
                finally:
                    probe['finished_seconds']=time.monotonic()-started
                    probe['elapsed_seconds']=probe['finished_seconds']-probe['started_seconds']
                    probe['completed_after_invocation_deadline']=probe['finished_seconds']>=timeout
                    probe['monitor_done_at_completion']=monitor.done.is_set()
                if accepted:
                    if _test_ready_action is not None:
                        record['readiness_action']=dict(started_seconds=time.monotonic()-started)
                        try:_test_ready_action()
                        finally:record['readiness_action']['finished_seconds']=time.monotonic()-started
                    sync();writer.submit(record)
            elif _test_readiness is not None and callable(getattr(_test_readiness,'drain_accepted',None)):
                _test_readiness.drain_accepted()  # Bounded memory/IPC only; no deadline reset.
        if _test_pre_resume_receipt_delay is not None:
            record['test_late_resume_accepted']=monitor.resume()
        sync();record['status']='NATIVE_COMPLETE' if not record['infrastructure_failure'] else 'INFRASTRUCTURE_FAILURE'
    except Exception as exc:
        record.update(infrastructure_failure=True,status='INFRASTRUCTURE_FAILURE',
                      reason=record['reason'] or 'COMMAND_SETUP_OR_OBSERVATION_FAILED',exception=repr(exc))
        event('exception')
        if monitor:monitor.stop.set()
        elif owned and owned.process:
            # Assignment/setup failure cannot resume. Retained handles own it.
            try:
                api=owned.terminate();until=time.monotonic()+cleanup_timeout
                while owned.exit_code() is None and time.monotonic()<until:time.sleep(poll_interval)
                code=owned.exit_code();record.update(exit_code=code,native_exit_observed=code is not None)
                complete=code is not None and (not owned.assigned or owned.accounting()['active_processes']==0)
                record.update(process_tree_complete=complete,cleanup_complete=complete,
                              cleanup_attempts=[dict(strategy=api,success=complete)])
            except Exception as other:record['setup_cleanup_error']=repr(other)
        else:record.update(process_tree_complete=True,cleanup_complete=True)
    finally:
        if monitor:
            monitor.stop.set();join_start=time.monotonic();monitor.thread.join(cleanup_timeout+_test_cleanup_failsafe+1)
            joined=not monitor.thread.is_alive();sync()
            record['watchdog_join']=dict(completed=joined,seconds=time.monotonic()-join_start,
                                         configured_bound=cleanup_timeout+_test_cleanup_failsafe+1)
            if not joined:record.update(infrastructure_failure=True,reason='WATCHDOG_JOIN_INCOMPLETE',process_tree_complete=False,cleanup_complete=False)
        failsafe_complete=all(a.get('external_failsafe',{}).get('thread_complete',True)
                              for a in record['cleanup_attempts'])
        if not failsafe_complete:
            record.update(infrastructure_failure=True,reason='FAILSAFE_JOIN_INCOMPLETE',
                          process_tree_complete=False,cleanup_complete=False,owned_handles_retained=True)
        if owned and joined and failsafe_complete:
            # Normal completion closes an empty job; fallback uncertainty stays
            # nonpassing even when later retained process handles show exit.
            owned.probe_handles('final-before-handle-close')
            before_close=owned.native_observations()
            record['native_before_handle_close']=dict(
                captured_seconds=before_close['captured_seconds'],
                dropped_events=before_close['dropped_events'],
                root_and_member_probes=before_close['identity_stages'].get('final-before-handle-close'))
            try:
                if owned.job:owned.close_job()
                code=owned.exit_code()
                if code is not None:record.update(exit_code=code,native_exit_observed=True)
            except Exception as exc:record.update(infrastructure_failure=True,exit_observation_error=repr(exc))
            owned.close_process_handles()
        if owned:record['native_observations']=owned.native_observations()
        if stdin:stdin.close()
        # Optional callback diagnostics are a bounded in-memory snapshot, not
        # a new readiness probe or a read of a possibly blocked output file.
        if _test_readiness is not None and callable(getattr(_test_readiness,'snapshot',None)):
            snapshot_started=time.monotonic()-started
            try:
                record['readiness_observation']=copy.deepcopy(_test_readiness.snapshot())
                record['readiness_observation_captured_seconds']=time.monotonic()-started
            except Exception as exc:
                record.update(infrastructure_failure=True,reason='READINESS_SNAPSHOT_FAILED',
                              readiness_observation_error=repr(exc)[:1000])
            record['readiness_observation_snapshot_seconds']=time.monotonic()-started-snapshot_started
        record['finished_utc']=_utc();event('native-lifecycle-finished')
        if output:
            if writer is None:
                writer=_EvidenceWriter(receipt,log,output,started,threading.Event(),None,None,_test_persistence)
                final_sequence=writer.submit(record,final=True);writer.thread.start()
            else:final_sequence=writer.submit(record,final=True)
            wait_started=time.monotonic();wait_deadline=wait_started+persistence_timeout
            wait_result=False;wait_observations=[]
            # A platform timed wait can return unsignalled slightly before the
            # monotonic deadline. Recheck that same deadline; never restart it.
            for ordinal in range(64):
                remaining=wait_deadline-time.monotonic()
                if remaining<=0:break
                attempt_started=time.monotonic()
                wait_result=writer.done.wait(remaining)
                attempt_returned=time.monotonic()
                wait_observations.append(dict(started_seconds=attempt_started-started,
                    returned_seconds=attempt_returned-started,signalled=bool(wait_result)))
                if wait_result or attempt_returned>=wait_deadline:break
                time.sleep(min(0.001,max(0,wait_deadline-time.monotonic())))
            wait_returned=time.monotonic()
            record['persistence_wait_return_observation']=writer.diagnostics(
                budget_expired=not wait_result or wait_returned>wait_deadline)
            if _test_persistence is not None:_test_persistence.after_wait(writer,wait_result)
            # A done signal is not thread exit. Join only within the SAME fixed
            # acknowledgement budget; late completion cannot upgrade a failure.
            join_started=time.monotonic()
            writer.thread.join(max(0,wait_deadline-join_started))
            join_returned=time.monotonic();writer_complete=not writer.thread.is_alive()
            timely=(bool(wait_result) and wait_returned<=wait_deadline and join_returned<=wait_deadline)
            exact_final=(writer.state.get('acknowledged_sequence')==final_sequence)
            acknowledged=(timely and writer_complete and writer.done.is_set() and exact_final
                          and writer.state.get('complete') is True
                          and writer.state.get('completed_seconds',float('inf'))<=wait_deadline-started)
            record.update(persistence_complete=acknowledged,persistence_state='ACKNOWLEDGED' if acknowledged else 'UNCONFIRMED',
                          persistence=dict(writer.state,writer_thread_complete=writer_complete,
                              done_event_set=writer.done.is_set(),wait_seconds=time.monotonic()-wait_started,
                              configured_wait_seconds=persistence_timeout,final_submitted_sequence=final_sequence,
                              exact_final_acknowledged=exact_final,acknowledgement_within_deadline=timely,
                              join_started_seconds=join_started-started,join_returned_seconds=join_returned-started,
                              absolute_deadline_seconds=wait_deadline-started))
            record['persistence_diagnostics']=writer.diagnostics(budget_expired=not wait_result)
            record['persistence_diagnostics']['caller_wait']=dict(
                started_seconds=wait_started-started,deadline_seconds=wait_started-started+persistence_timeout,
                returned_seconds=wait_returned-started,wait_returned_signalled=bool(wait_result),
                observed_wait_seconds=wait_returned-wait_started,
                wait_attempts=wait_observations,wait_attempt_limit=64,
                acknowledged=bool(acknowledged))
            if acknowledged:
                data=writer.data;record.update(sha256=hashlib.sha256(data).hexdigest(),log_bytes=len(data),
                                             log_complete=record['process_tree_complete'])
                record['receipt_sha256']=writer.state['receipt_sha256']
            else:
                record.update(infrastructure_failure=True,reason=record['reason'] or 'PERSISTENCE_UNCONFIRMED')
                record['receipt_errors'].append(copy.deepcopy(writer.state))
            if 'delay_started_seconds' in writer.state:
                record['test_receipt_delay_started_seconds']=writer.state['delay_started_seconds']
                record['test_receipt_delay_finished_seconds']=writer.state.get('delay_finished_seconds')
            if writer_complete:output.close()
        else:record.update(persistence_complete=False,log_not_created=True,infrastructure_failure=True)
        if _test_cleanup:record['test_cleanup_injection']=_test_cleanup
        if command_infrastructure_failed(record) or not record['persistence_complete']:
            record.update(infrastructure_failure=True,status='INFRASTRUCTURE_FAILURE')
        else:record['status']='COMPLETED'
        record.update(finished_utc=_utc(),seconds=time.monotonic()-started)
    return record,data.decode('utf-8',errors='replace')

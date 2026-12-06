"""SoC-local Windows command ownership, bounded observation and direct-file logs.

No ALU recovery imports. See docs/EXECUTION_CONTRACT.md for the finite contract.
"""
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import threading
import time

CLEANUP_SECONDS = 5.0
FINALIZE_SECONDS = 5.0
LOG_LIMIT = 16 * 1024 * 1024


class FinalizationError(RuntimeError):
    def __init__(self, message, observations):
        super().__init__(message)
        self.observations = list(observations)


def bounded_io(fn, seconds=FINALIZE_SECONDS, observations=None, _control=None):
    """Bound the caller's decision; a late daemon completion cannot become PASS."""
    result = {}
    observations = [] if observations is None else observations
    def note(phase, **fields):
        if len(observations) < 48:
            observations.append({'phase':phase, 'at':time.monotonic(), **fields})
    event = threading.Event()
    def worker():
        note('operation_start')
        try:
            result['value'] = fn()
        except BaseException as exc:
            result['error'] = repr(exc)
        result['completed_at'] = time.monotonic()
        note('operation_completed', error=result.get('error'))
        if _control == 'delay_ack':
            note('injected_delayed_ack'); time.sleep(.4)
        if _control == 'missing_ack':
            note('injected_missing_ack'); return
        result['ack_at'] = time.monotonic()
        note('ack_emission_enter')
        event.set()
        note('ack_emission_return')
    deadline = time.monotonic() + max(0, seconds)
    note('caller_start', deadline=deadline)
    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    note('wait_enter')
    received = event.wait(max(0, deadline - time.monotonic()))
    decision_at = time.monotonic()
    note('ack_received', received=received, thread_alive=thread.is_alive())
    if (not received or result.get('completed_at', float('inf')) > deadline
            or result.get('ack_at', float('inf')) > deadline or decision_at > deadline):
        note('caller_decision', accepted=False)
        raise FinalizationError('FINALIZATION_UNCONFIRMED', observations)
    if 'error' in result:
        note('caller_decision', accepted=False)
        raise FinalizationError('FINALIZATION_ERROR: ' + result['error'], observations)
    note('caller_decision', accepted=True)
    return result.get('value')


def save_json(path, record):
    data = json.dumps(record, indent=2) + '\n'
    observations = []
    def note(phase):
        observations.append({'phase':phase, 'at':time.monotonic()})
    def write():
        note('open_start')
        with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
            note('open_complete')
            stream.write(data)
            note('write_complete')
            stream.flush()
            note('flush_complete')
            os.fsync(stream.fileno())
            note('fsync_complete')
        note('close_complete')
    try:
        return bounded_io(write, observations=observations)
    finally:
        # Serialized only after the measured operation/decision. This is a
        # bounded snapshot; a late daemon event cannot change the decision.
        print('FINALIZATION_OBSERVATION ' + json.dumps({'path':str(path),
              'events':list(observations), 'dropped':0}), flush=True)


if os.name == 'nt':
    K = C.WinDLL('kernel32', use_last_error=True)
    class STARTUP(C.Structure):
        _fields_ = [('cb', W.DWORD), ('reserved', W.LPWSTR), ('desktop', W.LPWSTR),
                    ('title', W.LPWSTR), ('x', W.DWORD), ('y', W.DWORD),
                    ('xs', W.DWORD), ('ys', W.DWORD), ('xc', W.DWORD), ('yc', W.DWORD),
                    ('fill', W.DWORD), ('flags', W.DWORD), ('show', W.WORD),
                    ('reserved2size', W.WORD), ('reserved2', C.c_void_p),
                    ('stdin', W.HANDLE), ('stdout', W.HANDLE), ('stderr', W.HANDLE)]
    class INFO(C.Structure):
        _fields_ = [('process', W.HANDLE), ('thread', W.HANDLE), ('pid', W.DWORD), ('tid', W.DWORD)]
    class BASIC(C.Structure):
        _fields_ = [('process_time', C.c_longlong), ('job_time', C.c_longlong),
                    ('flags', W.DWORD), ('min_ws', C.c_size_t), ('max_ws', C.c_size_t),
                    ('active_limit', W.DWORD), ('affinity', C.c_size_t),
                    ('priority', W.DWORD), ('scheduling', W.DWORD)]
    class IO(C.Structure):
        _fields_ = [(n, C.c_ulonglong) for n in ['read_ops','write_ops','other_ops','read_bytes','write_bytes','other_bytes']]
    class EXT(C.Structure):
        _fields_ = [('basic', BASIC), ('io', IO), ('process_mem', C.c_size_t),
                    ('job_mem', C.c_size_t), ('peak_process', C.c_size_t), ('peak_job', C.c_size_t)]
    class PIDS(C.Structure):
        _fields_ = [('assigned', W.DWORD), ('count', W.DWORD), ('pids', C.c_size_t * 256)]
    def api(name, restype, args):
        fn = getattr(K, name); fn.restype = restype; fn.argtypes = args
        return fn
    create_job = api('CreateJobObjectW', W.HANDLE, [C.c_void_p, W.LPCWSTR])
    set_job = api('SetInformationJobObject', W.BOOL, [W.HANDLE, C.c_int, C.c_void_p, W.DWORD])
    query_job = api('QueryInformationJobObject', W.BOOL, [W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.c_void_p])
    assign = api('AssignProcessToJobObject', W.BOOL, [W.HANDLE, W.HANDLE])
    in_job = api('IsProcessInJob', W.BOOL, [W.HANDLE, W.HANDLE, C.POINTER(W.BOOL)])
    create = api('CreateProcessW', W.BOOL, [W.LPCWSTR, W.LPWSTR, C.c_void_p, C.c_void_p,
                 W.BOOL, W.DWORD, C.c_void_p, W.LPCWSTR, C.POINTER(STARTUP), C.POINTER(INFO)])
    resume = api('ResumeThread', W.DWORD, [W.HANDLE])
    wait = api('WaitForSingleObject', W.DWORD, [W.HANDLE, W.DWORD])
    exit_code = api('GetExitCodeProcess', W.BOOL, [W.HANDLE, C.POINTER(W.DWORD)])
    times = api('GetProcessTimes', W.BOOL, [W.HANDLE] + [C.POINTER(W.FILETIME)] * 4)
    process_id = api('GetProcessId', W.DWORD, [W.HANDLE])
    open_process = api('OpenProcess', W.HANDLE, [W.DWORD, W.BOOL, W.DWORD])
    terminate_job = api('TerminateJobObject', W.BOOL, [W.HANDLE, W.UINT])
    terminate_root = api('TerminateProcess', W.BOOL, [W.HANDLE, W.UINT])
    close = api('CloseHandle', W.BOOL, [W.HANDLE])


def checked(ok, label):
    if not ok:
        raise OSError(C.get_last_error(), label)


def identity(handle):
    ft = [W.FILETIME() for _ in range(4)]
    checked(times(handle, *(C.byref(x) for x in ft)), 'GetProcessTimes')
    return {'pid': int(process_id(handle)),
            'creation_filetime': (ft[0].dwHighDateTime << 32) | ft[0].dwLowDateTime,
            'handle': int(handle)}


def run_owned(argv, cwd, log_path, seconds, absolute_deadline=None):
    """Return FAIL on timeout even if cleanup subsequently confirms completion."""
    start = time.monotonic()
    deadline = min(start + seconds, absolute_deadline if absolute_deadline is not None else float('inf'))
    r = {'argv': list(map(str, argv)), 'cwd': str(cwd), 'log': str(log_path),
         'started_at': start, 'deadline': deadline, 'status': 'FAIL', 'exit_code': None,
         'process_complete': False, 'events': [], 'owned': [], 'error': None}
    job = None; pi = None; members = {}; output = None; null = None; assigned = False
    root_signalled = False
    def event(name, **data):
        r['events'].append({'event': name, 'at': time.monotonic(), **data})
    def observe():
        ids = PIDS()
        checked(query_job(job, 3, C.byref(ids), C.sizeof(ids), None), 'QueryInformationJobObject')
        if ids.count > 256 or ids.assigned > 256:
            raise RuntimeError('OWNED_PROCESS_LIMIT')
        for pid in ids.pids[:ids.count]:
            if pid not in members:
                h = open_process(0x100000 | 0x1000, False, pid)
                if not h:
                    # A process may exit between the job snapshot and OpenProcess.
                    again = PIDS()
                    checked(query_job(job, 3, C.byref(again), C.sizeof(again), None), 'QueryJob recheck')
                    if pid in again.pids[:again.count]:
                        raise OSError(C.get_last_error(), 'OpenProcess owned member')
                    event('member_exited_before_retention', pid=int(pid))
                    continue
                owned = W.BOOL()
                checked(in_job(h, job, C.byref(owned)), 'IsProcessInJob')
                if not owned.value:
                    close(h); raise RuntimeError('OWNERSHIP_MISMATCH')
                members[int(pid)] = h
                event('member_retained', **identity(h))
        observations = []
        for pid, h in members.items():
            state = wait(h, 0); err = C.get_last_error() if state == 0xffffffff else 0
            code = W.DWORD(); code_ok = bool(exit_code(h, C.byref(code)))
            observations.append({**identity(h), 'wait': int(state), 'wait_error': err,
                                 'exit_api_success': code_ok, 'exit_value': int(code.value),
                                 'at': time.monotonic()})
        r['owned'] = observations; r['job_active_observed'] = int(ids.count)
        r['observation_at'] = time.monotonic()
        return ids.count == 0 and bool(observations) and all(x['wait'] == 0 for x in observations)
    try:
        if os.name != 'nt': raise RuntimeError('Windows Job Object execution required')
        if deadline <= start: raise RuntimeError('AGGREGATE_DEADLINE')
        exe = shutil.which(str(argv[0]))
        if not exe: raise FileNotFoundError('Missing executable: ' + str(argv[0]))
        output = bounded_io(lambda: open(log_path, 'xb', buffering=0))
        null = open(os.devnull, 'rb')
        import msvcrt
        oh, ih = msvcrt.get_osfhandle(output.fileno()), msvcrt.get_osfhandle(null.fileno())
        job = create_job(None, None); checked(job, 'CreateJobObject')
        limits = EXT(); limits.basic.flags = 0x2000  # KILL_ON_JOB_CLOSE, no breakaway
        checked(set_job(job, 9, C.byref(limits), C.sizeof(limits)), 'SetInformationJobObject')
        si = STARTUP(); si.cb = C.sizeof(si); si.flags = 0x100
        si.stdin = ih; si.stdout = oh; si.stderr = oh
        pi = INFO()
        os.set_handle_inheritable(ih, True); os.set_handle_inheritable(oh, True)
        try:
            command = C.create_unicode_buffer(subprocess.list2cmdline(list(map(str, argv))))
            checked(create(exe, command, None, None, True, 0x4 | 0x08000000,
                           None, str(cwd), C.byref(si), C.byref(pi)), 'CreateProcessW suspended')
        finally:
            os.set_handle_inheritable(ih, False); os.set_handle_inheritable(oh, False)
        event('created_suspended', **identity(pi.process))
        members[int(pi.pid)] = pi.process
        checked(assign(job, pi.process), 'AssignProcessToJobObject'); assigned = True
        owned = W.BOOL(); checked(in_job(pi.process, job, C.byref(owned)), 'IsProcessInJob root')
        if not owned.value: raise RuntimeError('ROOT_NOT_OWNED')
        event('contained_before_resume')
        if resume(pi.thread) == 0xffffffff: raise OSError(C.get_last_error(), 'ResumeThread')
        event('resumed')
        while time.monotonic() < deadline:
            complete = observe()
            if complete and time.monotonic() <= deadline:
                r['process_complete'] = True; event('completion_confirmed'); break
            if wait(pi.process, 0) == 0 and not root_signalled:
                root_signalled = True
                event('root_signalled_observed', job_count_from_prior_snapshot=r['job_active_observed'])
            # Job membership and process waits are not an atomic snapshot. Root
            # completion does not reset the original deadline or prove failure.
            time.sleep(min(.02, max(0, deadline - time.monotonic())))
        if not r['process_complete']:
            raise RuntimeError('ROOT_EXIT_WITH_ACTIVE_DESCENDANT' if root_signalled else 'COMMAND_DEADLINE')
        code = W.DWORD(); checked(exit_code(pi.process, C.byref(code)), 'GetExitCodeProcess root')
        r['exit_code'] = int(code.value); r['status'] = 'COMPLETE'
    except Exception as exc:
        r['error'] = str(exc)
    finally:
        if pi and pi.process and not r['process_complete']:
            r['before_cleanup'] = {'owned': r['owned'], 'job_count':r.get('job_active_observed'),
                                   'at':r.get('observation_at')}
            event('cleanup_enter')
            ok = terminate_job(job, 124) if assigned else terminate_root(pi.process, 124)
            event('termination_requested', api_success=bool(ok), error=0 if ok else C.get_last_error())
            cleanup_deadline = time.monotonic() + CLEANUP_SECONDS
            try:
                while time.monotonic() < cleanup_deadline:
                    observed = observe() if assigned else wait(pi.process, 0) == 0
                    if observed and time.monotonic() <= cleanup_deadline:
                        r['process_complete'] = True; event('cleanup_completion_confirmed'); break
                    time.sleep(.02)
            except Exception as exc:
                r['cleanup_error'] = str(exc)
            if not r['process_complete']: r['cleanup_error'] = 'OWNED_COMPLETION_UNCONFIRMED'
            code = W.DWORD()
            if exit_code(pi.process, C.byref(code)): r['exit_code'] = int(code.value)
        if pi and pi.thread: close(pi.thread)
        for h in set(members.values()): close(h)
        if pi and pi.process and pi.process not in members.values(): close(pi.process)
        if job:
            ok = close(job); event('job_closed', api_success=bool(ok), error=0 if ok else C.get_last_error())
        if null: null.close()
        if output:
            try: bounded_io(output.close)
            except Exception as exc: r['error'] = str(exc); r['status'] = 'FAIL'
        r['finished_at'] = time.monotonic()
        r['unresolved_owned'] = [x for x in r['owned'] if x['wait'] != 0] if not r['process_complete'] else []
    return r


def read_log(path):
    def read():
        with Path(path).open('rb') as stream:
            data = stream.read(LOG_LIMIT + 1)
        if len(data) > LOG_LIMIT: raise RuntimeError('LOG_SIZE_LIMIT')
        return data
    return bounded_io(read)


class Session:
    """Fail-closed command ledger; one session stops at its first failure."""
    def __init__(self, out, budget):
        self.out = Path(out); self.started = time.monotonic(); self.deadline = self.started + budget
        self.commands = []; self.failed = False

    def command(self, label, argv, cwd, seconds, allowed=(0,), required=(), forbidden=()):
        import re
        if self.failed: raise RuntimeError('DEPENDENT_LAUNCH_SUPPRESSED')
        rec = {'label': label, 'status': 'NOT RUN'}; self.commands.append(rec)
        try:
            receipt = run_owned(argv, cwd, self.out / (label + '.log'), seconds,
                                self.deadline - CLEANUP_SECONDS - FINALIZE_SECONDS)
            rec.update(receipt)
            if receipt['status'] != 'COMPLETE' or not receipt['process_complete']:
                raise RuntimeError(receipt.get('error') or 'PROCESS_INCOMPLETE')
            data = read_log(receipt['log']); text = data.decode('utf-8', errors='replace')
            rec['log_sha256'] = hashlib.sha256(data).hexdigest()
            if receipt['exit_code'] not in allowed: raise RuntimeError('UNEXPECTED_EXIT')
            if any(not re.search(p, text, re.M) for p in required): raise RuntimeError('MISSING_REQUIRED_MARKER')
            if any(re.search(p, text, re.M) for p in forbidden): raise RuntimeError('UNEXPECTED_DIAGNOSTIC')
            rec['status'] = 'PASS'
            return text
        except Exception as exc:
            self.failed = True; rec['status'] = 'FAIL'; rec['error'] = str(exc)
            raise

"""Three single-shot native process observations; no simulator or production fix."""
import argparse
import copy
import ctypes
from ctypes import wintypes as wt
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
import uuid

from process_lifecycle import _WindowsJob

PYTHON = Path(r'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe')
CONDITIONS = ('normal-bounded-exit', 'explicit-terminate-job', 'kill-on-close')
CHILD = r'''
import ctypes,json,os,sys,threading,time
from ctypes import wintypes as w
p=json.loads(sys.argv[1]); start=time.monotonic_ns()
t=threading.Timer(9.0,lambda:os._exit(88));t.daemon=True;t.start()
timer_armed=time.monotonic_ns()
k=ctypes.WinDLL('kernel32',use_last_error=True)
k.OpenEventW.argtypes=[w.DWORD,w.BOOL,w.LPCWSTR];k.OpenEventW.restype=w.HANDLE
k.SetEvent.argtypes=[w.HANDLE];k.SetEvent.restype=w.BOOL
k.CloseHandle.argtypes=[w.HANDLE];k.CloseHandle.restype=w.BOOL
h=k.OpenEventW(2,False,p['event'])
if not h:raise ctypes.WinError(ctypes.get_last_error())
print('NATIVE_EXIT_START '+json.dumps(dict(pid=os.getpid(),startup_ns=start,timer_armed_ns=timer_armed,marker_write_ns=time.monotonic_ns(),hold=p['hold']),sort_keys=True),flush=True)
flushed=time.monotonic_ns()
print('NATIVE_EXIT_SIGNAL '+json.dumps(dict(pid=os.getpid(),start_flush_return_ns=flushed),sort_keys=True),flush=True)
if not k.SetEvent(h):raise ctypes.WinError(ctypes.get_last_error())
k.CloseHandle(h)
time.sleep(p['hold'])
print('NATIVE_EXIT_END '+str(os.getpid()),flush=True)
'''


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('utf-8')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n', encoding='utf-8')


class Observation:
    def __init__(self, owned, started):
        self.owned, self.started = owned, started
        self.rows, self.events, self.transitions, self.errors = [], [], [], []
        self.dropped = self.transition_dropped = self.error_count = 0
        self.last_key = None
        self.k = owned.k
        self.k.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
        self.k.QueryFullProcessImageNameW.restype = wt.BOOL
        self.add(owned.process, 'original-root', owned.identity, False)

    def seconds(self):
        return time.monotonic()-self.started

    def error(self, **row):
        self.error_count+=1
        if len(self.errors)<32:self.errors.append(row)

    def add(self, handle, role, expected, close):
        pid = self.k.GetProcessId(handle)
        pid_error = ctypes.get_last_error() if not pid else None
        times = [wt.FILETIME() for _ in range(4)]
        ok = bool(self.k.GetProcessTimes(handle, *[ctypes.byref(x) for x in times]))
        time_error = ctypes.get_last_error() if not ok else None
        creation = ((times[0].dwHighDateTime << 32)|times[0].dwLowDateTime) if ok else None
        member = wt.BOOL()
        member_ok = bool(self.k.IsProcessInJob(handle, self.owned.job, ctypes.byref(member)))
        member_error = ctypes.get_last_error() if not member_ok else None
        image = ctypes.create_unicode_buffer(32768); size = wt.DWORD(len(image))
        image_ok = bool(self.k.QueryFullProcessImageNameW(handle, 0, image, ctypes.byref(size)))
        image_error = ctypes.get_last_error() if not image_ok else None
        valid = bool(pid and ok and member_ok and member.value and image_ok and
                     pid == expected['pid'] and (expected.get('creation_time_100ns') in (None, creation)))
        row = dict(handle=handle, handle_token=int(handle), role=role, close=close,
                   pid=pid or expected['pid'], creation_time_100ns=creation,
                   image=image.value if image_ok else None, identity_valid=valid,
                   observed_seconds=self.seconds(), get_process_id_error=pid_error,
                   get_process_times_error=time_error, membership_error=member_error,
                   image_error=image_error, in_owned_job=bool(member.value) if member_ok else None)
        self.rows.append(row)
        if not valid:self.error(kind='MEMBER_IDENTITY_OR_IMAGE_UNRESOLVED', pid=expected['pid'])

    def discover(self):
        if not self.owned.job:return
        capacity = 16
        buffer = ctypes.create_string_buffer(8+capacity*ctypes.sizeof(ctypes.c_size_t))
        ok = self.k.QueryInformationJobObject(self.owned.job, 3, buffer, len(buffer), None)
        if not ok:
            self.error(kind='JOB_MEMBER_ENUMERATION_FAILED', error=ctypes.get_last_error())
            return
        count = wt.DWORD.from_buffer(buffer, 4).value
        if count > capacity:raise RuntimeError('JOB_MEMBER_CAPACITY_EXCEEDED')
        for index in range(count):
            pid = ctypes.c_size_t.from_buffer(buffer, 8+index*ctypes.sizeof(ctypes.c_size_t)).value
            if any(r['role']=='retained-member' and r['pid']==pid for r in self.rows):continue
            if len(self.rows)>=17:
                self.error(kind='TOTAL_RETAINED_MEMBER_LIMIT',pid=pid);continue
            handle = self.k.OpenProcess(0x1000|0x100000, False, pid)
            if not handle:
                self.error(kind='OBSERVED_MEMBER_OPEN_FAILED', pid=pid, error=ctypes.get_last_error())
                continue
            self.add(handle, 'retained-member', dict(pid=pid), True)

    def sample(self, stage):
        self.discover()
        probes = []
        for row in self.rows:
            begun = self.seconds(); handle = row['handle']
            wait = self.k.WaitForSingleObject(handle, 0)
            wait_error = ctypes.get_last_error() if wait == 0xffffffff else None
            code = wt.DWORD(); code_ok = bool(self.k.GetExitCodeProcess(handle, ctypes.byref(code)))
            code_error = ctypes.get_last_error() if not code_ok else None
            times = [wt.FILETIME() for _ in range(4)]
            times_ok = bool(self.k.GetProcessTimes(handle, *[ctypes.byref(x) for x in times]))
            times_error = ctypes.get_last_error() if not times_ok else None
            creation = ((times[0].dwHighDateTime << 32)|times[0].dwLowDateTime) if times_ok else None
            probes.append(dict(role=row['role'], handle_token=row['handle_token'], pid=row['pid'],
                creation_time_100ns=row['creation_time_100ns'], observed_creation_time_100ns=creation,
                image=row['image'], started_seconds=begun, finished_seconds=self.seconds(),
                wait_result=wait, wait_error=wait_error, raw_exit_code=code.value if code_ok else None,
                get_exit_code_error=code_error, get_process_times_error=times_error,
                exit_time_100ns=((times[1].dwHighDateTime << 32)|times[1].dwLowDateTime) if times_ok else None,
                identity_valid=row['identity_valid'] and creation==row['creation_time_100ns']))
        accounting = None
        if self.owned.job:
            try:accounting = self.owned.accounting()
            except Exception as exc:self.error(kind='ACCOUNTING_FAILED', error=repr(exc))
        identities = {(r['pid'], r['creation_time_100ns']) for r in self.rows}
        complete = bool(probes) and all(p['wait_result']==0 and p['identity_valid'] and
            p['wait_error'] is None and p['get_exit_code_error'] is None and p['get_process_times_error'] is None for p in probes)
        if accounting is not None:
            complete = complete and accounting['active_processes']==0 and accounting['total_processes']==len(identities)
        row = dict(stage=stage, seconds=self.seconds(), probes=probes, accounting=accounting,
                   all_observed_handles_signalled=complete, identity_errors=copy.deepcopy(self.errors),
                   completion_scope='Retained observed handles; live-job accounting also required when available')
        self.events.append(row)
        if len(self.events)>128:self.events.pop(8);self.dropped+=1
        key = [(p['handle_token'],p['wait_result'],p['raw_exit_code'],p['exit_time_100ns']) for p in probes],accounting
        if key!=self.last_key:
            self.transitions.append(copy.deepcopy(row));self.last_key=copy.deepcopy(key)
            if len(self.transitions)>32:self.transitions.pop(1);self.transition_dropped+=1
        return row

    def summary(self):
        return dict(identities=[{k:v for k,v in r.items() if k not in ('handle','close')} for r in self.rows],
                    event_limit=128, first_event_limit=8, events=self.events, dropped_events=self.dropped,
                    transition_limit=32, transitions=self.transitions, dropped_transitions=self.transition_dropped,
                    identity_errors=self.errors,error_limit=32,error_count=self.error_count,
                    dropped_errors=max(0,self.error_count-len(self.errors)),total_handle_limit=17)


def condition(name, folder):
    started = time.monotonic(); owned = None; observer = None; event = None
    output = folder/'child.log'; stream = output.open('xb', buffering=0)
    stdin = open(os.devnull, 'rb', buffering=0)
    result = dict(name=name, count=1, status='FAIL', original_bound_result=None, late_observation=None,
                  action=None, handle_closes=[], command=None, stop_remaining=True)
    try:
        owned = _WindowsJob(started); k = owned.k
        k.CreateEventW.argtypes=[ctypes.c_void_p,wt.BOOL,wt.BOOL,wt.LPCWSTR];k.CreateEventW.restype=wt.HANDLE
        event_name = 'Local\\RoohanNativeExit_'+uuid.uuid4().hex
        event = k.CreateEventW(None, True, False, event_name)
        if not event:raise ctypes.WinError(ctypes.get_last_error(), 'CreateEventW')
        payload = dict(event=event_name, hold=0.3 if name==CONDITIONS[0] else 8.0)
        command = [str(PYTHON), '-B', '-c', CHILD, json.dumps(payload)]
        result['command']=command
        owned.launch(command, folder, stream, stdin);observer=Observation(owned,started)
        observer.sample('suspended-and-owned');owned.resume()
        setup_deadline = started+3.0; notified = None
        while time.monotonic()<setup_deadline:
            row=observer.sample('setup')
            state=k.WaitForSingleObject(event,0)
            if state==0:
                notified=time.monotonic();result['notification_monotonic_ns']=time.monotonic_ns();break
            if state not in (0,258):raise ctypes.WinError(ctypes.get_last_error(),'WaitForSingleObject(event)')
            if row['all_observed_handles_signalled']:break
            time.sleep(0.025)
        result['notification_seconds']=None if notified is None else notified-started
        if notified is None:raise RuntimeError('FINITE_START_NOTIFICATION_NOT_OBSERVED')
        while time.monotonic()<min(notified+0.2,setup_deadline):
            observer.sample('before-action');time.sleep(min(0.025,max(0,notified+0.2-time.monotonic())))
        if time.monotonic()>=setup_deadline:raise RuntimeError('SETUP_ABSOLUTE_DEADLINE')
        action_started=time.monotonic()
        observer.sample('immediately-before-action')
        result['action']=dict(started_seconds=action_started-started,kind=name)
        try:
            if name==CONDITIONS[1]:result['action']['native_api']=owned.terminate()
            elif name==CONDITIONS[2]:owned.close_job();result['action']['native_api']='CloseHandle(job:KILL_ON_JOB_CLOSE)'
            result['action'].update(success=True,error=None,native_api_called=name!=CONDITIONS[0])
        except Exception as exc:
            result['action'].update(success=False,error=repr(exc),winerror=getattr(exc,'winerror',None))
            raise
        finally:result['action']['returned_seconds']=time.monotonic()-started
        original_deadline=started+3.0 if name==CONDITIONS[0] else action_started+1.0
        while True:
            row=observer.sample('original-bound')
            now=time.monotonic()
            if row['all_observed_handles_signalled'] or now>=original_deadline:break
            time.sleep(min(0.025,max(0,original_deadline-now)))
        expected_code=0 if name==CONDITIONS[0] else 1 if name==CONDITIONS[1] else None
        root_code=next(p['raw_exit_code'] for p in row['probes'] if p['role']=='original-root')
        original_ok=(row['all_observed_handles_signalled'] and now<=original_deadline and not observer.errors
                     and (expected_code is None or root_code==expected_code))
        result['original_bound_result']=dict(passed=original_ok,deadline_seconds=original_deadline-started,
            observed_seconds=now-started,expected_root_exit_code=expected_code,snapshot=copy.deepcopy(row))
        frozen=canonical(result['original_bound_result']);result['original_snapshot_sha256']=hashlib.sha256(frozen).hexdigest()
        late_started=time.monotonic();late_deadline=original_deadline+10.0
        # This independent window cannot change the original result or allowance.
        while not row['all_observed_handles_signalled'] and time.monotonic()<late_deadline:
            time.sleep(min(0.05,max(0,late_deadline-time.monotonic())))
            if time.monotonic()>=late_deadline:break
            row=observer.sample('late-diagnostic-only')
        late_confirmed=row['all_observed_handles_signalled'] and row['seconds']<=late_deadline-started and not observer.errors
        result['late_observation']=dict(started_seconds=late_started-started,deadline_seconds=late_deadline-started,
            completed_seconds=time.monotonic()-started,additional_window_limit_seconds=10.0,snapshot=copy.deepcopy(row),
            completion_confirmed_within_window=late_confirmed,
            original_result_unchanged=canonical(result['original_bound_result'])==frozen,
            interpretation='Late signalling is latency evidence only; finite natural exit/self-expiry may also occur')
        result.update(status='PASS' if original_ok else 'FAIL',stop_remaining=not late_confirmed)
    except Exception as exc:
        result['diagnostic']=type(exc).__name__+': '+str(exc)
    finally:
        if owned:
            if owned.job:
                try:owned.close_job()
                except Exception as exc:result['containment_error']=repr(exc)
            if observer:
                result['observations']=observer.summary()
                for row in observer.rows:
                    if row['close']:
                        begun=time.monotonic()-started;ok,error=owned.close_observed(row['handle'],'diagnostic-retained-member')
                        result['handle_closes'].append(dict(handle_token=row['handle_token'],pid=row['pid'],
                            creation_time_100ns=row['creation_time_100ns'],started_seconds=begun,
                            finished_seconds=time.monotonic()-started,success=bool(ok),error=error))
            owned.close_process_handles()
            if event:owned.close_observed(event,'diagnostic-start-event')
            result['native_helper_trace']=owned.native_observations()
            if any(e['event']=='handle-close-return' and not e['success'] for e in result['native_helper_trace']['events']):
                result.update(status='FAIL',probe_error='HANDLE_CLOSE_UNCONFIRMED',stop_remaining=True)
        stdin.close();stream.close()
    result['seconds']=time.monotonic()-started
    if (result.get('late_observation') or {}).get('completion_confirmed_within_window'):
        result.update(log_sha256=sha(output),log_bytes=output.stat().st_size,log_state='FINAL: observed handles signalled')
        try:
            lines=output.read_text(encoding='utf-8').splitlines()
            starts=[json.loads(x.split(' ',1)[1]) for x in lines if x.startswith('NATIVE_EXIT_START ')]
            signals=[json.loads(x.split(' ',1)[1]) for x in lines if x.startswith('NATIVE_EXIT_SIGNAL ')]
            root_pid=owned.identity['pid']
            if len(starts)!=1 or len(signals)!=1 or starts[0]['pid']!=root_pid or signals[0]['pid']!=root_pid:
                raise ValueError('START_OR_SIGNAL_MARKER_COUNT_OR_IDENTITY')
            stamps=[starts[0][k] for k in ('startup_ns','timer_armed_ns','marker_write_ns')]
            stamps += [signals[0]['start_flush_return_ns'],result['notification_monotonic_ns']]
            if stamps!=sorted(stamps):raise ValueError('TIMER_FLUSH_NOTIFICATION_ORDER')
            if name==CONDITIONS[0] and lines.count('NATIVE_EXIT_END '+str(root_pid))!=1:
                raise ValueError('NORMAL_END_MARKER_MISSING')
            result['marker_validation']=dict(status='PASS',start=starts[0],signal=signals[0],
                notification_monotonic_ns=result['notification_monotonic_ns'],
                scope='START flush precedes observed named-event notification; fixed child sets event only after both marker flushes')
        except Exception as exc:
            result.update(status='FAIL',probe_error=repr(exc),marker_validation=dict(status='FAIL'),stop_remaining=True)
    else:result.update(log_sha256=None,log_state='NOT FINALIZED: owned completion unconfirmed; no final-byte claim')
    # Image hashing and report writes occur after native observations, never in the hot path.
    result['image_hashes']={}
    for image in {r.get('image') for r in result.get('observations',{}).get('identities',[]) if r.get('image')}:
        try:result['image_hashes'][image]=dict(sha256=sha(image),bytes=Path(image).stat().st_size)
        except Exception as exc:result['image_hashes'][image]=dict(error=repr(exc))
    write(folder/'result.json',result)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--source-revision',help='Declared commit bound by independent caller preflight')
    args=parser.parse_args()
    if os.name!='nt' or Path(sys.executable).resolve()!=PYTHON.resolve():raise RuntimeError('QUALIFIED_WINDOWS_PYTHON_REQUIRED')
    if args.source_revision and not re.fullmatch('[0-9a-f]{40}',args.source_revision):raise ValueError('FULL_SOURCE_SHA_REQUIRED')
    if os.environ.get('PYTHONOPTIMIZE')!='0' or os.environ.get('PYTHONDONTWRITEBYTECODE')!='1':raise RuntimeError('REQUIRED_PYTHON_ENVIRONMENT')
    workspace=Path(__file__).resolve().parents[2]
    if not args.output.resolve().is_relative_to(workspace):raise RuntimeError('OUTPUT_OUTSIDE_TASK_WORKSPACE')
    for key in ('TEMP','TMP'):
        if not os.environ.get(key) or not Path(os.environ[key]).resolve().is_relative_to(workspace):
            raise RuntimeError('TEMP_TMP_OUTSIDE_TASK_WORKSPACE')
    if args.output.exists():raise FileExistsError('FRESH_OUTPUT_REQUIRED')
    args.output.mkdir(parents=True)
    purposes=('Observe natural bounded exit without a termination API',
              'Observe explicit owned-job termination with exit code 1',
              'Observe last-job-handle closure; no extra job handle is retained')
    plan=dict(conditions=[dict(name=n,count=1,purpose=p) for n,p in zip(CONDITIONS,purposes)],qualified_python=str(PYTHON),
        python_version=sys.version,source_revision_declared=args.source_revision,
        environment={k:os.environ[k] for k in ('TEMP','TMP','PYTHONOPTIMIZE','PYTHONDONTWRITEBYTECODE')},
        input_sha256={p.name:sha(p) for p in (Path(__file__),Path(__file__).with_name('process_lifecycle.py'))},
        command=sys.argv,creation_flags='CREATE_SUSPENDED|EXTENDED_STARTUPINFO_PRESENT|CREATE_NO_WINDOW',
        creation_flags_hex='0x08080004',job_limit_flags_hex='0x2000',job_handle_duplicated=False,
        stdout_stderr='same task-owned USB file handle',stdin='NUL',setup_absolute_seconds=3.0,
        post_notification_delay_seconds=0.2,normal_original_invocation_seconds=3.0,
        termination_original_action_seconds=1.0,late_diagnostic_window_seconds=10.0,
        finite_child_timer_seconds=9.0,normal_hold_seconds=0.3,termination_hold_seconds=8.0,
        differences=['Minimal -c child; no production qualifier imports, UDP READY, asynchronous writer or persistence acknowledgement',
                     'Independent named-event startup notification after timer arming and marker flush',
                     'Late window retains same process handles; never extends the original pass criterion'],
        scope='Native diagnostic only; no lifecycle inventory, integrated gate, optimizer or HDL pass claim')
    write(args.output/'PLAN.json',plan)
    results=[dict(name=n,status='NOT RUN',diagnostic='NOT_STARTED') for n in CONDITIONS]
    for index,name in enumerate(CONDITIONS):
        folder=args.output/name;folder.mkdir()
        results[index]=condition(name,folder)
        if results[index]['stop_remaining']:
            for row in results[index+1:]:row['diagnostic']='PRIOR_OWNED_STATE_OR_IDENTITY_UNRESOLVED'
            break
    code=0 if all(r['status']=='PASS' for r in results) else 1
    result=dict(scope=plan['scope'],conditions=results,exit_code=code,status='PASS' if code==0 else 'FAIL',
                counts={s:sum(r['status']==s for r in results) for s in ('PASS','FAIL','NOT RUN')},
                interpretation='Single-shot diagnostics do not establish lifecycle repeatability or root cause')
    write(args.output/'results.json',result)
    print('NATIVE_EXIT_DIAGNOSTIC_'+result['status']+' '+json.dumps(result['counts'],sort_keys=True))
    return code


if __name__=='__main__':
    sys.exit(main())

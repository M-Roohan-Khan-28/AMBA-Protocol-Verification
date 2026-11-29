#!/usr/bin/env python3
"""Finite Windows process-lifecycle qualification; no HDL or simulator launch.

All real fixture processes carry independent UUIDs and self-expiry timers.
The legacy demonstration injects a failed taskkill and a shorter cleanup bound
into an isolated copy of the old function, not into production configuration.
It reproduces lost receipts after cleanup failure, not the Questa stall.
"""
import argparse
import copy
import ctypes
import datetime
import hashlib
import inspect
import json
import math
import os
import re
import socket
from pathlib import Path
import subprocess
import sys
import threading
import time
import types
import uuid

EXPECTED_FIXTURES = (
    'success', 'intentional-nonzero', 'timeout-owned-descendants',
    'delayed-receipt-watchdog',
    'parent-exit-finite-drain', 'parent-exit-drain-timeout',
    'cleanup-terminate-error', 'cleanup-deadline',
    'missing-executable-unknown-exit', 'suppress-later-launch',
    'expected-fault-continuation', 'reject-library-lock',
    'reject-library-optimizer-lock', 'legacy-cleanup-timeout-escape',
    'focus-pre-resume-persistence', 'focus-ready-terminate-error',
    'focus-ready-cleanup-deadline', 'focus-cleanup-deadline-removal',
    'focus-ready-delayed-persistence', 'focus-missing-readiness',
    'persistence-fast-final', 'persistence-busy-final', 'persistence-expiry-late',
    'persistence-late-after-return',
    'native-cleanup-reporting-guard', 'failure-finalization',
)

FOCUSED_FIXTURES = EXPECTED_FIXTURES[14:20]
PERSISTENCE_FIXTURES = EXPECTED_FIXTURES[20:24]
# This is measurement tolerance, not extra command/cleanup budget. The mutant
# deliberately exceeds the same predicate used by the passing deadline control.
SCHEDULING_TOLERANCE_SECONDS = 0.5


def require(condition, diagnostic):
    if not condition:
        raise ValueError(diagnostic)


def write_json(path, value):
    started = time.monotonic()
    text = json.dumps(value, indent=2) + '\n'
    serialized = time.monotonic()
    Path(path).write_text(text, encoding='utf-8')
    written = time.monotonic()
    return {'serialization_seconds': serialized-started,
            'write_text_seconds': written-serialized,
            'total_seconds': written-started,
            'captured_bytes': Path(path).stat().st_size}


def require_native_completion(receipt):
    """Report unconfirmed native cleanup before inspecting optional timing."""
    require(receipt.get('native_exit_observed') is True and
            receipt.get('cleanup_complete') is True and
            receipt.get('process_tree_complete') is True,
            'NATIVE_CLEANUP_UNCONFIRMED')
    value = receipt.get('watchdog', {}).get('process_tree_complete_seconds')
    require(isinstance(value, (int, float)) and not isinstance(value, bool) and
            math.isfinite(value) and value >= 0,
            'NATIVE_COMPLETION_TIMESTAMP_MISSING')
    return value


def native_completion_proof(receipt):
    complete = require_native_completion(receipt)
    trace = receipt.get('native_observations', {})
    require(trace.get('event_limit') == 96 and trace.get('transition_limit') == 32 and
            trace.get('identity_probe_handle_limit') == 16 and trace.get('identity_stage_limit') == 4,
            'NATIVE_OBSERVATION_CAPS_CHANGED')
    events = trace.get('events', [])
    require(len(events) <= 96 and len(trace.get('transitions', [])) <= 32 and
            len(trace.get('identity_stages', {})) <= 4 and
            all(isinstance(e.get('seconds'), (int, float)) and math.isfinite(e['seconds']) and e['seconds'] >= 0 for e in events),
            'NATIVE_OBSERVATION_BOUNDS_OR_ORDER')
    pairs = [e for e in events if e['event'] == 'paired-root-and-job-observation' and
             e.get('raw_root_wait') == 0 and e.get('root_exit_code') is not None and
             e.get('accounting', {}).get('active_processes') == 0 and e['seconds'] <= complete]
    require(pairs, 'PAIRED_NATIVE_COMPLETION_PROOF_MISSING')
    pair = pairs[-1]
    times = [pair[k] for k in ('root_wait_started_seconds', 'root_wait_finished_seconds',
                              'accounting_started_seconds', 'accounting_finished_seconds', 'seconds')]
    require(all(isinstance(t, (int, float)) and math.isfinite(t) for t in times) and
            times == sorted(times) and times[-1] <= complete,
            'PAIRED_NATIVE_API_TIMES_INVALID')
    stages = trace['identity_stages']
    for stage_name in ('cleanup-entry', 'final-before-handle-close'):
        stage = stages.get(stage_name, {})
        probes = stage.get('probes', [])
        require(probes and len(probes) <= 16 and stage.get('omitted_handles') == 0,
                'NATIVE_IDENTITY_PROBES_INCOMPLETE')
        require(any(p['role'] == 'root' for p in probes) and
                any(p['role'] == 'retained-member' for p in probes), 'NATIVE_ROOT_OR_RETAINED_PROBE_MISSING')
        for probe in probes:
            require(probe['expected_pid'] == probe['observed_pid'] and
                    probe['expected_creation_time_100ns'] == probe['observed_creation_time_100ns'] and
                    probe['get_process_times_success'] and probe['get_exit_code_success'] and
                    probe['membership_success'] and probe['in_owned_job'] and
                    all(probe.get(k) is None for k in ('get_process_id_error', 'get_process_times_error',
                        'get_exit_code_error', 'wait_error', 'membership_error')) and
                    stage['started_seconds'] <= probe['started_seconds'] <= probe['finished_seconds'] <= stage['finished_seconds'],
                    'NATIVE_HANDLE_IDENTITY_OR_API_ERROR')
    require(stages['final-before-handle-close']['finished_seconds'] <=
            receipt['native_before_handle_close']['captured_seconds'], 'NATIVE_FINAL_PROBE_AFTER_CAPTURE')
    return {'paired_observation': pair, 'completion_seconds': complete,
            'checked_identity_stages': ['cleanup-entry', 'final-before-handle-close'],
            'handle_policy': 'PID and creation identity per owned handle; numeric handle reuse is allowed'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('utf-8')


class PersistenceControl:
    """Finite private writer gates; real production durability operations still run.

    The busy control holds a nonfinal receipt-fsync boundary until final submit.
    The expiry control holds final receipt-readback until the test-only wait has
    expired, then observes late completion before the caller's ACK decision.
    No queue/observation lock may be held while calling these hooks.
    """
    def __init__(self, mode):
        self.mode=mode;self.writer=None
        self.entered=threading.Event();self.release=threading.Event()
        self.lock=threading.Lock();self.state={'mode':mode,'events':[],'hold_bound_seconds':5.0}

    def note(self, event, **fields):
        row={'event':event,'monotonic_seconds':time.monotonic(),**fields}
        with self.lock:
            require(len(self.state['events'])<32,'PERSISTENCE_CONTROL_EVENT_LIMIT')
            self.state['events'].append(row)
        return row

    def snapshot(self):
        with self.lock:return copy.deepcopy(self.state)

    def attach(self, writer):
        require(self.writer is None,'PERSISTENCE_CONTROL_ATTACHED_TWICE')
        self.writer=writer;self.note('attached')

    def before_operation(self, writer, name, sequence, final):
        wanted=(self.mode=='busy' and name=='receipt-fsync' and not final or
                self.mode in ('expiry','after-return') and name=='receipt-readback' and final)
        if not wanted or self.entered.is_set():return
        with self.lock:self.state.update(held_operation=name,held_sequence=sequence,held_final=bool(final))
        self.note('operation-held',operation=name,sequence=sequence,final=bool(final))
        self.entered.set()
        signalled=self.release.wait(5.0)
        self.note('operation-released',release_signalled=signalled)
        require(signalled,'PERSISTENCE_TEST_GATE_RELEASE_TIMEOUT')

    def submitted(self, writer, sequence, final):
        self.note('snapshot-submitted',sequence=sequence,final=bool(final))
        if final:
            with self.lock:self.state['final_submitted_sequence']=sequence
            if self.mode=='busy':
                with self.lock:self.state['premature_ack_at_final_submit']=writer.done.is_set() or writer.state.get('complete') is True
                self.release.set()
        elif self.mode=='busy' and writer.thread.ident is not None:
            # The initial submission precedes thread.start(). A later nonfinal
            # submission waits for the actual writer boundary, not a guessed sleep.
            require(self.entered.wait(5.0),'BUSY_INTERIM_WRITE_NOT_ENTERED')

    def after_wait(self, writer, wait_result):
        if self.mode not in ('expiry','after-return'):return
        expiry_observation=writer.diagnostics(budget_expired=not wait_result)
        with self.lock:
            self.state.update(wait_returned_signalled=bool(wait_result),
                              at_wait_return=copy.deepcopy(expiry_observation),
                              at_wait_return_sha256=hashlib.sha256(canonical(expiry_observation)).hexdigest())
        self.note('caller-wait-returned',wait_returned_signalled=bool(wait_result))
        if self.mode=='after-return':return
        self.release.set();self.note('late-writer-released')
        writer.thread.join(5.0)
        complete=not writer.thread.is_alive()
        self.note('late-writer-join-returned',thread_complete=complete)
        with self.lock:self.state['late_writer_thread_complete']=complete
        require(complete,'LATE_PERSISTENCE_WRITER_JOIN_UNCONFIRMED')

    def finish(self):
        """Finite containment even when a control's intended predicate fails."""
        self.release.set()
        if self.writer is not None and self.writer.thread.ident is not None:
            self.writer.thread.join(5.0)
            complete=not self.writer.thread.is_alive()
            with self.lock:self.state['final_observed_writer_thread_complete']=complete
            return complete
        return self.writer is None


def process_identity(pid):
    """Read only: distinguish an exited fixture from a reused Windows PID."""
    from ctypes import wintypes
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x1000, False, int(pid))
    if not handle:
        error = ctypes.get_last_error()
        if error == 87:  # ERROR_INVALID_PARAMETER: PID no longer exists.
            return {'pid': pid, 'present': False}
        return {'pid': pid, 'present': None, 'error': error}
    try:
        creation, end, kernel_time, user_time = [wintypes.FILETIME() for _ in range(4)]
        code = wintypes.DWORD()
        if not kernel.GetProcessTimes(handle, ctypes.byref(creation), ctypes.byref(end),
                                      ctypes.byref(kernel_time), ctypes.byref(user_time)):
            return {'pid': pid, 'present': None, 'error': ctypes.get_last_error()}
        if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)):
            return {'pid': pid, 'present': None, 'error': ctypes.get_last_error()}
        return {'pid': pid, 'present': True, 'creation_time_100ns':
                (creation.dwHighDateTime << 32) | creation.dwLowDateTime,
                'active': code.value == 259, 'observed_exit_code': code.value}
    finally:
        kernel.CloseHandle(handle)


def fixture_process(payload):
    """Finite fixture; readiness telemetry uses IPC, mandatory markers use stdout."""
    startup_ns=time.monotonic_ns()
    expiry=threading.Timer(max(0.01,payload['expires_unix']-time.time()),lambda:os._exit(88))
    expiry.daemon=True;expiry.start();timer_armed_ns=time.monotonic_ns()
    own=process_identity(os.getpid())
    row={'identity':payload['identity'],'family':payload['family'],'pid':os.getpid(),
         'ppid':os.getppid(),'role':payload['role'],'expires_unix':payload['expires_unix'],
         'creation_time_100ns':own.get('creation_time_100ns')}
    start_line='LIFECYCLE_FIXTURE_START '+json.dumps(row,sort_keys=True)
    partial_line='LIFECYCLE_PARTIAL_OUTPUT '+payload['identity']
    startup={'startup_ns':startup_ns,'timer_armed_ns':timer_armed_ns}
    channel=None
    if payload.get('readiness_endpoint'):
        endpoint=tuple(payload['readiness_endpoint'])
        channel=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        channel.bind(('127.0.0.1',0));channel.settimeout(0.05)
    def progress(stage):
        if channel:
            message={'kind':'progress','family':payload['family'],'row':row,'stage':stage,
                     'timeline':dict(startup),'notification_mode':payload.get('notification_mode','normal')}
            channel.sendto(json.dumps(message,sort_keys=True).encode('utf-8'),endpoint)
    try:
        startup['marker_write_about_to_start_ns']=time.monotonic_ns()
        progress('marker-write-about-to-start')
        startup['marker_write_ns']=time.monotonic_ns()
        print(start_line+'\n'+partial_line,flush=True)
        startup['marker_flush_return_ns']=time.monotonic_ns()
        progress('marker-flush-returned')
        mode=payload['mode']
        if mode in ('tree','parent') and payload.get('depth',0):
            child=dict(payload,identity=uuid.uuid4().hex,role=payload['role']+'.child',depth=payload['depth']-1)
            if mode=='parent':child.update(mode='normal',hold=payload['child_hold'])
            subprocess.Popen([sys.executable,'-B',str(Path(__file__).resolve()),'--fixture',json.dumps(child)],close_fds=True)
        if channel and payload.get('notification_mode')!='missing':
            notification_ns=time.monotonic_ns()
            packet={'family':payload['family'],'row':row,'start_line':start_line,
                    'partial_line':partial_line,'timeline':dict(startup,notification_ns=notification_ns)}
            encoded=json.dumps(packet,sort_keys=True).encode('utf-8')
            if len(encoded)>8192:raise ValueError('FIXTURE_READINESS_PACKET_LIMIT')
            while time.time()<payload['expires_unix']:
                channel.sendto(encoded,endpoint)
                try:response,origin=channel.recvfrom(2048)
                except socket.timeout:continue
                ack=json.loads(response)
                if origin==endpoint and ack=={'accepted':payload['identity'],'family':payload['family']}:
                    consumed={'kind':'ack-consumed','family':payload['family'],
                              'identity':payload['identity'],'received_ns':time.monotonic_ns()}
                    for _ in range(3):channel.sendto(json.dumps(consumed).encode('utf-8'),endpoint)
                    break
            else:raise TimeoutError('FIXTURE_READINESS_ACK_EXPIRED')
        if mode!='parent':time.sleep(payload.get('hold',0.1))
        for line in payload.get('extra_lines',[]):print(line,flush=True)
        print('LIFECYCLE_FIXTURE_END '+payload['identity'],flush=True)
        return payload.get('exit',0)
    finally:
        if channel:channel.close()


def identities(text):
    rows = []
    for line in text.splitlines():
        if line.startswith('LIFECYCLE_FIXTURE_START '):
            rows.append(json.loads(line.split(' ', 1)[1]))
    require(len({r['identity'] for r in rows}) == len(rows), 'DUPLICATE_FIXTURE_UUID')
    return rows


class ReadinessHandshake:
    """Per-launch loopback IPC, never a command.log reader.

    Each bounded datagram duplicates exact START/PARTIAL logical lines only
    after the fixture flushed them. Kernel identity and owned-job validation
    precede acceptance. Final raw-log matching/hashing remains mandatory.
    """
    def __init__(self,family,expected_processes):
        self.family,self.expected=family,expected_processes
        self.socket=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        self.socket.bind(('127.0.0.1',0));self.socket.setblocking(False)
        self.endpoint=self.socket.getsockname();self.packets={};self.addresses={};self.ack_consumed={};self.progress={}
        self.events=[];self.dropped_events=0;self.probes=0;self.datagrams=0
        self.verdict='NO_NOTIFICATION';self.closed=False;self.invalid=False
        self.note('listener-bound',endpoint=self.endpoint)
    def note(self,event,**fields):
        row=dict(event=event,monotonic_ns=time.monotonic_ns(),**fields)
        if len(self.events)<64:self.events.append(row)
        else:self.dropped_events+=1
    def reject(self,reason,**fields):
        self.verdict=reason;self.invalid=True;self.note('notification-rejected',reason=reason,**fields)
    def record_progress(self,packet,address,received_ns):
        row=packet['row'];identity=row['identity'];stage=packet['stage'];t=packet['timeline']
        require(packet['family']==self.family==row['family'] and address[0]=='127.0.0.1','PROGRESS_IDENTITY_OR_ORIGIN')
        require(stage in ('marker-write-about-to-start','marker-flush-returned'),'PROGRESS_STAGE')
        require(t['startup_ns']<=t['timer_armed_ns']<=t['marker_write_about_to_start_ns']<=received_ns,'PROGRESS_TIMER_ORDER')
        if stage=='marker-flush-returned':
            require(t['marker_write_about_to_start_ns']<=t['marker_write_ns']<=t['marker_flush_return_ns']<=received_ns,'PROGRESS_FLUSH_ORDER')
        require(identity in self.progress or len(self.progress)<self.expected,'EXCESS_PROGRESS_IDENTITIES')
        phases=self.progress.setdefault(identity,{})
        if stage in phases:require(phases[stage]['payload']==packet,'CONFLICTING_PROGRESS')
        else:
            phases[stage]={'payload':packet,'parent_received_ns':received_ns,'endpoint':address}
            self.note('child-'+stage,identity=identity,received_ns=received_ns)

    def __call__(self):
        self.probes+=1
        for _ in range(8):
            try:raw,address=self.socket.recvfrom(8193)
            except BlockingIOError:break
            self.datagrams+=1;received_ns=time.monotonic_ns()
            if address[0]!='127.0.0.1' or len(raw)>8192:
                self.reject('PACKET_OR_ORIGIN_LIMIT');continue
            try:
                packet=json.loads(raw)
                if packet.get('kind')=='progress':
                    self.record_progress(packet,address,received_ns);continue
                row=packet['row'];identity=row['identity'];t=packet['timeline']
                require(packet['family']==self.family==row['family'],'FAMILY_NONCE_MISMATCH')
                require(packet['start_line']=='LIFECYCLE_FIXTURE_START '+json.dumps(row,sort_keys=True),'START_MARKER_MISMATCH')
                require(packet['partial_line']=='LIFECYCLE_PARTIAL_OUTPUT '+identity,'PARTIAL_MARKER_MISMATCH')
                times=[t[k] for k in ('startup_ns','timer_armed_ns','marker_write_ns','marker_flush_return_ns','notification_ns')]
                require(all(isinstance(x,int) for x in times) and times==sorted(times) and times[-1]<=received_ns,'CHILD_STARTUP_ORDER')
                if identity in self.packets:
                    require(self.packets[identity]['payload']==packet and self.addresses[identity]==address,'CONFLICTING_NOTIFICATION_RETRY')
                    self.packets[identity]['retries']+=1;continue
                require(len(self.packets)<self.expected,'EXCESS_FIXTURE_NOTIFICATIONS')
                self.packets[identity]={'payload':packet,'first_received_ns':received_ns,'retries':0,
                                        'packet_sha256':hashlib.sha256(raw).hexdigest()}
                self.addresses[identity]=address
                self.note('notification-received',identity=identity,pid=row['pid'],received_ns=received_ns)
            except (ValueError,KeyError,TypeError) as exc:self.reject(str(exc))
        if self.invalid:return None
        if len(self.packets)!=self.expected:
            self.verdict='WAITING_FOR_NOTIFICATION' if not self.packets else 'WAITING_FOR_DESCENDANTS'
            return None
        rows=sorted((v['payload']['row'] for v in self.packets.values()),key=lambda r:r['role'].count('.child'))
        if len({(r['pid'],r['creation_time_100ns']) for r in rows})!=self.expected:
            self.reject('DUPLICATE_KERNEL_IDENTITY');return None
        if rows[0]['identity']!=self.family or [r['role'] for r in rows]!=[rows[0]['role']+'.child'*i for i in range(self.expected)]:
            self.reject('FIXTURE_ROOT_OR_DESCENDANT_ROLE_MISMATCH');return None
        observations=[]
        for row in rows:
            observed=process_identity(row['pid'])
            if not (observed.get('present') is True and observed.get('active') is True and
                    observed.get('creation_time_100ns')==row['creation_time_100ns']):
                self.reject('KERNEL_IDENTITY_NOT_LIVE_OR_CHANGED',identity=row['identity'],observed=observed);return None
            observations.append(observed)
        self.verdict='KERNEL_IDENTITIES_VERIFIED_PENDING_JOB_VALIDATION'
        self.note('kernel-identities-verified',count=len(rows))
        return {'family':self.family,'identities':rows,'markers_verified':True,
                'marker_verification_scope':'Exact IPC logical lines sent after flush; final raw log reconciliation mandatory',
                'kernel_identities_verified':True,'kernel_observations':observations,
                'expected_processes':self.expected,'transport':'per-launch loopback UDP with finite retry/ACK',
                'notifications':list(self.packets.values())}
    def accepted(self):
        # No USB I/O or blocking call may precede ACK delivery.
        for identity,address in self.addresses.items():
            packet=json.dumps({'accepted':identity,'family':self.family}).encode('utf-8')
            send_started_ns=time.monotonic_ns()
            try:count=self.socket.sendto(packet,address)
            except OSError as exc:
                self.reject('ACK_SEND_FAILED',error=repr(exc));raise
            require(count==len(packet),'ACK_SEND_INCOMPLETE')
            self.note('ack-sent',identity=identity,send_started_ns=send_started_ns,send_returned_ns=time.monotonic_ns())
        self.verdict='ACK_SENT_AFTER_OWNED_JOB_ACCEPTANCE'
    def drain_accepted(self):
        # A bounded retry pump for lost ACKs. It never accepts new identities,
        # re-arms the injection or changes the invocation deadline.
        for _ in range(8):
            try:raw,address=self.socket.recvfrom(8193)
            except BlockingIOError:break
            self.datagrams+=1
            packet=json.loads(raw)
            if packet.get('kind')=='progress':
                self.record_progress(packet,address,time.monotonic_ns());continue
            if packet.get('kind')=='ack-consumed':
                identity=packet['identity']
                require(len(raw)<=8192 and packet.get('family')==self.family and identity in self.packets and self.addresses[identity]==address,'UNVALIDATED_ACK_CONSUMPTION')
                require(isinstance(packet['received_ns'],int) and packet['received_ns']<=time.monotonic_ns(),'ACK_CONSUMPTION_TIMESTAMP')
                if identity not in self.ack_consumed:
                    self.ack_consumed[identity]=dict(packet,parent_received_ns=time.monotonic_ns())
                    self.note('ack-consumption-received',identity=identity)
                else:require(self.ack_consumed[identity]['received_ns']==packet['received_ns'],'CONFLICTING_ACK_CONSUMPTION')
                continue
            identity=packet['row']['identity']
            require(len(raw)<=8192 and identity in self.packets and
                    self.packets[identity]['payload']==packet and self.addresses[identity]==address,
                    'UNVALIDATED_POST_ACCEPT_NOTIFICATION')
            self.packets[identity]['retries']+=1
            ack=json.dumps({'accepted':identity,'family':self.family}).encode('utf-8')
            began=time.monotonic_ns();count=self.socket.sendto(ack,address)
            require(count==len(ack),'RETRY_ACK_SEND_INCOMPLETE')
            self.note('ack-retransmitted',identity=identity,send_started_ns=began,send_returned_ns=time.monotonic_ns())

    def snapshot(self):
        return {'transport':'loopback UDP','endpoint':self.endpoint,'family':self.family,
                'expected_processes':self.expected,'probe_count':self.probes,'datagram_count':self.datagrams,
                'ready_notification_count':len(self.packets),'startup_progress':self.progress,
                'verdict':self.verdict,'events':list(self.events),'dropped_events':self.dropped_events,
                'notifications':list(self.packets.values()),'ack_consumed':list(self.ack_consumed.values()),'closed':self.closed,
                'repeated_usb_log_reads':0}
    def close(self):
        self.socket.close();self.closed=True


def confirm_expired(rows):
    """Never terminate anything; bounded wait for owned finite identities only."""
    deadline = max([r['expires_unix'] for r in rows] + [time.time()]) + 2.0
    observations = []
    while True:
        observations = []
        for row in rows:
            current = process_identity(row['pid'])
            same = (current.get('creation_time_100ns') == row['creation_time_100ns'])
            complete = current.get('present') is False or (current.get('present') is True
                       and (not same or not current.get('active', True)))
            observations.append({'fixture': row, 'observed': current, 'complete': complete})
        if all(x['complete'] for x in observations) or time.time() >= deadline:
            return observations
        time.sleep(0.05)


def expected_fault_predicate(outer, run_id, repo):
    """Synthetic record qualification calls the actual production predicate."""
    from run_alu_uvm import DO, mutation_receipt, validate_fault
    inv = json.loads((repo / 'verification/alu_uvm/inventory.json').read_bytes())
    entry = next(x for x in inv['required_substeps'] if x['name'] == 'fault-result')
    inputs = {'synthetic-input': 'fixture-digest'}
    lock = {'observed_revision': 'a' * 40, 'execution_files_sha256': {'rtl/design.sv': 'b' * 64},
            'clean_after_execution': True}
    build = {'receipt_sha256': 'c' * 64, 'modelsim_ini_sha256': 'e' * 64}
    parent = {'source_revision': 'd' * 40, 'input_sha256': inputs, 'source_lock': lock}
    argv = ['vsim.exe', '-ini', 'fixture/modelsim.ini', 'work.alu_uvm_top',
            '+RUN_ID=' + run_id, '+CASE=smoke', '+FAULT=result', '-do', DO]
    native = {'exit_code': 0, 'timed_out': False, 'command': argv,
              'process_tree_complete': True, 'infrastructure_failure': False}
    log = (f'# ALU_RUN_ID {run_id}\n# UVM_FATAL file @ 1: [ALU_RESULT_MISMATCH] wrong\n'
           '# UVM_FATAL : 1\n')
    result = {'name': entry['name'], 'status': 'FAIL', 'reason': 'UVM_FATAL',
              'commands': [native], 'expected_command': argv,
              'mutation': mutation_receipt(entry, inputs, lock, build),
              'library_before_sha256': {'file': 'h'}, 'library_after_sha256': {'file': 'h'},
              'modelsim_ini_sha256': 'e' * 64}
    child = {'run_id': run_id, 'aggregate_exit_code': 1, 'raw_fault': True,
             'milestone_pass': False, 'source_revision': parent['source_revision'],
             'input_sha256': inputs, 'required_selected': [entry['name']],
             'environment_inputs_unchanged': True, 'source_lock': lock,
             'builds': {'uvm': build}, 'suites': [result]}
    receipt = dict(outer, child_run_id=run_id, expected_library_sha256={'file': 'h'})
    accepted = validate_fault(entry, receipt, child, log, parent, build)
    require(accepted['status'] == 'PASS', 'EXPECTED_FAULT_PREDICATE_REJECTED')
    return {'status': accepted['status'], 'reason': accepted['reason'],
            'scope': 'synthetic HDL records; real finite exit-1 process receipt; no HDL executed'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--select', nargs='+', choices=EXPECTED_FIXTURES,
                        help='Run only named finite controls, in inventory order')
    parser.add_argument('--test-failure-after-success', action='store_true',
                        help=argparse.SUPPRESS)
    args = parser.parse_args()
    requested = args.select or list(EXPECTED_FIXTURES)
    require(len(requested) == len(set(requested)), 'DUPLICATE_SELECTED_FIXTURE')
    if 'suppress-later-launch' in requested:
        require('timeout-owned-descendants' in requested,
                'SELECT_REQUIRES_TIMEOUT_CONTROL_FOR_SUPPRESSION')
    selected = [name for name in EXPECTED_FIXTURES if name in requested]
    require(not args.test_failure_after_success or selected == ['success', 'intentional-nonzero'],
            'TEST_FAILURE_SELECTION_MUST_BE_TWO_KNOWN_CASES')
    require(os.name == 'nt', 'WINDOWS_REQUIRED')
    require(not args.output.exists(), 'FRESH_OUTPUT_REQUIRED')
    args.output.mkdir(parents=True)
    from process_lifecycle import run
    from run_alu_uvm import (InfrastructureBlocked, InfrastructureGate,
                            library_hashes, require_usable_library)
    import advanced_sim
    repo = Path(__file__).resolve().parents[1]
    start = time.monotonic()
    cases = [{'name': name, 'status': 'NOT RUN', 'passed': False,
              'executed': False, 'execution_state': 'PLANNED',
              'diagnostic': 'NOT_STARTED', 'elapsed_seconds': 0.0} for name in selected]
    all_rows = []
    unsafe_to_continue = False
    reporting_writes = []
    process_observation_timings = []
    process_observation_errors = []
    result = {'scope': 'finite Windows process lifecycle and synthetic production predicates; no HDL',
              'run_id': uuid.uuid4().hex, 'started_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'expected_fixtures': list(EXPECTED_FIXTURES), 'required_selected': selected,
              'complete_inventory_requested': selected == list(EXPECTED_FIXTURES),
              'cases': cases,
              'status': 'FAIL', 'exit_code': 1,
              'report_complete': False,
              'test_failure_after_success': args.test_failure_after_success,
              'input_sha256': {str(p.relative_to(repo)): sha(p) for p in
                  [Path(__file__).resolve(), repo/'scripts/process_lifecycle.py',
                   repo/'scripts/advanced_sim.py', repo/'scripts/run_alu_uvm.py']}}
    timeout_receipt = None

    def record_write(path, value, phase):
        row = write_json(path, value)
        row.update(path=str(path.relative_to(args.output)), phase=phase,
                   finished_seconds=time.monotonic()-start)
        reporting_writes.append(row)
        return row

    def checkpoint(phase):
        compact = {'scope': 'Compact qualification progress; raw receipts remain in executed case files',
                   'run_id': result['run_id'], 'required_selected': selected,
                   'expected_fixtures': list(EXPECTED_FIXTURES),
                   'status': result['status'], 'exit_code': result['exit_code'],
                   'report_complete': result['report_complete'], 'phase': phase,
                   'updated_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   'cases': [{key: row[key] for key in ('name', 'status', 'passed', 'executed',
                              'execution_state', 'diagnostic', 'elapsed_seconds') if key in row}
                             for row in cases]}
        record_write(args.output/'progress.json', compact, 'progress:'+phase)

    def observe(rows, phase):
        nonlocal unsafe_to_continue
        begun = time.monotonic()
        try:
            return confirm_expired(rows)
        except Exception as exc:
            unsafe_to_continue = True
            process_observation_errors.append({'phase': phase, 'diagnostic': type(exc).__name__+': '+str(exc)})
            return []
        finally:
            process_observation_timings.append({'phase': phase, 'identity_count': len(rows),
                                               'seconds': time.monotonic()-begun})

    def suppress_remaining(index):
        for row in cases[index+1:]:
            row.update(status='NOT RUN', passed=False, executed=False, execution_state='SUPPRESSED',
                       diagnostic='PRIOR_QUALIFICATION_FAILURE_OR_PROCESS_STATE_UNRESOLVED',
                       elapsed_seconds=0.0)

    checkpoint('inventory-planned')

    def remember(rows):
        for row in rows:
            previous = next((x for x in all_rows if x['identity']==row['identity']), None)
            if previous is not None:
                require(previous['pid']==row['pid'] and
                        previous['creation_time_100ns']==row['creation_time_100ns'],
                        'FIXTURE_IDENTITY_REUSED_BY_DIFFERENT_PROCESS')
            else:
                all_rows.append(row)

    def launch(folder, mode='normal', *, hold=0.1, code=0, timeout=3.0,
               depth=0, child_hold=0.1, drain_timeout=2.0, injection=None,
               receipt_delay=None, pre_resume_delay=None, ready_processes=None,
               ready_trigger=None, remove_cleanup_deadline=False, label='command',notification_mode='normal'):
        nonlocal unsafe_to_continue
        identity = uuid.uuid4().hex
        payload = {'identity': identity, 'family': identity, 'role': label, 'mode': mode,
                   'expires_unix': time.time() + 12.0, 'hold': hold, 'exit': code,
                   'depth': depth, 'child_hold': child_hold}
        cmd = [sys.executable, '-B', str(Path(__file__).resolve()), '--fixture', json.dumps(payload)]
        options = dict(cleanup_timeout=1.0, drain_timeout=drain_timeout, _test_cleanup=injection)
        log = folder/(label+'.log')
        channel=None
        if ready_processes is not None:
            channel=ReadinessHandshake(identity,ready_processes)
            payload.update(readiness_endpoint=channel.endpoint,notification_mode=notification_mode)
            cmd[-1]=json.dumps(payload)
            options.update(_test_readiness=channel,_test_setup_timeout=timeout,
                           _test_trigger_after_ready=ready_trigger,_test_ready_action=channel.accepted)
        if receipt_delay is not None:
            options['_test_receipt_delay'] = receipt_delay
        if pre_resume_delay is not None:
            options['_test_pre_resume_receipt_delay'] = pre_resume_delay
        if remove_cleanup_deadline:
            options.update(_test_remove_cleanup_deadline=True, _test_cleanup_failsafe=2.0)
        try:
            receipt, text = run(cmd, folder, timeout, log, **options)
        except Exception:
            # A helper that escapes before its receipt cannot prove ownership
            # completion. Preserve any durable log and suppress later fixtures.
            unsafe_to_continue = True
            if (folder/(label+'.log')).is_file():
                remember(identities((folder/(label+'.log')).read_text(errors='replace')))
            raise
        finally:
            if channel:channel.close()
        rows = identities(text)
        # Preserve actual phase/receipt information even if a following strict
        # qualification check fails (for example, setup never reaches READY).
        item.setdefault('launch_attempts', []).append({'receipt': receipt,
                                                      'identities': rows})
        # Verify completion before any validation exception can start the next
        # fixture. The root receipt remains useful if startup output is absent.
        process = receipt.get('process') or {}
        observed_rows = rows or [{**payload, 'pid': process.get('pid', 0),
                                 'creation_time_100ns': process.get('creation_time_100ns')}]
        if not all(r.get('pid') and r.get('creation_time_100ns') for r in observed_rows):
            unsafe_to_continue = True
            raise ValueError('FIXTURE_PROCESS_IDENTITY_UNKNOWN')
        remember(observed_rows)
        observations = observe(observed_rows, 'launch:'+item['name'])
        complete = len(observations) == len(observed_rows) and all(x['complete'] for x in observations)
        unsafe_to_continue = not complete
        require(complete, 'FINITE_FIXTURE_STILL_RUNNING_OR_UNKNOWN')
        require(rows and rows[0]['identity'] == identity, 'MISSING_FIXTURE_START')
        require(all(r['family'] == identity and r['creation_time_100ns'] for r in rows),
                'FIXTURE_OWNERSHIP_METADATA')
        require(all(text.splitlines().count('LIFECYCLE_PARTIAL_OUTPUT ' + r['identity']) == 1
                    for r in rows), 'PARTIAL_OUTPUT_LOST')
        require(sha(folder/(label+'.log')) == receipt['sha256'], 'DURABLE_LOG_HASH')
        require((folder/receipt['receipt']).is_file(), 'DURABLE_RECEIPT_MISSING')
        saved = json.loads((folder/receipt['receipt']).read_bytes())
        require(saved['command'] == receipt['command'] and saved['exit_code'] == receipt['exit_code'],
                'DURABLE_RECEIPT_DIFFERS')
        require(saved.get('persistence_state')=='ACK_PENDING' and
                receipt.get('receipt_sha256')==sha(folder/receipt['receipt']),
                'PERSISTENCE_ACK_HASH_LINK_MISSING')
        require(receipt.get('persistence_complete') is True,
                'FINAL_RECEIPT_PERSISTENCE_NOT_CONFIRMED')
        return {'receipt': receipt, 'identities': rows, 'final_process_observations': observations,
                'text': text, 'configured_budgets': {
                    'invocation_seconds': timeout, 'cleanup_seconds': 1.0,
                    'drain_seconds': drain_timeout,
                    'setup_absolute_invocation_seconds': timeout if ready_processes is not None else None,
                    'scheduling_tolerance_seconds': SCHEDULING_TOLERANCE_SECONDS,
                    'independent_self_expiry_seconds': 12.0},
                'readiness_expected_processes': ready_processes}

    def healthy(row, code):
        c = row['receipt']
        require(c['exit_code'] == code and not c['timed_out'], 'NATIVE_EXIT_OR_TIMEOUT')
        require(c['process_tree_complete'] and not c['infrastructure_failure'], 'PROCESS_STATE_UNRESOLVED')

    def ready(item, expected_count):
        c = item['receipt']
        r = c.get('readiness')
        require(r is not None,'FIXTURE_READINESS_NOT_ESTABLISHED')
        resumes = [x['seconds'] for x in c['events'] if x['event'] == 'resumed']
        require(len(resumes) == 1 and r.get('job_members_verified') is True,
                'FIXTURE_RESUME_OR_JOB_MEMBERSHIP_UNPROVEN')
        details = r['details']
        require(details.get('markers_verified') is True and
                details.get('kernel_identities_verified') is True,
                'FIXTURE_READY_WITHOUT_PUBLIC_MARKERS_AND_IDENTITY')
        require(len(details['identities']) == len(item['identities']) == expected_count,
                'FIXTURE_READY_PROCESS_COUNT')
        known = {(x['identity'], x['pid'], x['creation_time_100ns']) for x in item['identities']}
        require(known == {(x['identity'], x['pid'], x['creation_time_100ns'])
                          for x in details['identities']}, 'READY_IDENTITY_DIFFERS_FROM_CAPTURE')
        require(resumes[0] <= r['ready_seconds'] <= r['action_armed_seconds'],
                'INJECTION_ARMED_BEFORE_READINESS')
        require(r['ready_seconds'] < c['timeout_seconds'], 'READY_RESETS_INVOCATION_DEADLINE')
        origin=c['invocation_monotonic_origin_seconds']
        accepted_ns=int((origin+r['ready_seconds'])*1e9)
        trace=c['readiness_observation']
        require(trace['repeated_usb_log_reads']==0 and trace['verdict']=='ACK_SENT_AFTER_OWNED_JOB_ACCEPTANCE',
                'READINESS_HANDSHAKE_ACK_UNCONFIRMED')
        final_lines=item['text'].splitlines()
        ack_rows=trace['ack_consumed']
        require(len(ack_rows)==expected_count,'ACK_CONSUMPTION_NOTIFICATION_COUNT')
        for note in details['notifications']:
            payload=note['payload'];identity=payload['row']['identity']
            require(final_lines.count(payload['start_line'])==1 and final_lines.count(payload['partial_line'])==1,
                    'IPC_MARKERS_DIFFER_FROM_FINAL_RAW_LOG')
            require(payload['timeline']['notification_ns']<=note['first_received_ns']<=accepted_ns,
                    'NOTIFICATION_NOT_BEFORE_READY')
            ack=next((a for a in ack_rows if a['identity']==identity),None)
            sent=next((e['send_started_ns'] for e in trace['events'] if e['event']=='ack-sent' and e['identity']==identity),None)
            require(ack is not None and sent is not None and accepted_ns<=sent<=ack['received_ns']<=ack['parent_received_ns'],
                    'ACK_TIMELINE_INVALID')

        item['readiness_timeline'] = {'resumed_seconds': resumes[0],
                                     'ready_seconds': r['ready_seconds'],
                                     'action_armed_seconds': r['action_armed_seconds'],
                                     'invocation_deadline_seconds': c['timeout_seconds']}
        return r

    def failed_cleanup(item, kind, removed=False):
        from process_lifecycle import command_infrastructure_failed
        c=item['receipt'];ready(item,1)
        require(command_infrastructure_failed(c) and not c['cleanup_complete'], 'FAILED_CLEANUP_FALSELY_PASSED')
        require(len(c['cleanup_attempts'])==1, 'CLEANUP_ATTEMPT_COUNT')
        a=c['cleanup_attempts'][0];r=c['readiness']
        require(r['action_armed_seconds'] <= a['started_seconds'], 'CLEANUP_BEFORE_READY')
        require(a['injection_armed'] and not a['native_termination_invoked'] and not a['success'],
                'TEST_STUB_MUST_NOT_CLAIM_NATIVE_TERMINATION')
        f=a['fallback']
        require(f['success'] and a['started_seconds'] <= f['started_seconds'] <= f['finished_seconds'],
                'FALLBACK_ORDER_OR_API_FAILURE')
        require(f['known_member_exit_observations'] and
                all(x['exit_observed'] for x in f['known_member_exit_observations']),
                'FALLBACK_KNOWN_IDENTITIES_NOT_EXITED')
        end=datetime.datetime.fromisoformat(c['started_utc']).timestamp()+f['finished_seconds']
        require(end < min(x['expires_unix'] for x in item['identities']), 'SELF_EXPIRY_NOT_CLEANUP_PROOF')
        gate=InfrastructureGate();gate.observe(c);blocked=False
        try:gate.check()
        except InfrastructureBlocked:blocked=True
        require(blocked,'FAILED_CLEANUP_DID_NOT_BLOCK_NEXT_LAUNCH')
        item['subsequent_launch_blocked']=blocked
        if kind=='terminate_error':
            require('injected terminate_error' in a['error'], 'INTENDED_TERMINATION_ERROR_MISSING')
        else:
            require(a['loop_observations']>1, 'COMMON_CLEANUP_LOOP_NOT_EXERCISED')
            elapsed=(a.get('deadline_observed_seconds',f['started_seconds'])-a['started_seconds'])
            within=elapsed <= c['cleanup_timeout_seconds']+SCHEDULING_TOLERANCE_SECONDS
            item['independent_timing_assertion']={'observed_seconds':elapsed,
                'cleanup_bound_seconds':c['cleanup_timeout_seconds'],
                'scheduling_tolerance_seconds':SCHEDULING_TOLERANCE_SECONDS,'passed':within}
            if removed:
                require('INDEPENDENT_FAILSAFE_FIRED_WITHOUT_CLEANUP_DEADLINE' in a['error'], 'MUTANT_WRONG_DIAGNOSTIC')
                require('deadline_observed_seconds' not in a and not within, 'REMOVED_DEADLINE_NOT_REJECTED')
                x=a['external_failsafe']
                require(x['thread_complete'] and x['native_termination_invoked'] and x['native_api_success'],
                        'EXTERNAL_FAILSAFE_UNCONFIRMED')
                item['expected_timing_rejection']='CLEANUP_LOOP_EXCEEDED_BOUND'
            else:
                require('CLEANUP_DEADLINE_EXCEEDED: owned tree remains active' in a['error'], 'ACTUAL_DEADLINE_DIAGNOSTIC_MISSING')
                require(c['cleanup_timeout_seconds'] <= elapsed and within, 'CLEANUP_LOOP_EXCEEDED_BOUND')
                require(a['deadline_observed_seconds'] <= f['started_seconds'], 'FALLBACK_PRECEDED_DEADLINE')

    def delayed_writer(item, before_resume=False):
        c=item['receipt'];require_native_completion(c);r=ready(item,1);w=c['watchdog']
        item['native_completion_proof'] = native_completion_proof(c)
        begin=c['test_receipt_delay_started_seconds'];end=c['test_receipt_delay_finished_seconds']
        resume=item['readiness_timeline']['resumed_seconds']
        if before_resume:
            require(begin<=resume<r['ready_seconds']<end,'PRE_RESUME_PAUSE_DID_NOT_OVERLAP_STARTUP')
            require(c.get('test_late_resume_accepted') is False and any(x['event']=='resume-refused-terminal-or-expired' for x in c['events']),
                    'TERMINAL_TRANSITION_DID_NOT_REFUSE_LATE_RESUME')
        else:require(r['ready_seconds']<=begin,'WRITER_DELAY_BEFORE_READINESS')
        require(begin < w['timeout_observed_seconds'] <= w['process_tree_complete_seconds'] < end,
                'PERSISTENCE_BLOCKED_NATIVE_DEADLINE')
        require(w['timeout_observed_seconds']>=c['timeout_seconds'] and
                w['timeout_observed_seconds']<=c['timeout_seconds']+SCHEDULING_TOLERANCE_SECONDS,
                'INVOCATION_DEADLINE_RESET_OR_EXCESSIVE_LATENESS')
        require(c['timed_out'] and c['exit_code']==1 and c['native_exit_observed'] and
                c['cleanup_complete'] and c['process_tree_complete'] and c['persistence_complete'],
                'DELAYED_WRITER_COMPLETION_MISSING')
        require(w['thread_complete'] and c['persistence']['completed_seconds']>=end,
                'DURABLE_ACK_BEFORE_WRITER_FINISHED')
        end_utc=datetime.datetime.fromisoformat(c['started_utc']).timestamp()+w['process_tree_complete_seconds']
        require(end_utc<item['identities'][0]['expires_unix'],'SELF_EXPIRY_NOT_WATCHDOG_PROOF')
        item['persistence_timeline']={'delay_begin':begin,'resume':resume,'ready':r['ready_seconds'],
             'timeout':w['timeout_observed_seconds'],'owned_tree_complete':w['process_tree_complete_seconds'],
             'delay_end':end,'durable_ack':c['persistence']['completed_seconds']}

    def persistence_case(folder, name):
        nonlocal unsafe_to_continue
        mode={'persistence-fast-final':'fast','persistence-busy-final':'busy',
              'persistence-expiry-late':'expiry','persistence-late-after-return':'after-return'}[name]
        control=PersistenceControl(mode)
        log=folder/'command.log'
        budget=1.0 if mode in ('expiry','after-return') else 15.0
        item['scope']='Real bounded git command; production writer and durability calls; finite explicitly test-only writer gate'
        item['configured_budgets']={'invocation_seconds':30.0,'persistence_seconds':budget,
                                   'production_persistence_default_seconds':15.0,'test_gate_seconds':5.0}
        try:
            c,text=run(['git','--no-optional-locks','-C',str(repo),'rev-parse','HEAD'],
                       repo,30.0,log,persistence_timeout=budget,_test_persistence=control)
            item['receipt']=c
            if mode=='after-return':
                returned_failed_bytes=canonical(c)
                item['returned_failure_observation']=dict(
                    returned_seconds=time.monotonic()-control.writer.started,
                    writer_alive=control.writer.thread.is_alive(),
                    record_sha256=hashlib.sha256(returned_failed_bytes).hexdigest(),
                    persistence_complete=c['persistence_complete'],
                    pending_operation=c['persistence_diagnostics']['pending_operation'])
        finally:
            writer_complete=control.finish()
            item['persistence_control']=control.snapshot()
            if not writer_complete:unsafe_to_continue=True
        require(writer_complete,'PERSISTENCE_WRITER_REMAINS_ACTIVE')
        process=c.get('process') or {}
        require(process.get('pid') and process.get('creation_time_100ns'),'PERSISTENCE_COMMAND_IDENTITY_UNKNOWN')
        members={(process['pid'],process['creation_time_100ns']):process}
        for member in c.get('observed_job_members',[]):
            members[(member['pid'],member['creation_time_100ns'])]=member
        rows=[{'identity':c['run_id']+':'+str(pid),'family':c['run_id'],'role':'persistence-git',
               'pid':pid,'creation_time_100ns':creation,'expires_unix':time.time()}
              for pid,creation in members]
        remember(rows);observations=observe(rows, 'persistence:'+name)
        item.update(identities=rows,final_process_observations=observations,
                    writer_thread_complete_before_file_inspection=not control.writer.thread.is_alive())
        require(len(observations)==len(rows) and all(x['complete'] for x in observations),'PERSISTENCE_COMMAND_PROCESS_REMAINS')
        require(c['exit_code']==0 and c['native_exit_observed'] and not c['timed_out'] and
                c['process_tree_complete'] and c['cleanup_complete'],'PERSISTENCE_NATIVE_COMMAND_FAILED')
        require(control.writer.done.is_set() and not control.writer.thread.is_alive(),
                'PERSISTENCE_WRITER_THREAD_EXIT_UNCONFIRMED')
        state=control.snapshot();writer=control.writer
        if mode in ('expiry','after-return'):
            require(state.get('held_operation')=='receipt-readback' and state.get('held_final') is True,
                    'EXPECTED_READBACK_STAGE_NOT_ENTERED')
            require(state.get('wait_returned_signalled') is False,'TEST_ACK_DEADLINE_DID_NOT_EXPIRE')
            at_wait=state['at_wait_return']
            require(at_wait.get('pending_operation',{}).get('operation')=='receipt-readback' and
                    not at_wait['done_event_set'] and at_wait['writer_alive'],
                    'TEST_EXPIRY_NOT_AT_HELD_READBACK')
            wait=c['persistence_diagnostics']['caller_wait']
            held=next(e['monotonic_seconds']-writer.started for e in state['events'] if e['event']=='operation-held')
            require(held<wait['deadline_seconds']<=wait['returned_seconds'] and
                    wait['wait_returned_signalled'] is False,'EXPECTED_READBACK_NOT_HELD_BEFORE_ACK_DEADLINE')
            # This predicate precedes any new successful-ACK invariants: the
            # old wait-result-ignoring caller is rejected for this exact reason.
            require(c.get('persistence_complete') is False and c.get('infrastructure_failure') is True and
                    c.get('reason')=='PERSISTENCE_UNCONFIRMED','EXPIRED_PERSISTENCE_FALSELY_ACCEPTED')
            original=canonical(c);original_hash=hashlib.sha256(original).hexdigest()
            gate=InfrastructureGate();gate.observe(c);launches=0;blocked=False
            try:
                gate.check();launches+=1
            except InfrastructureBlocked:blocked=True
            require(blocked and launches==0,'ACK_TIMEOUT_DID_NOT_SUPPRESS_NEXT_COMMAND')
            late=writer.diagnostics()
            require(late['done_event_set'] and not late['writer_alive'] and
                    late['available_writer_state'].get('complete') is True,'LATE_WRITER_DID_NOT_COMPLETE')
            require(late['available_writer_state']['completed_seconds']>wait['deadline_seconds'],
                    'LATE_WRITER_COMPLETION_NOT_AFTER_EXPIRED_BUDGET')
            if mode=='after-return':
                returned=item['returned_failure_observation']
                require(returned['writer_alive'] and returned['persistence_complete'] is False and
                        returned['pending_operation']['operation']=='receipt-readback',
                        'FAILED_RESULT_DID_NOT_RETURN_WHILE_WRITER_PENDING')
                require(late['available_writer_state']['completed_seconds']>returned['returned_seconds'],
                        'LATE_WRITER_NOT_AFTER_HELPER_RETURN')
                require(canonical(c)==returned_failed_bytes,'RETURNED_FAILURE_MUTATED_BY_LATE_WRITER')
                item['returned_failure_preserved_after_late_completion']=True
            require(hashlib.sha256(canonical(state['at_wait_return'])).hexdigest()==state['at_wait_return_sha256'],
                    'WAIT_EXPIRY_OBSERVATION_MUTATED')
            frozen=c['persistence_wait_return_observation']
            require(not frozen['done_event_set'] and frozen['writer_alive'] and
                    frozen.get('pending_operation',{}).get('operation')=='receipt-readback',
                    'ORIGINAL_FAILED_WAIT_OBSERVATION_MUTATED')
            require(canonical(c)==original,'ORIGINAL_FAILED_RESULT_MUTATED')
            item.update(expected_infrastructure_failure=True,subsequent_launch_blocked=blocked,
                        actual_subsequent_launches=launches,original_failed_record_sha256=original_hash,
                        original_failed_record_unchanged=True,late_writer_observation=late)
        else:
            healthy({'receipt':c},0)
            require(c['persistence_complete'] is True and c['persistence']['writer_thread_complete'],
                    'SUCCESSFUL_PERSISTENCE_ACK_MISSING')
        # Files are inspected only after actual writer-thread exit, never after
        # merely observing the native Git process or its done-event.
        raw=log.read_bytes();receipt_path=folder/c['receipt']
        saved=json.loads(receipt_path.read_bytes())
        late_state=copy.deepcopy(writer.state)
        require(re.fullmatch(rb'[0-9a-f]{40}\r?\n',raw) is not None,'PERSISTENCE_GIT_RESULT_MISSING')
        require(saved['command']==c['command'] and saved['exit_code']==0 and
                saved['run_id']==c['run_id'] and saved['persistence_state']=='ACK_PENDING',
                'PERSISTENCE_FINAL_RECEIPT_IDENTITY')
        require(saved['sha256']==hashlib.sha256(raw).hexdigest()==late_state['log_sha256'] and
                sha(receipt_path)==late_state['receipt_sha256'],'PERSISTENCE_FINAL_BYTE_HASHES')
        diag=writer.diagnostics();final_sequence=diag['final_submitted_sequence']
        require(final_sequence is not None and diag['last_done_sequence']==final_sequence and
                diag['pending_sequence'] is None and diag['in_flight_sequence'] is None,
                'FINAL_SNAPSHOT_NOT_FULLY_CONSUMED')
        events=diag['events']
        consumed=[e for e in events if e['event']=='consumed' and e.get('sequence')==final_sequence and e.get('final')]
        readbacks=[e for e in events if e['event']=='operation-return' and e.get('operation')=='receipt-readback' and e.get('sequence')==final_sequence]
        hashes=[e for e in events if e['event']=='operation-return' and e.get('operation')=='receipt-hash' and e.get('sequence')==final_sequence]
        acknowledgements=[e for e in events if e['event']=='operation-return' and e.get('operation')=='ack-state-publication' and e.get('sequence')==final_sequence]
        require(len(consumed)==len(readbacks)==len(hashes)==len(acknowledgements)==1,
                'FINAL_SEQUENCE_ACK_TRACE_MISSING')
        require(consumed[0]['seconds']<=readbacks[0]['seconds']<=hashes[0]['seconds']<=
                late_state['completed_seconds']<=acknowledgements[0]['seconds'],
                'ACK_TIMESTAMP_PRECEDES_DURABLE_READBACK')
        if mode=='busy':
            require(state.get('held_operation')=='receipt-fsync' and state.get('held_final') is False and
                    state['held_sequence']<state['final_submitted_sequence']==final_sequence,
                    'FINAL_NOT_SUBMITTED_DURING_INTERIM_WRITE')
            require(state.get('premature_ack_at_final_submit') is False,'PREMATURE_FINAL_ACK')
            held=next(e['monotonic_seconds'] for e in state['events'] if e['event']=='operation-held')
            submitted=next(e['monotonic_seconds'] for e in state['events'] if e['event']=='snapshot-submitted' and e['final'])
            released=next(e['monotonic_seconds'] for e in state['events'] if e['event']=='operation-released')
            require(held<=submitted<=released,'INTERIM_BUSY_FINAL_SUBMIT_ORDER')
        if mode not in ('expiry','after-return'):
            require(c['sha256']==hashlib.sha256(raw).hexdigest() and c['receipt_sha256']==sha(receipt_path),
                    'CALLER_ACK_HASHES_DIFFER')
        item['stable_final_files']={'log_sha256':hashlib.sha256(raw).hexdigest(),
            'receipt_sha256':sha(receipt_path),'git_stdout_revision':raw.decode().strip(),
            'final_sequence':final_sequence,'writer_state':late_state,
            'scope':'Observed only after writer-thread exit; late hashes never upgrade an expired command result'}

    def qualify_failure_finalization(folder):
        nonlocal unsafe_to_continue
        child_output = folder/'child'
        identity = uuid.uuid4().hex
        expires = time.time()+35.0
        command = [sys.executable, '-B', str(Path(__file__).resolve()), '--output', str(child_output),
                   '--select', 'success', 'intentional-nonzero', '--test-failure-after-success']
        c, text = run(command, repo, 30.0, folder/'child.log', cleanup_timeout=1.0, drain_timeout=2.0)
        item.update(receipt=c, child_command=command,
                    scope='One bounded real qualifier child; precise private post-success fault; no following fixture launch')
        process = c.get('process') or {}
        require(process.get('pid') and process.get('creation_time_100ns'), 'FINALIZATION_CHILD_IDENTITY_UNKNOWN')
        wrapper = {'identity': identity, 'family': identity, 'role': 'failure-finalization-wrapper',
                   'pid': process['pid'], 'creation_time_100ns': process['creation_time_100ns'], 'expires_unix': expires}
        remember([wrapper])
        observations = observe([wrapper], 'failure-finalization-child')
        require(len(observations) == 1 and observations[0]['complete'], 'FINALIZATION_CHILD_STILL_ACTIVE')
        healthy({'receipt': c}, 1)
        require(c.get('cleanup_complete') is True and c.get('native_exit_observed') is True and
                c.get('persistence_complete') is True, 'FINALIZATION_CHILD_NOT_CONTAINED')
        require(sha(folder/'child.log') == c['sha256'] and
                sha(folder/c['receipt']) == c['receipt_sha256'], 'FINALIZATION_CHILD_CAPTURE_HASH')
        child = json.loads((child_output/'results.json').read_bytes())
        progress = json.loads((child_output/'progress.json').read_bytes())
        timing = json.loads((child_output/'finalization-timing.json').read_bytes())
        item.update(child_result=child, child_progress=progress, child_finalization_timing=timing)
        require(child.get('finished_utc') and child.get('report_complete') is True and
                child.get('status') == 'FAIL' and child.get('exit_code') == 1 and
                child.get('checks') == 2 and child.get('passed') == 0 and child.get('failures') == 2 and
                child.get('executed_checks') == 1 and child.get('failed_checks') == 1 and child.get('not_run_checks') == 1,
                'FAILURE_CHILD_NOT_FINALIZED_OR_WRONG_COUNTS')
        require(child.get('input_sha256') == result['input_sha256'] and
                child.get('required_selected') == ['success', 'intentional-nonzero'] and
                child.get('test_failure_after_success') is True and child.get('processes_complete') is True,
                'FAILURE_CHILD_SOURCE_OR_SELECTION')
        first, second = child['cases']
        require(first['name'] == 'success' and first['status'] == 'FAIL' and first['executed'] is True and
                first.get('diagnostic') == 'ValueError: TEST_INTENTIONAL_AFTER_SUCCESS_FAILURE' and
                first.get('test_intentional_failure_applied') is True and
                first['receipt']['exit_code'] == 0 and first['receipt']['process_tree_complete'] is True,
                'FAILURE_CHILD_UNRELATED_FAILURE')
        require(second['name'] == 'intentional-nonzero' and second['status'] == 'NOT RUN' and
                second['executed'] is False and second['execution_state'] == 'SUPPRESSED' and
                not second.get('launch_attempts') and not (child_output/'intentional-nonzero').exists(),
                'FAILURE_CHILD_LATER_LAUNCH_OR_UNACCOUNTED_CASE')
        require(progress.get('phase') == 'finalized' and progress.get('report_complete') is True and
                [x['status'] for x in progress['cases']] == ['FAIL', 'NOT RUN'] and
                timing.get('full_result_write_count') == 1 and timing.get('case_write_count') == 1 and
                timing.get('finished_utc'), 'FAILURE_CHILD_REPORTING_NOT_COMPLETE')
        require(re.findall(r'^(PROCESS_LIFECYCLE_QUALIFICATION_FAIL checks=2 failures=2)\s*$', text, re.M) ==
                ['PROCESS_LIFECYCLE_QUALIFICATION_FAIL checks=2 failures=2'], 'FAILURE_CHILD_MARKER')
        child_rows = [x['fixture'] for x in child['final_process_observations']]
        require(len(child_rows) == 1, 'FAILURE_CHILD_UNEXPECTED_FIXTURE_COUNT')
        remember(child_rows)
        item['child_artifact_sha256'] = {name: sha(child_output/name) for name in
                                        ('results.json', 'progress.json', 'finalization-timing.json')}

    for index, name in enumerate(selected):
        folder = args.output/name
        folder.mkdir()
        item = cases[index]
        item.update(status='FAIL', passed=False, executed=True, execution_state='RUNNING',
                    diagnostic='EXECUTION_NOT_COMPLETED')
        checkpoint('case-start:'+name)
        begun = time.monotonic()
        writes_before = sum(x['total_seconds'] for x in reporting_writes)
        observations_before = sum(x['seconds'] for x in process_observation_timings)
        try:
            if name in ('success', 'intentional-nonzero'):
                item.update(launch(folder, code=0 if name == 'success' else 7))
                healthy(item, 0 if name == 'success' else 7)
            elif name == 'timeout-owned-descendants':
                item.update(launch(folder, 'tree', hold=9, depth=2, timeout=3,
                                   ready_processes=3))
                c = item['receipt']
                ready(item, 3)
                require(len(item['identities']) == 3, 'CHILD_GRANDCHILD_NOT_EXERCISED')
                require(c['timed_out'] and c['infrastructure_failure'], 'TIMEOUT_NOT_RECORDED')
                require(c['process_tree_complete'] and c['cleanup_attempts'], 'OWNED_TREE_NOT_CLEANED')
                timeout_receipt = c
            elif name == 'delayed-receipt-watchdog':
                item.update(launch(folder, hold=9, timeout=1.5, receipt_delay=3.0,
                                   ready_processes=1))
                c = item['receipt']
                require_native_completion(c)
                item['native_completion_proof'] = native_completion_proof(c)
                ready(item, 1)
                w = c['watchdog']
                begin = c['test_receipt_delay_started_seconds']
                end = c['test_receipt_delay_finished_seconds']
                times = [w[k] for k in ['timeout_observed_seconds', 'terminate_api_started_seconds',
                         'terminate_api_returned_seconds', 'process_tree_complete_seconds', 'finished_seconds']]
                require(c['timed_out'] and c['infrastructure_failure'] and c['exit_code']==1
                        and c['native_exit_observed'] and c['process_tree_complete']
                        and c['cleanup_complete'], 'DELAYED_WRITER_EXIT_OR_COMPLETION')
                require(w['thread_complete'] and w['timed_out'] and w['native_exit_code']==1,
                        'WATCHDOG_COMPLETION_UNPROVEN')
                require(all(isinstance(v,(int,float)) for v in times) and times==sorted(times),
                        'WATCHDOG_TIMESTAMPS_INVALID')
                require(begin < times[0] <= times[3] < end and end-begin>=3.0,
                        'WATCHDOG_DID_NOT_FINISH_DURING_BLOCKED_WRITER')
                require(times[0] >= c['timeout_seconds'] and times[3]-times[1] <= 1.5,
                        'WATCHDOG_CLEANUP_BOUND')
                observed_end = datetime.datetime.fromisoformat(c['started_utc']).timestamp()+times[3]
                require(observed_end < item['identities'][0]['expires_unix'],
                        'FIXTURE_SELF_EXPIRY_CANNOT_PROVE_WATCHDOG')
                item.update(blocked_writer_seconds=end-begin,
                            watchdog_cleanup_seconds=times[3]-times[1],
                            termination_before_self_expiry=True,
                            scope='finite Python control: command watchdog runs independently of delayed receipt persistence; no simulator')
            elif name == 'parent-exit-finite-drain':
                item.update(launch(folder, 'parent', depth=1, child_hold=0.4, drain_timeout=2, ready_processes=2))
                ready(item,2)
                require(len(item['identities']) == 2, 'DESCENDANT_NOT_EXERCISED')
                healthy(item, 0)
            elif name == 'parent-exit-drain-timeout':
                item.update(launch(folder, 'parent', depth=1, child_hold=6, drain_timeout=0.6, ready_processes=2))
                c = item['receipt']
                ready(item,2)
                require(len(item['identities']) == 2, 'DESCENDANT_NOT_EXERCISED')
                require(c['exit_code'] == 0 and c['timed_out'] and c['infrastructure_failure'],
                        'PARENT_EXIT_MUST_NOT_HIDE_LIVE_DESCENDANT')
                require(c['process_tree_complete'], 'DESCENDANT_CLEANUP_UNCONFIRMED')
            elif name in ('cleanup-terminate-error', 'cleanup-deadline'):
                injection = 'terminate_error' if name.endswith('error') else 'cleanup_timeout'
                item['retained_invocation_bound'] = {
                    'seconds': 5.0,
                    'reason': 'Preserved previous command deadline unchanged. Readiness, not added time, now gates the intended injection; setup and command deadlines remain absolute from invocation.',
                    'scope': 'Finite Python cleanup-injection fixtures; production and simulator bounds unchanged',
                    'hold_seconds': 9, 'independent_self_expiry_seconds': 12,
                }
                item.update(launch(folder, hold=9, timeout=5.0, injection=injection,
                                   ready_processes=1))
                c = item['receipt']
                ready(item, 1)
                require(c['timed_out'] and c['infrastructure_failure'] and c['cleanup_attempts'],
                        'CLEANUP_FAILURE_NOT_PRESERVED')
                require(injection in json.dumps(c), 'TEST_INJECTION_NOT_LABELLED')
                require(not c['cleanup_complete'], 'FAILED_CLEANUP_FALSELY_PASSED')
                failed_cleanup(item,injection)
            elif name == 'missing-executable-unknown-exit':
                identity = uuid.uuid4().hex
                c, text = run([str(folder/(identity+'-nonexistent.exe'))], folder, 1,
                              folder/'missing.log')
                item.update(receipt=c, text=text, identity=identity)
                require(c['exit_code'] is None and c['infrastructure_failure'], 'UNOBSERVED_NATIVE_EXIT_FABRICATED')
                require((folder/c['receipt']).is_file() and sha(folder/'missing.log') == c['sha256'],
                        'SPAWN_FAILURE_EVIDENCE_MISSING')
            elif name == 'suppress-later-launch':
                require(timeout_receipt is not None, 'TIMEOUT_CONTROL_UNAVAILABLE')
                gate = InfrastructureGate()
                gate.observe(timeout_receipt)
                launches = 0
                blocked = False
                try:
                    gate.check()
                    launches += 1
                    item['unexpected_launch'] = launch(folder, label='should-not-launch')
                except InfrastructureBlocked:
                    blocked = True
                item.update(actual_later_launches=launches, blocked=blocked)
                require(blocked and launches == 0, 'LATER_LAUNCH_NOT_SUPPRESSED')
            elif name == 'expected-fault-continuation':
                child = launch(folder, code=1, label='expected-child')
                healthy(child, 1)
                item['child'] = child
                item['predicate'] = expected_fault_predicate(child['receipt'], uuid.uuid4().hex, repo)
                gate = InfrastructureGate()
                gate.observe(child['receipt'])
                gate.check()
                item['following'] = launch(folder, label='permitted-following')
                healthy(item['following'], 0)
            elif name in ('reject-library-lock', 'reject-library-optimizer-lock'):
                library = folder/'synthetic-library'
                library.mkdir()
                lock_name = '_lock' if name=='reject-library-lock' else '_opt__lock'
                (library/lock_name).write_text('Synthetic qualifier lock; not a simulator library\n', encoding='utf-8')
                before = library_hashes(library)
                rejected = False
                try:
                    require_usable_library(library)
                except InfrastructureBlocked as exc:
                    rejected = True
                    item['intended_diagnostic'] = str(exc)
                clear = folder/'separate-clear-control'
                clear.mkdir()
                require_usable_library(clear)
                item.update(rejected=rejected, clear_control_accepted=True,
                            byte_snapshot=before, snapshot_unchanged=before==library_hashes(library),
                            scope='synthetic directory only; no old work library or lock accessed')
                require(rejected and item['snapshot_unchanged'] and
                        'RESIDUAL_WORK_LIBRARY_LOCK' in item.get('intended_diagnostic', ''),
                        'CONTAMINATED_LIBRARY_ACCEPTED')
            elif name == 'legacy-cleanup-timeout-escape':
                original = inspect.getsource(advanced_sim.run)
                identity = uuid.uuid4().hex
                payload = {'identity': identity, 'family': identity, 'role': 'legacy-parent',
                           'mode': 'parent', 'expires_unix': time.time()+8, 'hold': 0,
                           'exit': 0, 'depth': 1, 'child_hold': 3.0}
                command = [sys.executable, '-B', str(Path(__file__).resolve()), '--fixture', json.dumps(payload)]
                process = None
                cleanup_calls = []
                communicate_calls = []

                class LegacyProxy:
                    def __init__(self, *a, **k):
                        nonlocal process
                        self.inner = subprocess.Popen(*a, **k)
                        process = self.inner
                        own = process_identity(process.pid)
                        remember([{**payload, 'pid': process.pid,
                                   'creation_time_100ns': own.get('creation_time_100ns')}])

                    def communicate(self, timeout):
                        effective = 0.2 if timeout == 15 else timeout
                        call = {'requested_timeout': timeout, 'effective_timeout': effective}
                        communicate_calls.append(call)
                        try:
                            returned = self.inner.communicate(timeout=effective)
                            call['outcome'] = 'returned'
                            return returned
                        except subprocess.TimeoutExpired:
                            call['outcome'] = 'TimeoutExpired'
                            raise

                    def __getattr__(self, attr):
                        return getattr(self.inner, attr)

                def injected_cleanup(command, **kwargs):
                    cleanup_calls.append({'command': command, 'native_execution': False,
                                          'injected_exit': 1, 'reason': 'finite qualification only'})
                    return subprocess.CompletedProcess(command, 1, b'', b'injected cleanup failure')

                facade = types.SimpleNamespace(Popen=LegacyProxy, run=injected_cleanup,
                          TimeoutExpired=subprocess.TimeoutExpired, PIPE=subprocess.PIPE,
                          STDOUT=subprocess.STDOUT, CREATE_NEW_PROCESS_GROUP=subprocess.CREATE_NEW_PROCESS_GROUP)
                namespace = dict(subprocess=facade, os=os, Path=Path, hashlib=hashlib)
                exec(compile(original, 'isolated-historical-advanced_sim.run', 'exec'), namespace)
                escaped = None
                try:
                    namespace['run'](command, folder, 0.5, folder/'old-helper.log')
                except subprocess.TimeoutExpired as exc:
                    escaped = {'type': type(exc).__name__, 'timeout': exc.timeout}
                    (folder/'escaped-partial-output.log').write_bytes(exc.output or b'')
                require(process is not None, 'LEGACY_FIXTURE_NOT_STARTED')
                data, _ = process.communicate(timeout=10)
                (folder/'collected-after-finite-expiry.log').write_bytes(data)
                rows = identities(data.decode('utf-8', errors='replace'))
                remember(rows)
                observations = observe(rows, 'legacy-control')
                item.update(escaped_exception=escaped, injected_cleanup=cleanup_calls,
                            communicate_calls=communicate_calls,
                            old_helper_log_created=(folder/'old-helper.log').exists(),
                            collected_native_exit=process.returncode, identities=rows,
                            final_process_observations=observations,
                            old_function_sha256=hashlib.sha256(original.encode()).hexdigest(),
                            old_module_sha256=sha(Path(advanced_sim.__file__)),
                            injection_scope='isolated function globals only; original 15-second cleanup wait scaled to 0.2 seconds; taskkill result injected as1',
                            scope='reproduces runner cleanup/receipt weakness, not the initial Questa optimizer stall')
                require(escaped and len(communicate_calls)==2 and
                        all(x['outcome']=='TimeoutExpired' for x in communicate_calls) and
                        cleanup_calls and not item['old_helper_log_created'],
                        'OLD_HELPER_WEAKNESS_NOT_REPRODUCED')
                require(len(rows) == len(observations) == 2 and all(x['complete'] for x in observations),
                        'LEGACY_FINITE_DESCENDANT_NOT_CONFIRMED_COMPLETE')
            elif name in ('focus-pre-resume-persistence','focus-ready-delayed-persistence'):
                before=name=='focus-pre-resume-persistence'
                item.update(launch(folder,hold=9,timeout=1.5,ready_processes=1,
                    pre_resume_delay=3.0 if before else None,receipt_delay=None if before else 3.0))
                delayed_writer(item,before)
            elif name in ('focus-ready-terminate-error','focus-ready-cleanup-deadline','focus-cleanup-deadline-removal'):
                kind='terminate_error' if name.endswith('terminate-error') else 'cleanup_timeout'
                removed=name=='focus-cleanup-deadline-removal'
                item.update(launch(folder,hold=9,timeout=3.0,ready_processes=1,
                    ready_trigger=0.2,injection=kind,remove_cleanup_deadline=removed))
                require(item['receipt']['reason']=='TEST_READY_TRIGGER','FOCUSED_CONTROL_SETUP_TIMED_OUT')
                failed_cleanup(item,kind,removed)
            elif name=='focus-missing-readiness':
                item.update(launch(folder,hold=9,timeout=1.5,ready_processes=1,
                                   ready_trigger=0.2,injection='cleanup_timeout',notification_mode='missing'))
                c=item['receipt'];trace=c['readiness_observation']
                identity=item['identities'][0]['identity']
                stages=trace['startup_progress'].get(identity,{})
                require(set(stages)=={'marker-write-about-to-start','marker-flush-returned'},'MISSING_CONTROL_STARTUP_PROGRESS')
                packet=stages['marker-flush-returned']['payload'];startup=packet['timeline']
                require(packet['row']==item['identities'][0] and packet['notification_mode']=='missing','MISSING_CONTROL_STARTUP_IDENTITY')
                ticks=[startup[k] for k in ['startup_ns','timer_armed_ns','marker_write_ns','marker_flush_return_ns']]
                require(ticks==sorted(ticks) and stages['marker-flush-returned']['parent_received_ns']/1e9-c['invocation_monotonic_origin_seconds']<c['timeout_seconds'],'MISSING_CONTROL_NOT_READY_BEFORE_DEADLINE')
                require(c.get('readiness') is None and c['reason']=='COMMAND_TIMEOUT',
                        'MISSING_NOTIFICATION_ACCEPTED_OR_WRONG_FAILURE')
                require(trace['verdict']=='WAITING_FOR_NOTIFICATION' and trace['ready_notification_count']==0 and trace['probe_count']>0,
                        'MISSING_NOTIFICATION_NOT_OBSERVED')
                require(c['timed_out'] and c['exit_code']==1 and c['native_exit_observed'] and
                        c['cleanup_complete'] and c['process_tree_complete'] and c['persistence_complete'],
                        'MISSING_NOTIFICATION_NOT_CONTAINED')
                a=c['cleanup_attempts'][0]
                require(not a['injection_armed'] and a['native_termination_invoked'] and a['success'],
                        'MISSING_READINESS_ARMED_INJECTION')
                require(c['watchdog']['process_tree_complete_seconds']<3.0,'MISSING_READY_CLEANUP_BOUND')
                gate=InfrastructureGate();gate.observe(c);blocked=False
                try:gate.check()
                except InfrastructureBlocked:blocked=True
                require(blocked,'MISSING_NOTIFICATION_WRAPPER_DID_NOT_REJECT')
                item.update(expected_infrastructure_failure=True,subsequent_launch_blocked=True,
                            scope='Notification deliberately omitted after timer/marker flush; actual child exit1 and gate rejection; no late-notification claim')
            elif name in PERSISTENCE_FIXTURES:
                persistence_case(folder,name)
            elif name == 'native-cleanup-reporting-guard':
                legal = {'native_exit_observed': True, 'cleanup_complete': True,
                         'process_tree_complete': True,
                         'watchdog': {'process_tree_complete_seconds': 0.5}}
                controls = [
                    ('job-empty-root-unobserved', dict(legal, native_exit_observed=False, watchdog={},
                                                     job_accounting={'active_processes': 0}), 'NATIVE_CLEANUP_UNCONFIRMED'),
                    ('cleanup-unconfirmed', dict(legal, cleanup_complete=False, watchdog={}), 'NATIVE_CLEANUP_UNCONFIRMED'),
                    ('completion-timestamp-missing', dict(legal, watchdog={}), 'NATIVE_COMPLETION_TIMESTAMP_MISSING'),
                ]
                item['guard_controls'] = []
                for control_name, control, expected_diagnostic in controls:
                    diagnostic = None
                    try: require_native_completion(control)
                    except ValueError as exc: diagnostic = str(exc)
                    require(diagnostic == expected_diagnostic, 'NATIVE_COMPLETION_GUARD_WRONG_DIAGNOSTIC')
                    item['guard_controls'].append({'name': control_name, 'diagnostic': diagnostic, 'expected': expected_diagnostic})
                require(require_native_completion(legal) == 0.5, 'LEGAL_NATIVE_COMPLETION_REJECTED')
                item.update(legal_control_passed=True, scope='Synthetic records exercise the production qualifier guard; no process launched')
            elif name == 'failure-finalization':
                qualify_failure_finalization(folder)
            else:raise ValueError('UNIMPLEMENTED_REQUIRED_FIXTURE: '+name)
            if args.test_failure_after_success and index == 0:
                item['test_intentional_failure_applied'] = True
                raise ValueError('TEST_INTENTIONAL_AFTER_SUCCESS_FAILURE')
            item.update(status='PASS', passed=True, execution_state='FINISHED')
            item.pop('diagnostic', None)
        except Exception as exc:
            unsafe_to_continue=True
            item.update(status='FAIL', execution_state='FINISHED', diagnostic=type(exc).__name__+': '+str(exc))
            suppress_remaining(index)
            # Account every later case before any potentially slow observation
            # or full receipt serialization. Do not iterate suppressed cases.
            checkpoint('failure-inventory-complete:'+name)
            # In particular, an old-helper demonstration still has only finite
            # synthetic children. Independently observe them before returning.
            observations = observe(all_rows, 'after-failure:'+name)
            if not all(x['complete'] for x in observations):
                unsafe_to_continue = True
            item['failure_process_observations'] = observations
        item.pop('text', None)
        item['elapsed_seconds'] = time.monotonic()-begun
        item['process_observation_seconds'] = sum(x['seconds'] for x in process_observation_timings)-observations_before
        item['reporting_seconds_during_case'] = sum(x['total_seconds'] for x in reporting_writes)-writes_before
        item['fixture_and_predicate_seconds'] = max(0.0, item['elapsed_seconds']-
            item['process_observation_seconds']-item['reporting_seconds_during_case'])
        record_write(folder/'qualification.json', item, 'case')
        checkpoint('case-complete:'+name)
        if unsafe_to_continue:
            break

    final_observations = observe(all_rows, 'final')
    processes_complete = (len(final_observations) == len(all_rows) and
                          all(x['complete'] for x in final_observations) and not process_observation_errors)
    result.update(checks=len(cases), passed=sum(x['status']=='PASS' for x in cases),
                  failures=sum(x['status']!='PASS' for x in cases),
                  executed_checks=sum(x['executed'] for x in cases),
                  failed_checks=sum(x['status']=='FAIL' for x in cases),
                  not_run_checks=sum(x['status']=='NOT RUN' for x in cases),
                  processes_complete=processes_complete,
                  final_process_observations=final_observations,
                  real_fixture_processes=len(all_rows),
                  unique_fixture_process_identities=len({x['identity'] for x in all_rows}),
                  process_observation_errors=process_observation_errors,
                  report_complete=True,
                  finalization_timing_file='finalization-timing.json',
                  elapsed_seconds=time.monotonic()-start,
                  finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    good = (len(cases)==len(selected) and [x['name'] for x in cases]==selected
            and all(x['status']=='PASS' for x in cases)
            and len(all_rows)==len({x['identity'] for x in all_rows}) and processes_complete)
    result.update(status='PASS' if good else 'FAIL', exit_code=0 if good else 1)
    record_write(args.output/'results.json', result, 'full-results')
    checkpoint('finalized')
    finalization = {'scope': 'Reporting/observation timings; final timing-file write is not self-measured',
        'run_id': result['run_id'], 'full_result_write_count': sum(x['phase']=='full-results' for x in reporting_writes),
        'case_write_count': sum(x['phase']=='case' for x in reporting_writes),
        'progress_write_count': sum(x['phase'].startswith('progress:') for x in reporting_writes),
        'writes': reporting_writes, 'process_observations': process_observation_timings,
        'fixture_and_predicate_seconds': sum(x.get('fixture_and_predicate_seconds', 0) for x in cases),
        'reporting_serialization_seconds': sum(x['serialization_seconds'] for x in reporting_writes),
        'reporting_write_text_seconds': sum(x['write_text_seconds'] for x in reporting_writes),
        'elapsed_seconds_before_timing_file_write': time.monotonic()-start,
        'finished_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    write_json(args.output/'finalization-timing.json', finalization)
    print(f'PROCESS_LIFECYCLE_QUALIFICATION_{result["status"]} checks={len(cases)} failures={result["failures"]}')
    return result['exit_code']


if __name__ == '__main__':
    if len(sys.argv)>2 and sys.argv[1]=='--fixture':
        sys.exit(fixture_process(json.loads(sys.argv[2])))
    sys.exit(main())

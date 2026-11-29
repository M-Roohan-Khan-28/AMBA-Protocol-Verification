"""One instrumented existing fixture; late observations never change its result."""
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
import threading
import time

import process_lifecycle as helper

PYTHON = Path(r'C:\Users\CG\AppData\Local\Python\pythoncore-3.14-64\python.exe')
FIXTURE = 'focus-ready-cleanup-deadline'
OriginalJob = helper._WindowsJob
original_run = helper.run


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('utf-8')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2)+'\n', encoding='utf-8')


class DiagnosticJob(OriginalJob):
    """Keep original process handles only; never duplicate or retain the job."""
    instances = []
    cleanup_allowance = None

    def __init__(self, started=None):
        super().__init__(started)
        self.image_records = {}
        self.seen_identities = {}
        self.diagnostic_errors = []
        self.dropped_errors = 0
        self.held = []
        self.late_events = []
        self.late_transitions = []
        self.late_dropped = self.transition_dropped = 0
        self.late_state = {'started': False, 'thread_complete': False, 'completion_within_window': False}
        self.late_thread = None
        self.deferred_closes = []
        self.k.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
        self.k.QueryFullProcessImageNameW.restype = wt.BOOL
        self.instances.append(self)

    def seconds(self):
        return time.monotonic()-self.observation_started

    def diagnostic_error(self, reason, **fields):
        if len(self.diagnostic_errors) < 32:
            self.diagnostic_errors.append({'reason': reason, 'seconds': self.seconds(), **fields})
        else:
            self.dropped_errors += 1

    def members(self):
        rows = super().members()
        for row in rows:
            identity = (row['pid'], row['creation_time_100ns'])
            if identity not in self.seen_identities:
                if len(self.seen_identities) >= 64:
                    self.diagnostic_error('SEEN_IDENTITY_LIMIT')
                else:
                    self.seen_identities[identity] = copy.deepcopy(row)
        return rows

    def capture_image(self, handle, expected, role):
        identity = (expected['pid'], expected['creation_time_100ns'])
        if identity in self.image_records:
            return
        if len(self.image_records) >= 16:
            self.diagnostic_error('IMAGE_RECORD_LIMIT')
            return
        started = self.seconds()
        pid = self.k.GetProcessId(handle)
        pid_error = ctypes.get_last_error() if not pid else None
        times = [wt.FILETIME() for _ in range(4)]
        times_ok = bool(self.k.GetProcessTimes(handle, *[ctypes.byref(t) for t in times]))
        times_error = ctypes.get_last_error() if not times_ok else None
        creation = ((times[0].dwHighDateTime << 32)|times[0].dwLowDateTime) if times_ok else None
        member = wt.BOOL()
        member_ok = bool(self.k.IsProcessInJob(handle, self.job, ctypes.byref(member)))
        member_error = ctypes.get_last_error() if not member_ok else None
        image = ctypes.create_unicode_buffer(32768)
        size = wt.DWORD(len(image))
        image_ok = bool(self.k.QueryFullProcessImageNameW(handle, 0, image, ctypes.byref(size)))
        image_error = ctypes.get_last_error() if not image_ok else None
        valid = bool(pid == identity[0] and creation == identity[1] and member_ok and member.value and image_ok)
        self.image_records[identity] = dict(pid=identity[0], creation_time_100ns=identity[1], role=role,
            handle_token=int(handle), image=image.value if image_ok else None, identity_valid=valid,
            observed_pid=pid, observed_creation_time_100ns=creation, in_owned_job=bool(member.value),
            get_process_id_error=pid_error, get_process_times_error=times_error,
            membership_error=member_error, image_error=image_error,
            started_seconds=started, finished_seconds=self.seconds())
        if not valid:
            self.diagnostic_error('OWNED_IMAGE_IDENTITY_UNCONFIRMED', pid=identity[0])

    def launch(self, *args, **kwargs):
        identity = super().launch(*args, **kwargs)
        self.capture_image(self.process, identity, 'original-root')
        return identity

    def retain_member_handles(self):
        super().retain_member_handles()
        self.capture_image(self.process, self.identity, 'original-root')
        for row in self.retained_members:
            self.capture_image(row['handle'], row, 'helper-retained-member')

    def close_process_handles(self):
        # Existing run calls here only after monitor/failsafe joins, the final
        # job close, and its own final exit-code observation. Return immediately
        # so the original final writer and ACK begin without this late wait.
        if self.late_thread is not None:
            self.diagnostic_error('DEFERRED_CLOSE_CALLED_TWICE')
            return
        trace = self.native_observations()
        closes = [e for e in trace['events'] if e['event'] == 'handle-close-return' and
                  e.get('role') == 'job:KILL_ON_JOB_CLOSE' and e.get('success')]
        if self.job or not closes or self.cleanup_allowance is None:
            self.diagnostic_error('LATE_OBSERVER_PRECONDITION_UNCONFIRMED')
            super().close_process_handles()
            return
        handles = [('original-root', self.process, self.identity)]
        handles.extend(('helper-retained-member', r['handle'], r) for r in self.retained_members)
        seen = set()
        for role, handle, expected in handles:
            if not handle or int(handle) in seen:
                continue
            seen.add(int(handle))
            self.held.append(dict(role=role, handle=handle, handle_token=int(handle),
                pid=expected['pid'], creation_time_100ns=expected['creation_time_100ns']))
        if len(self.held) > 17:
            self.diagnostic_error('HELD_HANDLE_LIMIT')
            self.held.clear()
            super().close_process_handles()
            return
        if self.thread:
            self.diagnostic_error('UNEXPECTED_UNRESUMED_PRIMARY_THREAD')
            self.held.clear()
            super().close_process_handles()
            return
        close_return = closes[-1]['finished_seconds']
        deadline_seconds = close_return+min(self.cleanup_allowance, 1.0)+10.0
        self.late_state.update(started=True, started_seconds=self.seconds(),
            job_close_return_seconds=close_return, original_fallback_allowance_seconds=min(self.cleanup_allowance, 1.0),
            additional_window_limit_seconds=10.0, deadline_seconds=deadline_seconds,
            ownership='Exact original root and helper-retained process handles; job already closed; no PID reopening')
        self.late_thread = threading.Thread(target=self.observe_late, name='diagnostic-native-late', daemon=True)
        self.late_thread.start()

    def observe_late(self):
        deadline = self.observation_started+self.late_state['deadline_seconds']
        previous = None
        try:
            while time.monotonic() < deadline:
                probes = []
                for row in self.held:
                    begun = self.seconds()
                    handle = row['handle']
                    wait = self.k.WaitForSingleObject(handle, 0)
                    wait_error = ctypes.get_last_error() if wait == 0xffffffff else None
                    code = wt.DWORD()
                    code_ok = bool(self.k.GetExitCodeProcess(handle, ctypes.byref(code)))
                    code_error = ctypes.get_last_error() if not code_ok else None
                    times = [wt.FILETIME() for _ in range(4)]
                    times_ok = bool(self.k.GetProcessTimes(handle, *[ctypes.byref(t) for t in times]))
                    times_error = ctypes.get_last_error() if not times_ok else None
                    creation = ((times[0].dwHighDateTime << 32)|times[0].dwLowDateTime) if times_ok else None
                    probes.append(dict(role=row['role'], handle_token=row['handle_token'], pid=row['pid'],
                        creation_time_100ns=row['creation_time_100ns'], observed_creation_time_100ns=creation,
                        identity_valid=creation == row['creation_time_100ns'], wait_result=wait, wait_error=wait_error,
                        raw_exit_code=code.value if code_ok else None, get_exit_code_error=code_error,
                        exit_time_100ns=((times[1].dwHighDateTime << 32)|times[1].dwLowDateTime) if times_ok else None,
                        get_process_times_error=times_error, started_seconds=begun, finished_seconds=self.seconds()))
                elapsed = self.seconds()
                complete = bool(probes) and elapsed <= self.late_state['deadline_seconds'] and all(
                    p['wait_result'] == 0 and p['identity_valid'] and p['wait_error'] is None and
                    p['get_exit_code_error'] is None and p['get_process_times_error'] is None for p in probes)
                observation = dict(seconds=elapsed, probes=probes, all_held_handles_signalled=complete)
                self.late_events.append(observation)
                if len(self.late_events) > 128:
                    self.late_events.pop(8)
                    self.late_dropped += 1
                key = [(p['handle_token'], p['wait_result'], p['raw_exit_code'], p['exit_time_100ns']) for p in probes]
                if key != previous:
                    self.late_transitions.append(copy.deepcopy(observation))
                    previous = key
                    if len(self.late_transitions) > 32:
                        self.late_transitions.pop(1)
                        self.transition_dropped += 1
                if complete:
                    self.late_state.update(completion_within_window=True, completion_seconds=elapsed)
                    break
                time.sleep(min(0.05, max(0, deadline-time.monotonic())))
        except Exception as exc:
            self.late_state['error'] = repr(exc)
        finally:
            self.late_state.update(thread_complete=True, finished_seconds=self.seconds())

    def finish_late(self):
        if self.late_thread is None:
            self.diagnostic_error('LATE_OBSERVER_NOT_STARTED: original joins/close conditions may be unresolved')
            return
        remaining = max(0, self.observation_started+self.late_state['deadline_seconds']-time.monotonic())
        self.late_thread.join(remaining)
        complete = not self.late_thread.is_alive()
        self.late_state['thread_join_complete'] = complete
        if not complete:
            self.diagnostic_error('LATE_THREAD_UNRESOLVED_HANDLES_RETAINED')
            return
        for row in self.held:
            begun = self.seconds()
            ok = bool(self.k.CloseHandle(row['handle']))
            error = ctypes.get_last_error() if not ok else None
            self.deferred_closes.append(dict(handle_token=row['handle_token'], pid=row['pid'],
                creation_time_100ns=row['creation_time_100ns'], started_seconds=begun,
                finished_seconds=self.seconds(), success=ok, error=error))
            if not ok:
                self.diagnostic_error('DEFERRED_HANDLE_CLOSE_FAILED', error=error)
        self.process = self.thread = None
        self.retained_members.clear()

    def summary(self):
        unknown = [row for identity, row in self.seen_identities.items()
                   if identity not in self.image_records or not self.image_records[identity]['identity_valid']]
        return dict(seen_job_identities=list(self.seen_identities.values()), image_identities=list(self.image_records.values()),
            unimaged_or_unverified_identities=unknown, errors=self.diagnostic_errors, error_limit=32,
            dropped_errors=self.dropped_errors, late=dict(self.late_state), events=self.late_events,
            event_limit=128, first_event_limit=8, dropped_events=self.late_dropped,
            transitions=self.late_transitions, transition_limit=32, dropped_transitions=self.transition_dropped,
            deferred_handle_closes=self.deferred_closes,
            interpretation='Diagnostic observations of retained handles after the original native decision; no new job accounting and no cleanup-result upgrade')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source-revision', required=True)
    args = parser.parse_args()
    if os.name != 'nt' or Path(sys.executable).resolve() != PYTHON.resolve():
        raise RuntimeError('QUALIFIED_WINDOWS_PYTHON_REQUIRED')
    if not re.fullmatch('[0-9a-f]{40}', args.source_revision):
        raise ValueError('FULL_SOURCE_SHA_REQUIRED')
    if os.environ.get('PYTHONOPTIMIZE') != '0' or os.environ.get('PYTHONDONTWRITEBYTECODE') != '1':
        raise RuntimeError('REQUIRED_PYTHON_ENVIRONMENT')
    workspace = Path(__file__).resolve().parents[2]
    if not args.output.resolve().is_relative_to(workspace):
        raise RuntimeError('OUTPUT_OUTSIDE_TASK_WORKSPACE')
    for key in ('TEMP', 'TMP'):
        if not os.environ.get(key) or not Path(os.environ[key]).resolve().is_relative_to(workspace):
            raise RuntimeError('TEMP_TMP_OUTSIDE_TASK_WORKSPACE')
    if args.output.exists():
        raise FileExistsError('FRESH_OUTPUT_REQUIRED')
    args.output.mkdir(parents=True)
    repo = Path(__file__).resolve().parents[1]
    sources = [*sorted((repo/'verification/alu_uvm').glob('*')),
        *[repo/name for name in ('scripts/run_alu_uvm.py', 'scripts/qualify_alu_runner.py',
            'scripts/advanced_sim.py', 'scripts/process_lifecycle.py', 'scripts/qualify_process_lifecycle.py',
            'scripts/render_alu_uvm_waves.py', 'tools/vcd_to_svg.py')]]
    plan = dict(fixture=FIXTURE, count=1, source_revision_declared=args.source_revision,
        execution_input_sha256={p.relative_to(repo).as_posix(): sha(p) for p in sources if p.is_file()},
        diagnostic_input_sha256={p.name: sha(p) for p in (Path(__file__), Path(__file__).with_name('diagnose_native_exit.py'))},
        python_version=sys.version, command=sys.argv,
        environment={k: os.environ[k] for k in ('TEMP', 'TMP', 'PYTHONOPTIMIZE', 'PYTHONDONTWRITEBYTECODE')},
        differences=['In-process diagnostic subclass captures images on already-owned handles and caches observed member identities',
            'Exact process handles remain open for a passive worker after original native decision; job handle is never retained or duplicated',
            'Worker overlaps the unchanged final writer/ACK; returned receipt is frozen before waiting for remaining diagnostic time',
            'No production helper/qualifier file edits, timeout changes, extra termination, simulator or retries'],
        late_bound='successful job-close return + original min(cleanup_timeout,1) fallback allowance + 10 seconds',
        scope='One existing finite fixture comparison; not full lifecycle or integrated repeatability')
    if len(plan['execution_input_sha256']) != 14:
        raise ValueError('EXPECTED_FOURTEEN_EXECUTION_INPUTS')
    write(args.output/'PLAN.json', plan)
    calls = []
    attempts = []

    def observed_run(command, cwd, timeout, log, **kwargs):
        if attempts or DiagnosticJob.instances:
            raise RuntimeError('ONLY_ONE_FIXTURE_COMMAND_PERMITTED')
        attempts.append(dict(command=list(map(str, command)), cwd=str(cwd), timeout_seconds=timeout,
                             cleanup_timeout_seconds=kwargs.get('cleanup_timeout', 5.0), log=str(log)))
        DiagnosticJob.cleanup_allowance = kwargs.get('cleanup_timeout', 5.0)
        before = len(DiagnosticJob.instances)
        try:
            record, text = original_run(command, cwd, timeout, log, **kwargs)
        except Exception:
            for job in DiagnosticJob.instances[before:]:
                job.finish_late()
            raise
        frozen = canonical(record)
        call = dict(original_returned_record=copy.deepcopy(record), original_returned_sha256=hashlib.sha256(frozen).hexdigest(),
                    original_returned_seconds=record.get('seconds'), log=str(log))
        calls.append(call)
        jobs = DiagnosticJob.instances[before:]
        for job in jobs:
            job.finish_late()
        call['original_record_unchanged_after_late'] = canonical(record) == frozen
        call['original_record_sha256_after_late'] = hashlib.sha256(canonical(record)).hexdigest()
        if not call['original_record_unchanged_after_late']:
            raise RuntimeError('DIAGNOSTIC_MUTATED_ORIGINAL_RECORD')
        return record, text

    prior_argv = sys.argv
    qualifier_exit = None
    qualifier_exception = None
    try:
        helper._WindowsJob, helper.run = DiagnosticJob, observed_run
        import qualify_process_lifecycle as qualifier
        sys.argv = [str(Path(qualifier.__file__)), '--output', str(args.output/'qualifier'), '--select', FIXTURE]
        qualifier_exit = qualifier.main()
    except Exception as exc:
        qualifier_exception = type(exc).__name__+': '+str(exc)
    finally:
        sys.argv = prior_argv
        helper._WindowsJob, helper.run = OriginalJob, original_run
    observations = [job.summary() for job in DiagnosticJob.instances]
    original_result_path = args.output/'qualifier'/'results.json'
    original_result = json.loads(original_result_path.read_bytes()) if original_result_path.is_file() else None
    image_hashes = {}
    for obs in observations:
        for row in obs['image_identities']:
            image = row.get('image')
            if image and image not in image_hashes:
                try: image_hashes[image] = {'sha256': sha(image), 'bytes': Path(image).stat().st_size}
                except Exception as exc: image_hashes[image] = {'error': repr(exc)}
    diagnostic_complete = bool(len(calls) == len(observations) == 1 and qualifier_exception is None and
        calls[0]['original_record_unchanged_after_late'] and observations[0]['late'].get('thread_join_complete') and
        observations[0]['late'].get('completion_within_window') and not observations[0]['late'].get('error') and
        not observations[0]['errors'] and not observations[0]['unimaged_or_unverified_identities'] and
        bool(image_hashes) and all('error' not in item for item in image_hashes.values()))
    inputs_unchanged = all(sha(repo/name) == digest for name, digest in plan['execution_input_sha256'].items())
    code = 0 if qualifier_exit == 0 and diagnostic_complete and inputs_unchanged else 1
    report = dict(scope=plan['scope'], fixture=FIXTURE, count=1, original_qualifier_exit=qualifier_exit,
        original_qualifier_exception=qualifier_exception, original_qualifier_results=original_result,
        original_calls=calls, command_attempts=attempts, diagnostic_observations=observations,
        counters=dict(planned_fixture_count=1, helper_invocations=len(attempts),
                      returned_command_records=len(calls), owned_job_instances=len(observations),
                      original_qualifier_case_count=len((original_result or {}).get('cases', []))),
        diagnostic_complete=diagnostic_complete, exit_code=code, status='PASS' if code == 0 else 'FAIL',
        execution_inputs_unchanged=inputs_unchanged,
        interpretation='Original qualifier PASS/FAIL retained; late exit never upgrades it; a single comparison does not establish repeatability')
    report['image_hashes'] = image_hashes
    write(args.output/'results.json', report)
    print('NATIVE_FIXTURE_DIAGNOSTIC_'+report['status']+' original_qualifier_exit='+str(qualifier_exit))
    return code


if __name__ == '__main__':
    sys.exit(main())

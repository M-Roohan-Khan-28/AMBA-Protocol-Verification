#!/usr/bin/env python3
"""Finite Windows process-lifecycle qualification; no HDL or simulator launch.

All real fixture processes carry independent UUIDs and self-expiry timers.
The legacy demonstration injects a failed taskkill and a shorter cleanup bound
into an isolated copy of the old function, not into production configuration.
It reproduces lost receipts after cleanup failure, not the Questa stall.
"""
import argparse
import ctypes
import datetime
import hashlib
import inspect
import json
import os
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
)


def require(condition, diagnostic):
    if not condition:
        raise ValueError(diagnostic)


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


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
    """Only synthetic finite processes enter here, never a vendor executable."""
    remaining = max(0.01, payload['expires_unix'] - time.time())
    expiry = threading.Timer(remaining, lambda: os._exit(88))
    expiry.daemon = True
    expiry.start()
    own = process_identity(os.getpid())
    row = {'identity': payload['identity'], 'family': payload['family'],
           'pid': os.getpid(), 'ppid': os.getppid(), 'role': payload['role'],
           'expires_unix': payload['expires_unix'],
           'creation_time_100ns': own.get('creation_time_100ns')}
    # One buffered write/flush prevents the timeout control from landing in
    # between two independent flush operations and invalidating its setup.
    print('LIFECYCLE_FIXTURE_START ' + json.dumps(row, sort_keys=True) +
          '\nLIFECYCLE_PARTIAL_OUTPUT ' + payload['identity'], flush=True)
    mode = payload['mode']
    if mode in ('tree', 'parent') and payload.get('depth', 0):
        child = dict(payload, identity=uuid.uuid4().hex,
                     role=payload['role'] + '.child', depth=payload['depth'] - 1)
        if mode == 'parent':
            child.update(mode='normal', hold=payload['child_hold'])
        subprocess.Popen([sys.executable, '-B', str(Path(__file__).resolve()),
                          '--fixture', json.dumps(child)], close_fds=True)
    if mode != 'parent':
        time.sleep(payload.get('hold', 0.1))
    for line in payload.get('extra_lines', []):
        print(line, flush=True)
    print('LIFECYCLE_FIXTURE_END ' + payload['identity'], flush=True)
    return payload.get('exit', 0)


def identities(text):
    rows = []
    for line in text.splitlines():
        if line.startswith('LIFECYCLE_FIXTURE_START '):
            rows.append(json.loads(line.split(' ', 1)[1]))
    require(len({r['identity'] for r in rows}) == len(rows), 'DUPLICATE_FIXTURE_UUID')
    return rows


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
    args = parser.parse_args()
    require(os.name == 'nt', 'WINDOWS_REQUIRED')
    require(not args.output.exists(), 'FRESH_OUTPUT_REQUIRED')
    args.output.mkdir(parents=True)
    from process_lifecycle import run
    from run_alu_uvm import (InfrastructureBlocked, InfrastructureGate,
                            library_hashes, require_usable_library)
    import advanced_sim
    repo = Path(__file__).resolve().parents[1]
    start = time.monotonic()
    cases = []
    all_rows = []
    unsafe_to_continue = False
    result = {'scope': 'finite Windows process lifecycle and synthetic production predicates; no HDL',
              'run_id': uuid.uuid4().hex, 'started_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'expected_fixtures': list(EXPECTED_FIXTURES), 'cases': cases,
              'status': 'FAIL', 'exit_code': 1,
              'input_sha256': {str(p.relative_to(repo)): sha(p) for p in
                  [Path(__file__).resolve(), repo/'scripts/process_lifecycle.py',
                   repo/'scripts/advanced_sim.py', repo/'scripts/run_alu_uvm.py']}}
    timeout_receipt = None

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
               receipt_delay=None, label='command'):
        nonlocal unsafe_to_continue
        identity = uuid.uuid4().hex
        payload = {'identity': identity, 'family': identity, 'role': label, 'mode': mode,
                   'expires_unix': time.time() + 12.0, 'hold': hold, 'exit': code,
                   'depth': depth, 'child_hold': child_hold}
        cmd = [sys.executable, '-B', str(Path(__file__).resolve()), '--fixture', json.dumps(payload)]
        options = dict(cleanup_timeout=1.0, drain_timeout=drain_timeout, _test_cleanup=injection)
        if receipt_delay is not None:
            options['_test_receipt_delay'] = receipt_delay
        try:
            receipt, text = run(cmd, folder, timeout, folder/(label+'.log'), **options)
        except Exception:
            # A helper that escapes before its receipt cannot prove ownership
            # completion. Preserve any durable log and suppress later fixtures.
            unsafe_to_continue = True
            if (folder/(label+'.log')).is_file():
                remember(identities((folder/(label+'.log')).read_text(errors='replace')))
            raise
        rows = identities(text)
        # Verify completion before any validation exception can start the next
        # fixture. The root receipt remains useful if startup output is absent.
        process = receipt.get('process') or {}
        observed_rows = rows or [{**payload, 'pid': process.get('pid', 0),
                                 'creation_time_100ns': process.get('creation_time_100ns')}]
        if not all(r.get('pid') and r.get('creation_time_100ns') for r in observed_rows):
            unsafe_to_continue = True
            raise ValueError('FIXTURE_PROCESS_IDENTITY_UNKNOWN')
        remember(observed_rows)
        observations = confirm_expired(observed_rows)
        unsafe_to_continue = not all(x['complete'] for x in observations)
        require(all(x['complete'] for x in observations), 'FINITE_FIXTURE_STILL_RUNNING_OR_UNKNOWN')
        require(rows and rows[0]['identity'] == identity, 'MISSING_FIXTURE_START')
        require(all(r['family'] == identity and r['creation_time_100ns'] for r in rows),
                'FIXTURE_OWNERSHIP_METADATA')
        require('LIFECYCLE_PARTIAL_OUTPUT ' + identity in text, 'PARTIAL_OUTPUT_LOST')
        require(sha(folder/(label+'.log')) == receipt['sha256'], 'DURABLE_LOG_HASH')
        require((folder/receipt['receipt']).is_file(), 'DURABLE_RECEIPT_MISSING')
        saved = json.loads((folder/receipt['receipt']).read_bytes())
        require(saved['command'] == receipt['command'] and saved['exit_code'] == receipt['exit_code'],
                'DURABLE_RECEIPT_DIFFERS')
        return {'receipt': receipt, 'identities': rows, 'final_process_observations': observations,
                'text': text}

    def healthy(row, code):
        c = row['receipt']
        require(c['exit_code'] == code and not c['timed_out'], 'NATIVE_EXIT_OR_TIMEOUT')
        require(c['process_tree_complete'] and not c['infrastructure_failure'], 'PROCESS_STATE_UNRESOLVED')

    for name in EXPECTED_FIXTURES:
        folder = args.output/name
        folder.mkdir()
        begun = time.monotonic()
        item = {'name': name, 'status': 'FAIL', 'passed': False}
        cases.append(item)
        if unsafe_to_continue:
            item.update(status='NOT RUN', diagnostic='PRIOR_FIXTURE_PROCESS_STATE_UNRESOLVED',
                        elapsed_seconds=0.0)
            write_json(folder/'qualification.json', item)
            write_json(args.output/'results.json', result)
            continue
        try:
            if name in ('success', 'intentional-nonzero'):
                item.update(launch(folder, code=0 if name == 'success' else 7))
                healthy(item, 0 if name == 'success' else 7)
            elif name == 'timeout-owned-descendants':
                item.update(launch(folder, 'tree', hold=9, depth=2, timeout=3))
                c = item['receipt']
                require(len(item['identities']) == 3, 'CHILD_GRANDCHILD_NOT_EXERCISED')
                require(c['timed_out'] and c['infrastructure_failure'], 'TIMEOUT_NOT_RECORDED')
                require(c['process_tree_complete'] and c['cleanup_attempts'], 'OWNED_TREE_NOT_CLEANED')
                timeout_receipt = c
            elif name == 'delayed-receipt-watchdog':
                item.update(launch(folder, hold=9, timeout=1.5, receipt_delay=3.0))
                c = item['receipt']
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
                item.update(launch(folder, 'parent', depth=1, child_hold=0.4, drain_timeout=2))
                require(len(item['identities']) == 2, 'DESCENDANT_NOT_EXERCISED')
                healthy(item, 0)
            elif name == 'parent-exit-drain-timeout':
                item.update(launch(folder, 'parent', depth=1, child_hold=6, drain_timeout=0.6))
                c = item['receipt']
                require(len(item['identities']) == 2, 'DESCENDANT_NOT_EXERCISED')
                require(c['exit_code'] == 0 and c['timed_out'] and c['infrastructure_failure'],
                        'PARENT_EXIT_MUST_NOT_HIDE_LIVE_DESCENDANT')
                require(c['process_tree_complete'], 'DESCENDANT_CLEANUP_UNCONFIRMED')
            elif name in ('cleanup-terminate-error', 'cleanup-deadline'):
                injection = 'terminate_error' if name.endswith('error') else 'cleanup_timeout'
                item['synthetic_startup_bound'] = {
                    'seconds': 5.0,
                    'reason': 'Prior finite control was killed while suspended: pre-resume receipt persistence lasted 3.6058 seconds; allow approximately 1.39 seconds setup margin to exercise the intended cleanup injection.',
                    'scope': 'Only these two finite Python cleanup-injection fixtures; production and simulator bounds unchanged',
                    'hold_seconds': 9, 'independent_self_expiry_seconds': 12,
                }
                item.update(launch(folder, hold=9, timeout=5.0, injection=injection))
                c = item['receipt']
                require(c['timed_out'] and c['infrastructure_failure'] and c['cleanup_attempts'],
                        'CLEANUP_FAILURE_NOT_PRESERVED')
                require(injection in json.dumps(c), 'TEST_INJECTION_NOT_LABELLED')
                require(not c['cleanup_complete'], 'FAILED_CLEANUP_FALSELY_PASSED')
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
                observations = confirm_expired(rows)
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
                require(len(rows) == 2 and all(x['complete'] for x in observations),
                        'LEGACY_FINITE_DESCENDANT_NOT_CONFIRMED_COMPLETE')
            item.update(status='PASS', passed=True)
        except Exception as exc:
            item.update(status='FAIL', diagnostic=type(exc).__name__+': '+str(exc))
            # In particular, an old-helper demonstration still has only finite
            # synthetic children. Independently observe them before returning.
            observations = confirm_expired(all_rows)
            if not all(x['complete'] for x in observations):
                unsafe_to_continue = True
            item['failure_process_observations'] = observations
        item.pop('text', None)
        item['elapsed_seconds'] = time.monotonic()-begun
        write_json(folder/'qualification.json', item)
        write_json(args.output/'results.json', result)

    final_observations = confirm_expired(all_rows)
    processes_complete = bool(all_rows) and not unsafe_to_continue and all(x['complete'] for x in final_observations)
    result.update(checks=len(cases), passed=sum(x['status']=='PASS' for x in cases),
                  failures=sum(x['status']!='PASS' for x in cases),
                  processes_complete=processes_complete,
                  final_process_observations=final_observations,
                  real_fixture_processes=len(all_rows),
                  unique_fixture_process_identities=len({x['identity'] for x in all_rows}),
                  elapsed_seconds=time.monotonic()-start,
                  finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    good = (len(cases)==len(EXPECTED_FIXTURES) and [x['name'] for x in cases]==list(EXPECTED_FIXTURES)
            and all(x['status']=='PASS' for x in cases)
            and len(all_rows)==len({x['identity'] for x in all_rows}) and processes_complete)
    result.update(status='PASS' if good else 'FAIL', exit_code=0 if good else 1)
    write_json(args.output/'results.json', result)
    print(f'PROCESS_LIFECYCLE_QUALIFICATION_{result["status"]} checks={len(cases)} failures={result["failures"]}')
    return result['exit_code']


if __name__ == '__main__':
    if len(sys.argv)>2 and sys.argv[1]=='--fixture':
        sys.exit(fixture_process(json.loads(sys.argv[2])))
    sys.exit(main())

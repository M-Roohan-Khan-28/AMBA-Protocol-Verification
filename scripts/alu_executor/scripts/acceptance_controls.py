"""Focused controlled finalization and synthetic prerequisite-decision fixtures."""
import copy
import json
from pathlib import Path
import threading
import time
from soc_exec import bounded_io, save_json, FinalizationError
from execution_evidence import validate_records, SCHEMA

NAMES = ['finalization_timely', 'finalization_immediate_error', 'finalization_late',
         'finalization_delayed_ack', 'finalization_missing_ack',
         'provisional_failed_worker', 'provisional_failed_enclosure',
         'qualification_wrong_revision', 'qualification_wrong_hash',
         'qualification_missing_case', 'qualification_duplicate_case',
         'qualification_wrong_outcome', 'qualification_missing_observation',
         'qualification_provisional_only', 'qualification_rejection_suppresses',
         'bundle_loader_diagnostics']


def bundle_control(work):
    """Real loader/file operations with synthetic receipts; never native proof."""
    import soc_exec
    from execution_evidence import load_bundle, BundleError, sha, marker
    rows = []
    receipt = {'status': 'COMPLETE', 'process_complete': True, 'exit_code': 0,
               'unresolved_owned': [], 'owned': [{'wait': 0}]}
    candidate = json.dumps({'status': 'PASS', 'fixture': True}).encode()
    outer = json.dumps({'worker': receipt, 'candidate_sha256': sha(candidate)}).encode()
    log = (marker(sha(candidate), sha(outer)) + '\n').encode()
    observed = json.dumps({'schema': SCHEMA, 'controller': receipt,
                          'candidate_sha256': sha(candidate), 'controller_sha256': sha(outer),
                          'controller_log_sha256': sha(log)}).encode()
    bundle = {'results.json': candidate, 'outer.json': outer,
              'observation.json': observed, 'controller.log': log}
    for name in ('valid', 'missing_observation', 'directory_read', 'invalid_json',
                 'invalid_utf8', 'bounded_read_timeout', 'hash_mismatch'):
        directory = work / name; directory.mkdir()
        for member, data in bundle.items():
            if member == 'observation.json' and name in ('missing_observation', 'directory_read'):
                if name == 'directory_read': (directory / member).mkdir()
                continue
            if member == 'results.json' and name == 'invalid_json': data = b'{'
            if member == 'results.json' and name == 'invalid_utf8': data = b'\xff'
            if member == 'results.json' and name == 'hash_mismatch': data = b'{}'
            (directory / member).write_bytes(data)
        original = soc_exec.read_log
        timeout = FinalizationError('FINALIZATION_UNCONFIRMED',
                                    [{'phase': 'injected_timeout', 'synthetic': True}])
        try:
            if name == 'bounded_read_timeout':
                def injected(path):
                    if Path(path).name == 'observation.json': raise timeout
                    return original(path)
                soc_exec.read_log = injected
            load_bundle(directory)
        except BundleError as exc:
            expected = {
                'missing_observation': ('BUNDLE_READ_FAILED', 'observation.json', 'read'),
                'directory_read': ('BUNDLE_READ_FAILED', 'observation.json', 'read'),
                'invalid_json': ('BUNDLE_PARSE_FAILED', 'results.json', 'parse_json'),
                'invalid_utf8': ('BUNDLE_PARSE_FAILED', 'results.json', 'parse_json'),
                'bounded_read_timeout': ('BUNDLE_READ_TIMEOUT', 'observation.json', 'read')}[name]
            d = exc.details
            assert tuple(d[k] for k in ('code', 'member', 'operation')) == expected, d
            assert exc.__cause__ is not None and d['cause']['repr'] == repr(exc.__cause__)
            if name == 'missing_observation':
                assert 'FileNotFoundError' in d['cause']['message'] and d['observations']
                assert 'errno' not in d['cause']  # wrapper never recorded it
            if name == 'directory_read':
                assert 'FileNotFoundError' not in d['cause']['message']
            if name == 'invalid_json': assert 'JSONDecodeError' in d['cause']['type'] and d['cause']['lineno'] == 1
            if name == 'invalid_utf8': assert 'UnicodeDecodeError' in d['cause']['type']
            if name == 'bounded_read_timeout': assert exc.__cause__ is timeout and d['observations'] == timeout.observations
            rows.append({'name': name, 'status': 'PASS', 'diagnostic': d,
                         'kind': 'synthetic timeout classification' if name == 'bounded_read_timeout' else 'real file read/parse'})
        except RuntimeError as exc:
            assert name == 'hash_mismatch' and str(exc) == 'EXECUTION_BUNDLE_HASH_MISMATCH', str(exc)
            rows.append({'name': name, 'status': 'PASS', 'diagnostic': str(exc)})
        else:
            assert name == 'valid', 'INVALID_LOADER_FIXTURE_ACCEPTED: ' + name
            rows.append({'name': name, 'status': 'PASS'})
        finally:
            soc_exec.read_log = original
    return {'kind': 'real loader and disposable files; synthetic receipts; timeout classification injection',
            'substeps': rows, 'counts': {'PASS': len(rows), 'FAIL': 0, 'NOT RUN': 0}}


def control(name, work):
    if name == 'bundle_loader_diagnostics': return bundle_control(work)
    row = {'kind': 'synthetic decision fixture; no HDL or native cleanup claim'}
    if name.startswith('finalization_'):
        row['kind'] = 'real file I/O' if name in ('finalization_timely', 'finalization_immediate_error') else 'controlled in-memory thread/ack timing; no filesystem attribution'
        observations = []
        done = threading.Event()
        started = time.monotonic()
        try:
            if name == 'finalization_timely':
                save_json(work / 'timely.json', {'fixture': True})
                assert json.loads((work / 'timely.json').read_text()) == {'fixture': True}
            elif name == 'finalization_immediate_error':
                save_json(work, {'fixture': True})
            else:
                def callback():
                    if name == 'finalization_late': time.sleep(.4)
                    done.set()
                    return 'fixture'
                bounded_io(callback, .2, observations,
                           'delay_ack' if name == 'finalization_delayed_ack' else
                           'missing_ack' if name == 'finalization_missing_ack' else None)
        except FinalizationError as exc:
            expected = 'FINALIZATION_ERROR:' if name == 'finalization_immediate_error' else 'FINALIZATION_UNCONFIRMED'
            if name == 'finalization_timely' or not str(exc).startswith(expected): raise
            row.update(diagnostic=str(exc), observations=exc.observations)
        else:
            if name != 'finalization_timely': raise RuntimeError('FINALIZATION_FAULT_ESCAPED')
        row['caller_elapsed'] = time.monotonic() - started
        # Outside the measured decision: permit finite injected callbacks to
        # finish before the next case. Their late completion never changes FAIL.
        if name in ('finalization_late', 'finalization_delayed_ack', 'finalization_missing_ack'):
            done.wait(1)
            time.sleep(.45)
            row['later_callback_completed'] = done.is_set()
            row['later_observations'] = list(observations)
        return row
    # Historical count-16 acceptance can be compared directly without native
    # execution. The corrected validator takes the expected versioned names;
    # this fixture uses the historical inventory, not the production count.
    names = ['historical_case_' + str(i) for i in range(16)]
    expected = {'revision': 'a' * 40, 'inputs': {'executor': 'b' * 64}}
    c = {'status': 'PASS', 'acceptance': 'CANDIDATE_ONLY', 'inventory': names,
         'complete_inventory': True, 'cases': [{'name': n, 'status': 'PASS'} for n in names],
         'counts': {'PASS': 16, 'FAIL': 0, 'NOT RUN': 0}, 'provenance': copy.deepcopy(expected)}
    receipt = {'status': 'COMPLETE', 'process_complete': True, 'exit_code': 0,
               'unresolved_owned': [], 'owned': [{'wait': 0}]}
    outer = {'acceptance': 'CANDIDATE_ONLY', 'worker': copy.deepcopy(receipt)}
    observed = {'schema': SCHEMA, 'controller': copy.deepcopy(receipt)}
    validate_records(c, outer, observed, expected, names)
    if name == 'provisional_failed_worker':
        outer['worker']['exit_code'] = 1; diagnostic = 'QUALIFICATION_WORKER_FAILED'
    elif name == 'provisional_failed_enclosure':
        observed['controller']['exit_code'] = 1; diagnostic = 'QUALIFICATION_ENCLOSING_EXECUTION_FAILED'
    elif name == 'qualification_wrong_revision':
        c['provenance']['revision'] = 'c' * 40; diagnostic = 'QUALIFICATION_PROVENANCE_MISMATCH'
    elif name == 'qualification_wrong_hash':
        c['provenance']['inputs']['executor'] = 'd' * 64; diagnostic = 'QUALIFICATION_PROVENANCE_MISMATCH'
    elif name == 'qualification_missing_case':
        c['cases'].pop(); diagnostic = 'QUALIFICATION_CASE_NAMES_MISMATCH'
    elif name == 'qualification_duplicate_case':
        c['cases'][-1] = c['cases'][0]; diagnostic = 'QUALIFICATION_CASE_NAMES_MISMATCH'
    elif name == 'qualification_wrong_outcome':
        c['cases'][-1]['status'] = 'NOT RUN'; diagnostic = 'QUALIFICATION_CASE_OUTCOME_FAILED'
    elif name in ('qualification_missing_observation', 'qualification_rejection_suppresses'):
        observed = None; diagnostic = 'QUALIFICATION_OBSERVATION_MISSING'
    elif name == 'qualification_provisional_only':
        c.pop('acceptance'); diagnostic = 'QUALIFICATION_CANDIDATE_INVALID'
    else:
        raise ValueError(name)
    old_accepts = c['status'] == 'PASS' and c['counts'] == {'PASS': 16, 'FAIL': 0, 'NOT RUN': 0} and c['complete_inventory']
    launches = []
    try:
        validate_records(c, outer, observed, expected, names)
        launches.append('simulator-spy')
    except RuntimeError as exc:
        if str(exc) != diagnostic: raise RuntimeError('WRONG_CONTROL_DIAGNOSTIC ' + str(exc))
        row['diagnostic'] = str(exc)
    else:
        raise RuntimeError('INVALID_QUALIFICATION_ACCEPTED')
    if not old_accepts or launches: raise RuntimeError('OLD_NEW_OR_SUPPRESSION_CONTROL_FAILED')
    row.update(old_accepts=old_accepts, corrected_accepts=False, simulator_launches=launches,
               fixture={'candidate': c, 'controller': outer, 'observation': observed},
               expected=expected, expected_names=names)
    return row

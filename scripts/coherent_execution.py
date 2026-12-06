"""COHERENT-only adaptation of the byte-pinned, existing owned executor.

The vendored executor and shared advanced_sim/SoC helpers are unchanged.
Synthetic semantic predicates remain separate from strict native acceptance.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / 'scripts/alu_executor'
sys.path.insert(0, str(VENDOR / 'scripts'))
import soc_exec
import execution_evidence


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify_dependency():
    pin = json.loads((VENDOR / 'SOURCE_PROVENANCE.json').read_bytes())
    for name, expected in pin['files_sha256'].items():
        if sha((VENDOR / name).read_bytes()) != expected:
            raise RuntimeError('COHERENT_EXECUTOR_DEPENDENCY_HASH: ' + name)
    return pin


def input_hashes():
    paths = list((ROOT / 'verification/coherent_uvm').glob('*'))
    paths += [ROOT / 'scripts' / n for n in (
        'run_coherent_uvm.py', 'coherent_execution.py', 'coherent_program.py',
        'run_coherent_owned.py', 'qualify_coherent_execution.py', 'coherent_faults.py')]
    paths += [ROOT / 'tools/vcd_to_svg.py', VENDOR / 'SOURCE_PROVENANCE.json']
    paths += list((VENDOR / 'scripts').glob('*')) + list((VENDOR / 'tb').glob('*'))
    return {p.relative_to(ROOT).as_posix(): sha(p.read_bytes()) for p in paths if p.is_file()}


def json_write(path, vcoherente, *, _control=None):
    """COHERENT's existing replaceable records, with unchanged five-second acceptance.

No success field in the payload attests its own write. The returned ACK and
enclosing post-finalization marker certify completion to an external caller.
"""
    data = (json.dumps(vcoherente, indent=2) + '\n').encode('utf-8')
    events = []
    def note(phase):
        events.append({'phase': phase, 'at': time.monotonic()})
    def write():
        note('open_start')
        with Path(path).open('wb') as stream:
            note('open_complete')
            stream.write(data); note('write_complete')
            stream.flush(); note('flush_complete')
            os.fsync(stream.fileno()); note('fsync_complete')
        note('close_complete')
    try:
        soc_exec.bounded_io(write, observations=events, _control=_control)
    finally:
        print('COHERENT_PERSISTENCE_OBSERVATION ' + json.dumps({
            'path': str(path), 'bytes': len(data), 'sha256': sha(data),
            'events': list(events)}), flush=True)
    return {'path': str(path), 'sha256': sha(data), 'accepted_at': time.monotonic()}


def native_complete(receipt):
    return (receipt.get('status') == 'COMPLETE'
            and receipt.get('process_complete') is True
            and not receipt.get('unresolved_owned')
            and bool(receipt.get('owned'))
            and all(x.get('wait') == 0 for x in receipt['owned'])
            and receipt.get('exit_code') is not None)


def command_infrastructure_failed(record):
    # Existing 79 in-memory semantic fixtures do not claim native execution.
    return bool(record.get('infrastructure_failure', False)
                or record.get('timed_out', False)
                or record.get('process_tree_complete', True) is not True
                or record.get('persistence_complete', True) is not True
                or record.get('exit_code') is None)


def require_runtime_command(record):
    if (command_infrastructure_failed(record)
            or not native_complete(record.get('native_receipt', {}))
            or record.get('persistence_complete') is not True
            or not record.get('receipt_sha256')):
        raise RuntimeError('COHERENT_COMMAND_NOT_ACCEPTED')
    native = record['native_receipt']
    if (record.get('exit_code') != native.get('exit_code')
            or record.get('command') != native.get('argv')
            or Path(record.get('cwd', '')).resolve() != Path(native.get('cwd', '')).resolve()
            or Path(record.get('log', '')).resolve() != Path(native.get('log', '')).resolve()):
        raise RuntimeError('COHERENT_COMMAND_BINDING')


def validate_retained_command(record):
    require_runtime_command(record)
    data = soc_exec.read_log(record['receipt_path'])
    retained = json.loads(data)
    if (sha(data) != record['receipt_sha256']
            or retained.get('native_receipt') != record['native_receipt']
            or retained.get('command') != record['command']
            or sha(soc_exec.read_log(record['log'])) != record['sha256']):
        raise RuntimeError('COHERENT_COMMAND_EVIDENCE_MISMATCH')


def run(command, cwd, timeout, log, absolute_deadline=None):
    verify_dependency()
    command = list(map(str, command)); log = Path(log)
    receipt = soc_exec.run_owned(command, cwd, log, timeout, absolute_deadline=absolute_deadline)
    record = {'command': command, 'cwd': str(cwd), 'log': str(log),
              'exit_code': receipt['exit_code'],
              'timed_out': receipt.get('error') in ('COMMAND_DEADLINE', 'ROOT_EXIT_WITH_ACTIVE_DESCENDANT'),
              'native_receipt': receipt,
              'process_tree_complete': receipt['process_complete'],
              'infrastructure_failure': not native_complete(receipt),
              'persistence_complete': False}
    try:
        data = soc_exec.read_log(log) if log.exists() else b''
        record['sha256'] = sha(data)
        sidecar = log.with_name(log.name + '.receipt.json')
        soc_exec.save_json(sidecar, record)
        record.update(receipt_path=str(sidecar),
                      receipt_sha256=sha(soc_exec.read_log(sidecar)),
                      persistence_complete=True)
        return record, data.decode('utf-8', errors='replace')
    except Exception as exc:
        record.update(infrastructure_failure=True, persistence_error=repr(exc))
        print('COHERENT_COMMAND_EVIDENCE_FAILURE ' + json.dumps(record), flush=True)
        raise


def validate_candidate(candidate, log, expected_revision, selected, expected_inputs):
    import re
    names = [x['name'] for x in json.loads((ROOT / 'verification/coherent_uvm/inventory.json').read_bytes())['required_substeps']]
    required = selected or names
    if candidate.get('source_revision') != expected_revision or candidate.get('input_sha256') != expected_inputs:
        raise RuntimeError('COHERENT_CANDIDATE_SOURCE_MISMATCH')
    if candidate.get('expected_inventory') != names or candidate.get('required_selected') != required:
        raise RuntimeError('COHERENT_CANDIDATE_INVENTORY')
    if [x.get('name') for x in candidate.get('suites', [])] != required:
        raise RuntimeError('COHERENT_CANDIDATE_CASES')
    if candidate.get('aggregate_exit_code') != 0 or not all(x.get('status') == 'PASS' for x in candidate['suites']):
        raise RuntimeError('COHERENT_REQUIRED_RESULT_FAILED')
    if candidate.get('milestone_pass') is not (selected is None):
        raise RuntimeError('COHERENT_MILESTONE_SCOPE')
    for key in ('environment_inputs_unchanged', 'environment_clean_after_execution', 'vendor_inputs_unchanged', 'within_global_budget'):
        if candidate.get(key) is not True: raise RuntimeError('COHERENT_PRESERVATION_' + key)
    if candidate.get('infrastructure_blocker'): raise RuntimeError('COHERENT_INFRASTRUCTURE_BLOCKED')
    for record in candidate.get('command_attempts', []): validate_retained_command(record)
    if not candidate.get('command_attempts'): raise RuntimeError('COHERENT_COMMAND_RECEIPTS_MISSING')
    kinds = {x['kind'] for x in json.loads((ROOT / 'verification/coherent_uvm/inventory.json').read_bytes())['required_substeps'] if x['name'] in required}
    if kinds & {'functional', 'fault', 'portable'}:
        lock = json.loads((ROOT/'verification/coherent_uvm/sources.json').read_bytes())
        actual = candidate.get('source_lock', {})
        if (actual.get('observed_revision') != lock['revision']
                or actual.get('execution_files_sha256') != lock['execution_sha256']
                or actual.get('clean_after_execution') is not True):
            raise RuntimeError('COHERENT_CANDIDATE_DUT_LOCK')
    for suite in candidate['suites']:
        for record in suite.get('commands', []): validate_retained_command(record)
        if suite.get('kind') == 'fault':
            for record in suite['child_result']['command_attempts']: validate_retained_command(record)
    marker = ('COHERENT_AGGREGATE_RESULT run=' + candidate['run_id'] + ' required=' + str(len(required))
              + ' passed=' + str(len(required)) + ' exit=0 milestone_pass=' + str(selected is None).lower())
    if [line for line in log.splitlines() if line.startswith('COHERENT_AGGREGATE_RESULT')] != [marker]:
        raise RuntimeError('COHERENT_AGGREGATE_MARKER')
    return True


def accept_coherent_qualification(directory, revision):
    from qualify_coherent_execution import NAMES
    result, outer, observed = execution_evidence.load_bundle(directory)
    if (result.get('status') != 'PASS' or result.get('source_revision') != revision
            or result.get('input_sha256') != input_hashes()
            or [x.get('name') for x in result.get('cases', [])] != NAMES
            or not all(x.get('status') == 'PASS' for x in result['cases'])
            or result.get('counts') != {'PASS': len(NAMES), 'FAIL': 0, 'NOT RUN': 0}
            or not result.get('executor_qualification')):
        raise RuntimeError('COHERENT_EXECUTION_QUALIFICATION_REJECTED')
    return {'source_revision': revision, 'cases': len(NAMES),
            'candidate_sha256': observed['candidate_sha256'],
            'controller_sha256': observed['controller_sha256'],
            'observation_sha256': sha(soc_exec.read_log(Path(directory) / 'observation.json'))}

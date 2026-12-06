"""Qualification provenance and a finite, externally observed acceptance boundary.

Worker and controller JSON are candidates. A separate caller observes controller
exit/containment and its post-finalization marker. Its receipt describes completed
facts, not completion of its own write. A later consumer reads and validates the
entire bundle; no report alone, including observation.json, authorizes PASS.
"""
import hashlib
import json
from pathlib import Path
import re
import sys

SCHEMA = 'soc-execution-evidence-v1'
ROOT = Path(__file__).resolve().parents[1]
INPUTS = ['scripts/soc_exec.py', 'scripts/soc_runner.py',
          'scripts/qualify_soc_exec.py', 'scripts/execution_evidence.py',
          'scripts/acceptance_controls.py', 'scripts/qualification_inventory.json',
          'scripts/observe_execution.py', 'scripts/run_checker_response_order.py']


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inventory():
    return json.loads((ROOT / 'scripts/qualification_inventory.json').read_text())['cases']


def provenance(session, root=ROOT):
    head = session.command('evidence-head', ['git', '--no-optional-locks', '-C', str(root), 'rev-parse', 'HEAD'], session.out, 15).strip()
    dirty = session.command('evidence-clean', ['git', '--no-optional-locks', '-C', str(root), 'status', '--porcelain'], session.out, 15).strip()
    if not re.fullmatch('[0-9a-f]{40}', head) or dirty:
        raise RuntimeError('QUALIFICATION_SOURCE_NOT_CLEAN')
    return {'revision': head, 'inputs': {p: sha((root / p).read_bytes()) for p in INPUTS},
            'python': {'version': sys.version, 'sha256': sha(Path(sys.executable).read_bytes())}}


def require(ok, code):
    if not ok:
        raise RuntimeError(code)


def complete(receipt):
    return (receipt.get('status') == 'COMPLETE' and receipt.get('process_complete') is True
            and receipt.get('exit_code') == 0 and not receipt.get('unresolved_owned')
            and bool(receipt.get('owned')) and all(x.get('wait') == 0 for x in receipt['owned']))


def validate_records(candidate, controller, observation, expected, names):
    require(candidate.get('provenance') == expected, 'QUALIFICATION_PROVENANCE_MISMATCH')
    require(candidate.get('inventory') == names and candidate.get('complete_inventory') is True,
            'QUALIFICATION_INVENTORY_MISMATCH')
    cases = candidate.get('cases', [])
    require([c.get('name') for c in cases] == names, 'QUALIFICATION_CASE_NAMES_MISMATCH')
    require(all(c.get('status') == 'PASS' for c in cases), 'QUALIFICATION_CASE_OUTCOME_FAILED')
    require(candidate.get('counts') == {'PASS': len(names), 'FAIL': 0, 'NOT RUN': 0}, 'QUALIFICATION_COUNTS_MISMATCH')
    require(candidate.get('status') == 'PASS' and candidate.get('acceptance') == 'CANDIDATE_ONLY', 'QUALIFICATION_CANDIDATE_INVALID')
    require(controller.get('acceptance') == 'CANDIDATE_ONLY' and complete(controller.get('worker', {})), 'QUALIFICATION_WORKER_FAILED')
    require(observation is not None and observation.get('schema') == SCHEMA, 'QUALIFICATION_OBSERVATION_MISSING')
    require(complete(observation.get('controller', {})), 'QUALIFICATION_ENCLOSING_EXECUTION_FAILED')


def marker(candidate_hash, controller_hash):
    return 'EXECUTION_FINALIZED candidate_sha256=' + candidate_hash + ' controller_sha256=' + controller_hash


class BundleError(RuntimeError):
    """Classify the attempted bundle operation without guessing its OS cause."""
    def __init__(self, code, member, operation, cause):
        self.details = {'code': code, 'member': member, 'operation': operation,
                        'cause': {'type': type(cause).__module__ + '.' + type(cause).__name__,
                                  'message': str(cause), 'repr': repr(cause)},
                        'observations': list(getattr(cause, 'observations', []))}
        # Only expose fields actually supplied by this exception. In particular,
        # bounded_io's wrapper does not retain the original OS errno/type as
        # structured fields; its original repr remains in message/observations.
        for field in ('errno', 'winerror', 'filename', 'lineno', 'colno', 'pos'):
            if hasattr(cause, field): self.details['cause'][field] = getattr(cause, field)
        super().__init__(json.dumps(self.details, sort_keys=True))


def load_bundle(directory):
    from soc_exec import read_log, FinalizationError
    directory = Path(directory)
    blobs = {}
    for member in ('results.json', 'outer.json', 'observation.json', 'controller.log'):
        try:
            blobs[member] = read_log(directory / member)
        except Exception as exc:
            code = ('BUNDLE_READ_TIMEOUT' if isinstance(exc, FinalizationError)
                    and str(exc) == 'FINALIZATION_UNCONFIRMED' else 'BUNDLE_READ_FAILED')
            raise BundleError(code, member, 'read', exc) from exc
    parsed = []
    for member in ('results.json', 'outer.json', 'observation.json'):
        try:
            parsed.append(json.loads(blobs[member]))
        except Exception as exc:
            raise BundleError('BUNDLE_PARSE_FAILED', member, 'parse_json', exc) from exc
    candidate, controller, observation = parsed
    require(observation.get('schema') == SCHEMA, 'EXECUTION_OBSERVATION_SCHEMA')
    require(observation.get('candidate_sha256') == sha(blobs['results.json']) and
            observation.get('controller_sha256') == sha(blobs['outer.json']) and
            observation.get('controller_log_sha256') == sha(blobs['controller.log']), 'EXECUTION_BUNDLE_HASH_MISMATCH')
    require(controller.get('candidate_sha256') == sha(blobs['results.json']), 'EXECUTION_CANDIDATE_HASH_MISMATCH')
    line = marker(sha(blobs['results.json']), sha(blobs['outer.json']))
    require(blobs['controller.log'].decode(errors='replace').splitlines().count(line) == 1, 'EXECUTION_FINALIZATION_MARKER_MISSING')
    require(complete(observation.get('controller', {})), 'EXECUTION_ENCLOSING_FAILED')
    require(complete(controller.get('worker', {})), 'EXECUTION_WORKER_FAILED')
    return candidate, controller, observation


def accept_qualification(directory, expected):
    candidate, controller, observed = load_bundle(directory)
    validate_records(candidate, controller, observed, expected, inventory())
    return {'revision': expected['revision'], 'cases': len(inventory()),
            'candidate_sha256': observed['candidate_sha256'],
            'controller_sha256': observed['controller_sha256'],
            'observed_controller_exit': observed['controller']['exit_code']}


def finalize_controller(out, report, candidate_path):
    from soc_exec import save_json, read_log
    report['acceptance'] = 'CANDIDATE_ONLY'
    try:
        report['candidate_sha256'] = sha(read_log(candidate_path))
    except Exception:
        if report.get('outer_exit') == 0: raise
        report['candidate_sha256'] = None
    save_json(out / 'outer.json', report)
    # This marker is emitted only AFTER bounded write/flush/fsync/close and ACK.
    if report.get('outer_exit') == 0:
        print(marker(report['candidate_sha256'], sha(read_log(out / 'outer.json'))), flush=True)


def observe(command, cwd, out, budget):
    """One existing native enclosure; no recursive observer or self-ack file."""
    from soc_exec import run_owned, save_json, read_log
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    receipt = run_owned(command, cwd, out / 'controller.log', budget)
    observed = {'schema': SCHEMA, 'controller': receipt,
                'meaning': 'actual completed controller observation; this file does not certify its own write'}
    try:
        for path, key in [('results.json', 'candidate_sha256'), ('outer.json', 'controller_sha256'), ('controller.log', 'controller_log_sha256')]:
            observed[key] = sha(read_log(out / path))
        save_json(out / 'observation.json', observed)
        candidate, controller, _ = load_bundle(out)
        require(candidate.get('status') == 'PASS' and controller.get('outer_exit') == 0, 'EXECUTION_REQUIRED_RESULT_FAILED')
        print('OBSERVED_EXECUTION_PASS', flush=True)
        return 0
    except Exception as exc:
        print('OBSERVED_EXECUTION_FAIL ' + str(exc), flush=True)
        return 1

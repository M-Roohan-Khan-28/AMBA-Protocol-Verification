"""COHERENT controller; reuse the pinned executor's unchanged external acceptance."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
from coherent_execution import (ROOT, VENDOR, soc_exec, execution_evidence, input_hashes,
                           verify_dependency, validate_candidate)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--expected-env-sha', required=True)
    p.add_argument('--select', nargs='+')
    p.add_argument('--qualification-json', type=Path)
    p.add_argument('--qualify', action='store_true')
    p.add_argument('--executor-qualification', type=Path)
    p.add_argument('--controller', action='store_true', help=argparse.SUPPRESS)
    p.add_argument('--absolute-deadline', type=float, help=argparse.SUPPRESS)
    return p


def controller(a):
    out = a.output.resolve()
    summary = {'status': 'FAIL', 'outer_exit': 1, 'worker_exit': None,
               'acceptance': 'CANDIDATE_ONLY', 'error': None}
    candidate_path = out / 'results.json'
    try:
        if a.absolute_deadline is None or a.absolute_deadline <= time.monotonic():
            raise RuntimeError('COHERENT_ENCLOSING_DEADLINE_REQUIRED')
        verify_dependency()
        expected_inputs = input_hashes()
        command = [sys.executable, '-B']
        if a.qualify:
            if not a.executor_qualification: raise RuntimeError('EXECUTOR_QUALIFICATION_REQUIRED')
            command += [str(ROOT/'scripts/qualify_coherent_execution.py'), '--output', str(out/'worker'),
                        '--expected-env-sha', a.expected_env_sha,
                        '--executor-qualification', str(a.executor_qualification)]
        else:
            if not a.qualification_json: raise RuntimeError('COHERENT_EXECUTION_QUALIFICATION_REQUIRED')
            from coherent_execution import accept_coherent_qualification
            summary['execution_qualification'] = accept_coherent_qualification(a.qualification_json, a.expected_env_sha)
            command += [str(ROOT/'scripts/run_coherent_uvm.py'), '--output', str(out/'worker'),
                        '--expected-env-sha', a.expected_env_sha,
                        '--execution-qualification', str(a.qualification_json),
                        '--absolute-deadline', str(a.absolute_deadline - 15)]
            if a.select: command += ['--select', *a.select]
        receipt = soc_exec.run_owned(command, ROOT, out/'worker.log', 180 if a.qualify else 3600,
                                    absolute_deadline=a.absolute_deadline - 15)
        summary['worker'] = receipt; summary['worker_exit'] = receipt['exit_code']
        if not execution_evidence.complete(receipt): raise RuntimeError('COHERENT_WORKER_NOT_ACCEPTED')
        candidate = json.loads(soc_exec.read_log(out/'worker/results.json'))
        log = soc_exec.read_log(out/'worker.log').decode('utf-8', errors='replace')
        if a.qualify:
            from qualify_coherent_execution import NAMES
            if (candidate.get('status') != 'PASS' or candidate.get('source_revision') != a.expected_env_sha
                    or candidate.get('input_sha256') != expected_inputs
                    or [x['name'] for x in candidate['cases']] != NAMES
                    or candidate['counts'] != {'PASS': len(NAMES), 'FAIL': 0, 'NOT RUN': 0}
                    or not all(x['status']=='PASS' for x in candidate['cases'])
                    or log.splitlines().count('COHERENT_EXECUTION_QUALIFICATION_PASS checks='+str(len(NAMES))) != 1):
                raise RuntimeError('COHERENT_EXECUTION_QUALIFICATION_FAILED')
        else:
            inventory = json.loads((ROOT/'verification/coherent_uvm/inventory.json').read_bytes())['required_substeps']
            selected = [x['name'] for x in inventory if x['name'] in a.select] if a.select else None
            validate_candidate(candidate, log, a.expected_env_sha, selected, expected_inputs)
        if input_hashes() != expected_inputs: raise RuntimeError('COHERENT_INPUTS_CHANGED')
        soc_exec.save_json(candidate_path, candidate)
        summary.update(status='PASS', outer_exit=0)
    except Exception as exc:
        summary['error'] = repr(exc)
        print('COHERENT_CONTROLLER_FAILED ' + repr(exc), flush=True)
        # Preserve any readable worker candidate as FAIL; never fabricate a
        # native exit, completion or missing test outcome.
        if not candidate_path.exists():
            soc_exec.save_json(candidate_path, {'status':'FAIL','error':repr(exc),
                               'worker_candidate':str(out/'worker/results.json')})
    execution_evidence.finalize_controller(out, summary, candidate_path)
    return summary['outer_exit']


def main():
    a = parser().parse_args()
    os.environ.update(PYTHONDONTWRITEBYTECODE='1', PYTHONOPTIMIZE='0',
                      GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1')
    if sys.flags.optimize: raise RuntimeError('PYTHONOPTIMIZE_MUST_BE_ZERO')
    if a.controller: return controller(a)
    verify_dependency()
    budget = 180 if a.qualify else 3600
    deadline = time.monotonic() + budget
    command = [sys.executable, '-B', str(Path(__file__).resolve()), *sys.argv[1:],
               '--controller', '--absolute-deadline', str(deadline)]
    return execution_evidence.observe(command, ROOT, a.output, budget)


if __name__ == '__main__':
    try: sys.exit(main())
    except Exception as exc:
        print('COHERENT_OWNED_EXECUTION_FAILED ' + repr(exc), flush=True)
        sys.exit(1)

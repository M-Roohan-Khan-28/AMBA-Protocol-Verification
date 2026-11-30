"""One bounded, real AMBA prerequisite-negative control; no simulator permitted."""
import argparse
import hashlib
import json
from pathlib import Path
import sys


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--soc-root', type=Path, required=True)
    p.add_argument('--qualification', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    soc, out = a.soc_root.resolve(), a.output.resolve()
    sys.path.insert(0, str(soc / 'scripts'))
    from soc_exec import Session, bounded_io, save_json, read_log
    from execution_evidence import provenance, accept_qualification, observe
    from run_rv32_uvm import ROOT, SOC_REVISION, BUDGET
    bounded_io(lambda: out.mkdir(parents=True, exist_ok=False))
    result = {'status': 'FAIL', 'kind': 'real production loader and AMBA entry point',
              'error': None, 'simulator_launches': None, 'parent_exit': 1}
    try:
        session = Session(out, BUDGET)
        expected = provenance(session, soc)
        if expected['revision'] != SOC_REVISION: raise RuntimeError('CONTROL_SOURCE_LOCK_MISMATCH')
        result['valid_bundle'] = accept_qualification(a.qualification, expected)
        result['amba_revision'] = session.command('amba-head', ['git', '--no-optional-locks', '-C', str(ROOT), 'rev-parse', 'HEAD'], out, 15).strip()
        if session.command('amba-clean', ['git', '--no-optional-locks', '-C', str(ROOT), 'status', '--porcelain'], out, 15).strip():
            raise RuntimeError('CONTROL_SOURCE_NOT_CLEAN')
        result['input_hashes'] = {f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                                  for f in (Path(__file__), ROOT / 'scripts/run_rv32_uvm.py')}
        incomplete = out / 'incomplete'; incomplete.mkdir()
        # New disposable bundle. Never alter the actual successful qualification.
        for member in ('results.json', 'outer.json'):
            (incomplete / member).write_bytes(read_log(a.qualification / member))
        child = out / 'child'
        command = [sys.executable, '-B', str(ROOT / 'scripts/run_rv32_uvm.py'),
                   '--soc-root', str(soc), '--output', str(child), '--existing-output',
                   '--qualification-json', str(incomplete / 'results.json')]
        code = observe(command, ROOT, child, BUDGET)
        data = json.loads(read_log(child / 'results.json'))
        outer = json.loads(read_log(child / 'outer.json'))
        observed = json.loads(read_log(child / 'observation.json'))
        result.update(observed_wrapper_exit=code, worker_exit=outer['worker_exit'],
                      controller_exit=observed['controller']['exit_code'],
                      diagnostic=data.get('error_detail'), cases=data['suites'],
                      commands=[c['label'] for c in data['commands']])
        d = result['diagnostic']
        assert d and (d['code'], d['member'], d['operation']) == ('BUNDLE_READ_FAILED', 'observation.json', 'read'), d
        assert 'FileNotFoundError' in d['cause']['message'] and d['observations'], d
        assert code == 1 and outer['worker_exit'] == 1 and observed['controller']['exit_code'] == 1
        for receipt in (outer['worker'], observed['controller']):
            assert receipt['status'] == 'COMPLETE' and receipt['process_complete'] and not receipt['unresolved_owned']
            assert receipt['owned'] and all(x['wait'] == 0 for x in receipt['owned'])
        assert data['status'] == 'FAIL' and data['counts'] == {'PASS': 0, 'FAIL': 0, 'NOT RUN': 2}
        assert data['suites'] == [{'name': n, 'status': 'NOT RUN'} for n in ('uvm_sva_legal', 'uvm_sva_expected_negative')]
        assert result['commands'] == ['evidence-head', 'evidence-clean']
        result.update(status='PASS', simulator_launches=0, process_complete=True, parent_exit=0)
    except Exception as exc:
        result['error'] = repr(exc)
    save_json(out / 'CONTROL.json', result)
    print('PREREQUISITE_CONTROL_' + result['status'], flush=True)
    return result['parent_exit']


if __name__ == '__main__':
    try: sys.exit(main())
    except Exception as exc:
        print('PREREQUISITE_CONTROL_FAIL ' + repr(exc), flush=True)
        sys.exit(1)

"""Synthetic receipt controls for journal-group accounting, no child launches."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--amba', type=Path, required=True)
    p.add_argument('--soc', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(exist_ok=False)
    sys.path.insert(0, str(a.soc / 'scripts'))
    import soc_exec
    spec = importlib.util.spec_from_file_location(
        'journal_accounting_subject', a.amba / 'scripts/qualify_rv32_controller.py')
    subject = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(subject)
    originals = (soc_exec.run_owned, soc_exec.read_log, soc_exec.save_json, sys.argv)
    results = []
    try:
        for name, receipt, marker, expected in (
            ('journal_native_nonzero', {'status': 'COMPLETE', 'process_complete': True,
             'exit_code': 7, 'unresolved_owned': [], 'error': None}, True, 'FAIL'),
            ('journal_log_finalization_incomplete', {'status': 'FAIL', 'process_complete': True,
             'exit_code': 0, 'unresolved_owned': [], 'error': 'FINALIZATION_UNCONFIRMED'},
             True, 'INCOMPLETE'),
            ('journal_missing_marker', {'status': 'COMPLETE', 'process_complete': True,
             'exit_code': 0, 'unresolved_owned': [], 'error': None}, False, 'FAIL'),
        ):
            out = a.output / name
            calls = []
            saved = []
            def controlled_run(argv, cwd, log, seconds):
                calls.append(list(argv))
                assert len(calls) == 1, 'dependent launch attempted'
                group = out / 'existing-journal-controls'
                group.mkdir()
                (group / 'qualification.json').write_text(json.dumps({
                    'control_data': 'SYNTHETIC_REPORTING_ONLY', 'qualifier_exit': 0,
                    'counts': {'PASS': 4, 'FAIL': 0, 'NOT RUN': 0}}), encoding='utf-8')
                return dict(receipt)
            soc_exec.run_owned = controlled_run
            soc_exec.read_log = lambda path: b'JOURNAL_QUALIFICATION_PASS' if marker else b''
            soc_exec.save_json = lambda path, record: saved.append(record)
            sys.argv = [str(a.amba / 'scripts/qualify_rv32_controller.py'),
                        '--soc-root', str(a.soc), '--qualification-dir', str(a.output),
                        '--output', str(out)]
            code = subject.main()
            report = saved[0]
            row = report['modes']['existing_journal_controls']
            expected_counts = {'PASS': 0, 'FAIL': int(expected == 'FAIL'),
                               'INCOMPLETE': int(expected == 'INCOMPLETE'), 'NOT RUN': 4}
            ok = (code == 1 and row['status'] == expected and
                  row['controller_receipt'] == receipt and report['counts'] == expected_counts
                  and len(calls) == 1)
            results.append({'name': name, 'status': 'PASS' if ok else 'FAIL',
                            'synthetic_receipt': receipt, 'observed_counts': report['counts'],
                            'subject_exit': code, 'native_child_launches': 0,
                            'required_diagnostic': 'EXISTING_JOURNAL_CONTROLS_FAILED',
                            'failures': report['failures']})
            if not ok:
                break
    finally:
        soc_exec.run_owned, soc_exec.read_log, soc_exec.save_json, sys.argv = originals
    code = 0 if len(results) == 3 and all(r['status'] == 'PASS' for r in results) else 1
    record = {'schema': 'rv32-journal-accounting-controls-v1',
              'authority': 'SYNTHETIC_REPORTING_ONLY', 'cases': results, 'exit': code}
    with (a.output / 'accounting.json').open('x', encoding='utf-8', newline='\n') as f:
        json.dump(record, f, indent=2)
        f.write('\n')
    print('JOURNAL_ACCOUNTING_CONTROLS ' + json.dumps({
        'PASS': sum(r['status'] == 'PASS' for r in results), 'exit': code}), flush=True)
    return code


if __name__ == '__main__':
    raise SystemExit(main())

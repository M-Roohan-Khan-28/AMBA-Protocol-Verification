"""Measure only legacy JSON reporting on retained data; never launch fixtures.

An enclosing owned-job guard must enforce the hard wall-clock bound: synchronous
Windows write_text/readback cannot be interrupted safely by this process itself.
The internal budget only suppresses subsequent benchmark operations.
"""
import ast
import datetime
import hashlib
import json
import os
from pathlib import Path
import sys
import time


ROOT = Path(__file__).resolve().parents[1]
PRIOR = ROOT.parent / 'persistence-261129-7a9c21'
SOURCE = PRIOR / 'candidate-lifecycle' / 'results.json'
QUALIFIER = PRIOR / 'repo' / 'scripts' / 'qualify_process_lifecycle.py'
OUTPUT = ROOT / 'report-cost'
PREFIXES = (1, 12, 19, 20, 21, 22, 23)
BUDGET_SECONDS = 90.0


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def main():
    begun = time.monotonic()
    deadline = begun + BUDGET_SECONDS
    source_bytes = SOURCE.read_bytes()
    qualifier_bytes = QUALIFIER.read_bytes()
    tree = ast.parse(qualifier_bytes)
    legacy_node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'write_json')
    expected_node = ast.parse("def write_json(path, value):\n    Path(path).write_text(json.dumps(value, indent=2) + '\\n', encoding='utf-8')\n").body[0]
    if ast.dump(legacy_node, include_attributes=False) != ast.dump(expected_node, include_attributes=False):
        raise ValueError('LEGACY_WRITE_SEMANTICS_CHANGED')
    retained = json.loads(source_bytes)
    if len(retained['cases']) != 23 or len(retained['expected_fixtures']) != 24:
        raise ValueError('UNEXPECTED_RETAINED_PARTIAL_INVENTORY')
    if [c['status'] for c in retained['cases']] != ['PASS'] * 18 + ['FAIL'] + ['NOT RUN'] * 4:
        raise ValueError('UNEXPECTED_RETAINED_PARTIAL_STATUSES')
    if OUTPUT.exists():
        raise FileExistsError('Fresh dedicated report-cost directory required')
    OUTPUT.mkdir()
    report = {
        'scope': 'Reporting-only benchmark; no fixture, simulator, process-lifecycle or Git command execution',
        'started_utc': utc(), 'python_version': sys.version,
        'source': str(SOURCE), 'source_sha256': digest(source_bytes),
        'source_bytes': len(source_bytes), 'qualifier_source': str(QUALIFIER),
        'qualifier_sha256': digest(qualifier_bytes),
        'legacy_function': ast.get_source_segment(qualifier_bytes.decode('utf-8-sig'), legacy_node),
        'prefix_case_counts': list(PREFIXES),
        'reconstruction': 'First, middle, last executed and four suppressed prefixes reconstructed from the retained 23-case partial object; not newly executed qualification results',
        'budget_seconds': BUDGET_SECONDS,
        'hard_bound': 'Must be supplied by independent enclosing owned-job guard; internal deadline gates subsequent operations only',
        'write_semantics': 'Exact legacy json.dumps(indent=2) + newline, then Path.write_text(encoding=utf-8); native newline translation, no new fsync/flush policy',
        'operations': [], 'status': 'FAIL', 'exit_code': 1,
    }

    def check_budget():
        if time.monotonic() >= deadline:
            raise TimeoutError('REPORT_COST_BUDGET_EXHAUSTED')

    def measure(label, filename, value):
        check_budget()
        row = {'label': label, 'path': filename, 'case_count': len(value['cases']),
               'started_seconds': time.monotonic() - begun}
        t = time.perf_counter()
        serialized = json.dumps(value, indent=2) + '\n'
        row['serialization_seconds'] = time.perf_counter() - t
        row['logical_utf8_bytes'] = len(serialized.encode('utf-8'))
        check_budget()
        t = time.perf_counter()
        # Deliberate repeated writes affect this NEW benchmark file only.
        characters = (OUTPUT / filename).write_text(serialized, encoding='utf-8')
        row['write_text_seconds'] = time.perf_counter() - t
        row['characters_returned'] = characters
        t = time.perf_counter()
        captured = (OUTPUT / filename).read_bytes()
        captured_sha256 = digest(captured)
        row['readback_hash_seconds'] = time.perf_counter() - t
        row['captured_bytes'] = len(captured)
        row['sha256'] = captured_sha256
        row['readback_matches_native_newline_translation'] = captured == serialized.replace('\n', os.linesep).encode('utf-8')
        row['finished_seconds'] = time.monotonic() - begun
        report['operations'].append(row)
        print('REPORT_COST_OPERATION ' + json.dumps(row, sort_keys=True), flush=True)
        if not row['readback_matches_native_newline_translation']:
            raise ValueError('REPORT_COST_READBACK_DIFFERS')
        check_budget()

    try:
        for count in PREFIXES:
            measure('legacy-prefix-' + str(count), 'legacy-results.json', dict(retained, cases=retained['cases'][:count]))
        measure('one-full-retained-object', 'one-full-results.json', retained)
        report.update(status='PASS', exit_code=0)
    except Exception as exc:
        report['diagnostic'] = type(exc).__name__ + ': ' + str(exc)
    finally:
        rows = report['operations']
        prefix_rows = [r for r in rows if r['label'].startswith('legacy-prefix-')]
        single_rows = [r for r in rows if r['label'] == 'one-full-retained-object']
        report['legacy_subset_totals'] = {
            'completed_operations': len(prefix_rows),
            **{key: sum(r[key] for r in prefix_rows) for key in
               ('serialization_seconds', 'write_text_seconds', 'readback_hash_seconds', 'captured_bytes')},
        }
        report['single_full_operation'] = single_rows[0] if single_rows else None
        report['finished_utc'] = utc()
        report['elapsed_seconds_before_summary_write'] = time.monotonic() - begun
        report['limitations'] = [
            'This measures a fresh bounded subset on this invocation, not the historical writer durations.',
            'The complete original sequence is not replayed; no fixture execution time is included.',
            'Readback/hash costs are separately measured and were not part of legacy write_json.',
            'The same benchmark output file is deliberately rewritten for the prefix measurements; final contents retain only the last completed prefix.',
            'No inference of USB, filesystem, fsync, scheduler or optimizer causality follows from these timings.',
            'The final benchmark summary write is outside the measured legacy operations; outer guard remains authoritative for actual exit and completion.',
        ]
        (OUTPUT / 'measurement.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print('REPORT_COST_' + report['status'] + ' operations=' + str(len(rows)) +
              ' exit=' + str(report['exit_code']), flush=True)
    return report['exit_code']


if __name__ == '__main__':
    sys.exit(main())

"""Copy only scoped logs/results/captures; do not archive simulator libraries."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--task', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--run', required=True)
    p.add_argument('--include', nargs='*', default=[])
    a = p.parse_args()
    result = json.loads((a.task / a.run / 'results.json').read_text(encoding='utf-8'))
    assert result['status'] == 'PASS' and result['counts'] == {'PASS': 25, 'FAIL': 0, 'INCOMPLETE': 0, 'NOT RUN': 0}
    a.output.mkdir(parents=True, exist_ok=False)
    (a.output / '.gitattributes').write_text('** -text\n', encoding='ascii')
    copies = []
    for item in [a.run, *a.include]:
        src = a.task / item
        paths = [src] if src.is_file() else sorted(src.rglob('*'))
        for f in paths:
            if not f.is_file():
                continue
            rel = f.relative_to(a.task)
            if any(x in ('build', 'work', '__pycache__', '.git', 'tmp') for x in rel.parts):
                continue
            if f.suffix.lower() not in ('.log', '.json', '.jsonl', '.vcd', '.svg', '.txt', '.md', '.py', '.sv', '.hex'):
                continue
            dest = a.output / 'raw' / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, dest)
            assert digest(f) == digest(dest)
            copies.append({'source': str(f), 'report_path': dest.relative_to(a.output).as_posix(),
                           'bytes': f.stat().st_size, 'sha256': digest(dest)})
    (a.output / 'RAW_COPY_MAP.json').write_text(json.dumps(copies, indent=2) + '\n', encoding='utf-8')
    table = []
    for s in result['suites']:
        row = {'name': s['name'], 'kind': s['kind'], 'status': s['status'], 'result': s.get('result')}
        table.append(row)
    (a.output / 'RESULTS.json').write_text(json.dumps({
        'source_revision': result['amba_revision'], 'soc_lock': result['source_lock'],
        'seed': result['seed'], 'simulator_version': result['simulator_version'],
        'counts': result['counts'], 'input_hashes_unchanged': result['input_hashes_unchanged'],
        'suites': table, 'coverage': 'NOT RUN', 'randomization': 'NOT RUN',
        'original_advanced_ALU_APB': 'NOT RUN'}, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'copied_files': len(copies), 'copied_bytes': sum(x['bytes'] for x in copies)}))


if __name__ == '__main__':
    main()

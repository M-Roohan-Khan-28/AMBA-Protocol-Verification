"""One assertion top with unchanged checking and a single 120-second vsim cap."""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--amba', type=Path, required=True)
    p.add_argument('--soc', type=Path, required=True)
    p.add_argument('--bundle', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(exist_ok=False)
    sys.path[:0] = [str(a.soc / 'scripts'), str(a.amba / 'scripts')]
    import soc_exec
    from execution_evidence import provenance, accept_qualification
    spec = importlib.util.spec_from_file_location('assertion_subject', a.amba / 'scripts/run_rv32_soc.py')
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    original_identity = soc_exec.identity
    query_image = soc_exec.K.QueryFullProcessImageNameW
    query_image.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                           ctypes.POINTER(wintypes.DWORD)]
    query_image.restype = wintypes.BOOL
    roles = {}

    def observed_identity(handle):
        ident = original_identity(handle)
        key = (ident['pid'], ident['creation_filetime'])
        if key not in roles:
            buffer = ctypes.create_unicode_buffer(32768)
            size = wintypes.DWORD(len(buffer))
            entered = time.monotonic()
            ok = bool(query_image(handle, 0, buffer, ctypes.byref(size)))
            returned = time.monotonic()
            error = 0 if ok else ctypes.get_last_error()
            roles[key] = {**ident, 'image_query_entered': entered,
                          'image_query_returned': returned, 'image_api_success': ok,
                          'image_error': error, 'image': buffer.value if ok else None}
        return ident

    class DiagnosticSession(soc_exec.Session):
        def command(self, label, argv, cwd, seconds, allowed=(0,), required=(), forbidden=()):
            if label == 'assertion_qualification':
                assert seconds == 120 == runner.SPEC['simulation_seconds']
                assert 'work.rv32_sva_controls' in argv
                argv = list(argv)
                argv.insert(1, '-stats')
                pos = argv.index('-do') + 1
                argv[pos] = ('onerror {quit -force -code 1}; '
                             'puts SOC_ASSERT_DIAGNOSTIC_LOAD_COMPLETE; '
                             'puts SOC_ASSERT_DIAGNOSTIC_RUN_BEGIN; run -all; '
                             'puts SOC_ASSERT_DIAGNOSTIC_RUN_RETURN; quit -force -code 0')
            return super().command(label, argv, cwd, seconds, allowed, required, forbidden)

    session = DiagnosticSession(a.output, 330)
    before = {'soc': runner.hashes(a.soc, ('rtl', 'tb', 'programs', 'scripts')),
              'amba': runner.hashes(a.amba, ('verification/rv32_uvm',)),
              'runner': sha(a.amba / 'scripts/run_rv32_soc.py')}
    tools = {str(runner.SIM / (name + '.exe')): sha(runner.SIM / (name + '.exe'))
             for name in ('vsim', 'vopt', 'vlog', 'vlib')}
    tools[str(runner.SIM.parent / 'modelsim.ini')] = sha(runner.SIM.parent / 'modelsim.ini')
    uvm = {str(path.relative_to(runner.UVM)): sha(path) for path in sorted(runner.UVM.rglob('*'))
           if path.is_file()}
    report = {'schema': 'rv32-assertion-diagnostic-v1', 'status': 'FAIL',
              'python': sys.executable, 'seed': runner.SPEC['seed'],
              'environment': {k: os.getenv(k) for k in ('TEMP', 'TMP', 'PYTHONDONTWRITEBYTECODE',
                                                       'PYTHONOPTIMIZE', 'MODELSIM')},
              'selected': ['assertion_qualification'], 'global_inventory': [r['name'] for r in runner.SPEC['cases']],
              'stage_seconds': 330, 'simulation_seconds': 120,
              'input_hashes_before': before, 'tools_before': tools, 'uvm_library_hashes': uvm,
              'diagnostic_source_sha256': sha(__file__), 'executor_revision': runner.SPEC['soc_revision'],
              'inventory_sha256': sha(a.amba / 'verification/rv32_uvm/inventory.json'),
              'coverage': 'NOT RUN', 'randomization': 'NOT RUN', 'original_advanced_ALU_APB': 'NOT RUN'}
    soc_exec.identity = observed_identity
    try:
        expected = provenance(session, a.soc)
        report['source_provenance'] = expected
        assert expected['revision'] == runner.SPEC['soc_revision']
        report['reused_qualification'] = accept_qualification(a.bundle, expected)
        report['amba_revision'] = session.command('amba-head',
            ['git', '--no-optional-locks', '-C', str(a.amba), 'rev-parse', 'HEAD'], a.output, 15).strip()
        assert not session.command('amba-clean',
            ['git', '--no-optional-locks', '-C', str(a.amba), 'status', '--porcelain'], a.output, 15).strip()
        report['simulator_version'] = session.command('version',
            [str(runner.SIM / 'vsim.exe'), '-version'], a.output, 15).strip()
        build = runner.compile_design(session, a.soc, a.output)
        report['result'] = runner.simulation(session, a.soc, a.output, build,
                                            {'name': 'assertion_qualification', 'kind': 'assertions'})
        after = {'soc': runner.hashes(a.soc, ('rtl', 'tb', 'programs', 'scripts')),
                 'amba': runner.hashes(a.amba, ('verification/rv32_uvm',)),
                 'runner': sha(a.amba / 'scripts/run_rv32_soc.py')}
        report['input_hashes_after'] = after
        assert before == after, 'INPUTS_CHANGED'
        report['input_hashes_unchanged'] = True
        report['status'] = 'PASS'
    except BaseException as exc:
        report['error'] = {'type': type(exc).__name__, 'message': str(exc)}
    finally:
        soc_exec.identity = original_identity
    report['commands'] = session.commands
    report['process_identities'] = list(roles.values())
    report['stage_finished_at'] = time.monotonic()
    report['counts'] = {'PASS': int(report['status'] == 'PASS'),
                        'FAIL': int(report['status'] != 'PASS'), 'INCOMPLETE': 0, 'NOT RUN': 0}
    report['wrapper_exit'] = 0 if report['status'] == 'PASS' else 1
    soc_exec.save_json(a.output / 'diagnostic.json', report)
    print('ASSERTION_DIAGNOSTIC_RESULT ' + json.dumps({
        'status': report['status'], 'counts': report['counts'],
        'error': report.get('error'), 'wrapper_exit': report['wrapper_exit']}), flush=True)
    return report['wrapper_exit']


if __name__ == '__main__':
    raise SystemExit(main())

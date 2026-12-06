#!/usr/bin/env python3
"""Fail-closed, serial WIDTH=8 deterministic ALU UVM/SVA milestone."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid

from advanced_sim import digest, tool
from alu_execution import (run, command_infrastructure_failed, json_write as persisted_json_write, input_hashes,
                           require_runtime_command, accept_alu_qualification, soc_exec)

SEED = 682016495
DO = 'onerror {quit -force -code 1}; run -all; quit -force -code 0'
GIT_CONTEXT = None
WRITE_GATE = None


def require(condition, message):
    if not condition:
        raise ValueError(message)


class InfrastructureBlocked(ValueError):
    pass


class InfrastructureGate:
    """A failed command/library permanently closes this run's launch gate."""
    def __init__(self):
        self.blocker = None

    def block(self, reason):
        if self.blocker is None:
            self.blocker = str(reason)

    def observe(self, command):
        if command_infrastructure_failed(command):
            self.block('COMMAND_INFRASTRUCTURE_FAILURE: ' + str(command.get('receipt_path', command.get('log'))))

    def check(self):
        if self.blocker is not None:
            raise InfrastructureBlocked(self.blocker)


def require_usable_library(directory):
    """A byte-identical residual lock is still an unusable library."""
    directory = Path(directory)
    if not directory.is_dir():
        raise InfrastructureBlocked('WORK_LIBRARY_MISSING: ' + str(directory))
    locks = [str(p) for p in directory.rglob('*')
             if p.is_file() and (p.name.lower() == '_lockfile' or p.name.lower().endswith(('_lock', '.lock')))]
    if locks:
        raise InfrastructureBlocked('RESIDUAL_WORK_LIBRARY_LOCK: ' + ', '.join(locks))


def git(repo, *args):
    require(GIT_CONTEXT is not None, 'GIT_RECEIPT_CONTEXT_REQUIRED')
    context = GIT_CONTEXT
    context['gate'].check()
    remaining = context['remaining']()
    if remaining <= 0:
        context['gate'].block('GLOBAL_TIMEOUT')
        context['gate'].check()
    context['ordinal'] += 1
    logfile = context['directory'] / ('git-%03d.log' % context['ordinal'])
    record, text = context['invoke'](['git', '--no-optional-locks', '-C', str(repo), *args],
                                     repo, logfile, min(30, remaining))
    context['gate'].check()
    require(record['exit_code'] == 0, 'GIT_FAILURE: ' + text)
    return text.strip()


def json_write(path, value):
    try:
        return persisted_json_write(path, value)
    except Exception as error:
        if WRITE_GATE is not None:
            WRITE_GATE.block('MANDATORY_PERSISTENCE_FAILURE: ' + repr(error))
        raise


def read_result(path):
    try:
        return json.loads(soc_exec.read_log(path))
    except Exception as error:
        if WRITE_GATE is not None: WRITE_GATE.block('REQUIRED_RESULT_READ_FAILURE: ' + repr(error))
        raise


def read_transcript(path):
    try:
        return soc_exec.read_log(path).decode('utf-8', errors='replace')
    except Exception as error:
        if WRITE_GATE is not None: WRITE_GATE.block('REQUIRED_LOG_READ_FAILURE: ' + repr(error))
        raise


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def clean_command(command, log, allow_uvm_fatal=False):
    require(not command_infrastructure_failed(command), 'COMMAND_INFRASTRUCTURE_FAILURE')
    require(command['exit_code'] == 0 and not command['timed_out'], 'TOOL_EXIT_OR_TIMEOUT')
    require(not re.search(r'\*\*\s*(?:Error|Fatal)\b|(?:Errors)\s*:\s*[1-9]|licen[cs]e.*(?:fail|unavailable)|svverification', log, re.I), 'SIMULATOR_DIAGNOSTIC')
    require(not re.search(r'^# UVM_ERROR .*?@|UVM_ERROR\s*:\s*[1-9]', log, re.M), 'UVM_ERROR')
    if not allow_uvm_fatal:
        require(not re.search(r'^# UVM_FATAL .*?@|UVM_FATAL\s*:\s*[1-9]', log, re.M), 'UVM_FATAL')


def required_marker(log, label, exact_pattern, expected):
    """Both all markers of this family and the exact expected marker must agree."""
    markers = re.findall(r'^# ' + re.escape(label) + r'\b.*$', log, re.M)
    if not markers:
        raise ValueError('MISSING_REQUIRED_COMPLETION_MARKER')
    require(len(markers) == 1 and re.findall(exact_pattern, log, re.M) == expected,
            'DUPLICATE_OR_WRONG_COMPLETION_MARKER')


def library_hashes(directory):
    return {p.relative_to(directory).as_posix(): digest(p)
            for p in sorted(Path(directory).rglob('*')) if p.is_file()}


def validate_functional(command, log, row, entry, run_id, *, marker_label='ALU_UVM_PASS'):
    clean_command(command, log)
    require(re.findall(r'^# ALU_RUN_ID (\S+)\s*$', log, re.M) == [run_id], 'RUN_ID_MARKER')
    require(row['run_id'] == run_id and row['case'] == entry['case'], 'RESULT_IDENTITY')
    expected = entry['expected_counts']
    for name in ('generated', 'applied', 'observed', 'checked'):
        require(row[name] == expected['vectors'], 'ACCOUNTING_' + name)
    require(row['comparisons'] == 3 * row['checked'], 'OUTPUT_COMPARISONS')
    for name in ('exhaustive_tuples', 'directed_vectors', 'smoke_vectors', 'intentional_repeats', 'hand_vectors', 'opcode_counts'):
        require(row[name] == expected[name], 'INVENTORY_' + name)
    require(sum(row['opcode_counts']) == row['checked'], 'OPCODE_ACCOUNTING')
    require(row['sva_count'] == 0 and row['sva']['domain'] == row['checked'], 'SVA_SAMPLES')
    require(row['sva']['add'] == row['opcode_counts'][0] and row['sva']['nonadd'] == sum(row['opcode_counts'][1:]), 'SVA_ANTECEDENTS')
    require(row['sva']['opcode_bitmap'] == 255, 'SVA_OPCODE_DOMAIN')
    require(all(row['sva'][x] == row['checked'] for x in ('result','zero','known')), 'SVA_REQUIRED_EXECUTION')
    require(not re.findall(r'^# ALU_SVA_DETECTED ', log, re.M), 'UNEXPECTED_SVA')
    require(sorted(set(re.findall(r'\[Questa UVM\] (QUESTA_UVM-[\d.]+)', log))) == ['QUESTA_UVM-1.2.3'], 'UVM_RUNTIME')
    marker = (r'^# ' + re.escape(marker_label) + ' case=' + re.escape(entry['case']) + ' run=' + re.escape(run_id)
              + r' generated=(\d+) applied=(\d+) observed=(\d+) checked=(\d+) comparisons=(\d+)\s*$')
    required_marker(log, marker_label, marker,
                    [tuple(str(row[x]) for x in ('generated', 'applied', 'observed', 'checked', 'comparisons'))])
    return row


def validate_sva(command, log, entry, run_id):
    clean_command(command, log)
    require(re.findall(r'^# ALU_RUN_ID (\S+)\s*$', log, re.M) == [run_id], 'RUN_ID_MARKER')
    expected = [entry['expected_detection']] if entry['expected_detection'] else []
    require(re.findall(r'^# ALU_SVA_DETECTED (\w+) time=', log, re.M) == expected, 'SVA_DETECTION_SET')
    require(re.findall(r'^# ALU_SVA_CONTROL_PASS name=(\w+) detections=(\d+) run=(\S+)\s*$', log, re.M)
            == [(entry['scenario'], str(len(expected)), run_id)], 'SVA_COMPLETION_MARKER')
    require(len(re.findall(r'^# ALU_SVA_CONTROL_PASS\b.*$', log, re.M)) == 1, 'EXTRA_SVA_COMPLETION')
    counts = re.findall(r'^# ALU_SVA_COUNTS domain=(\d+) result=(\d+) add=(\d+) nonadd=(\d+) zero=(\d+) known=(\d+) opmask=(\w+) run=(\S+)\s*$', log, re.M)
    require(len(counts) == 1 and counts[0][-1] == run_id, 'SVA_COUNT_MARKER')
    actual = dict(zip(('domain', 'result', 'add', 'nonadd', 'zero', 'known'), map(int, counts[0][:6])))
    require(actual == entry['expected_counts'] and counts[0][6].lower() == 'ff', 'SVA_DOMAIN_COUNTS')
    return actual


def validate_fault(entry, outer, child, log, parent, build):
    require(not command_infrastructure_failed(outer) and not child.get('infrastructure_blocker'), 'CHILD_INFRASTRUCTURE_FAILURE')
    require(outer['exit_code'] == 1 and not outer['timed_out'], 'CHILD_WRAPPER_NOT_FAILURE')
    require(child['aggregate_exit_code'] == 1 and child['raw_fault'] and not child['milestone_pass'], 'CHILD_RESULT_STATUS')
    require(child['source_revision'] == parent['source_revision'] and child['input_sha256'] == parent['input_sha256'], 'CHILD_INPUTS')
    require(child['run_id'] == outer['child_run_id'] and child['required_selected'] == [entry['name']], 'CHILD_IDENTITY')
    require(child['environment_inputs_unchanged'] and child['source_lock']['clean_after_execution'], 'CHILD_PRESERVATION')
    require(child['source_lock']['observed_revision'] == parent['source_lock']['observed_revision'] and child['source_lock']['execution_files_sha256'] == parent['source_lock']['execution_files_sha256'], 'CHILD_DUT_LOCK')
    require(child['builds']['uvm']['receipt_sha256'] == build['receipt_sha256'], 'CHILD_BUILD_IDENTITY')
    require(len(child['suites']) == 1, 'CHILD_CASE_COUNT')
    result = child['suites'][0]
    require(result['name'] == entry['name'] and result['status'] == 'FAIL' and len(result['commands']) == 1, 'CHILD_STEP')
    command = result['commands'][0]
    clean_command(command, log, allow_uvm_fatal=True)
    require(Path(command['command'][0]).stem.lower() == 'vsim', 'CHILD_TOOL')
    require(command['command'][-2:] == ['-do', DO], 'CHILD_DO')
    require('+RUN_ID=' + child['run_id'] in command['command'] and '+CASE=smoke' in command['command'], 'CHILD_PLUSARGS')
    require(re.findall(r'^# ALU_RUN_ID (\S+)\s*$', log, re.M) == [child['run_id']], 'CHILD_RUN_ID')
    require(command['command'] == result['expected_command'], 'CHILD_EXACT_COMMAND')
    require('-ini' in command['command'] and 'work.alu_uvm_top' in command['command'], 'CHILD_LIBRARY_MAPPING')
    require(result['modelsim_ini_sha256'] == build['modelsim_ini_sha256'], 'CHILD_INI_IDENTITY')
    require(result['library_before_sha256'] == outer['expected_library_sha256'] and bool(result['library_after_sha256']), 'CHILD_LIBRARY_BYTES')
    require(not re.search(r'ALU_PROGRESS_TIMEOUT|^# ALU_SVA_DETECTED', log, re.M), 'UNRELATED_DETECTION')
    expected_mutation = mutation_receipt(entry, parent['input_sha256'], parent['source_lock'], build)
    require(result['mutation'] == expected_mutation, 'MUTATION_IDENTITY')
    fatals = re.findall(r'^# UVM_FATAL .*?\[(\w+)\]', log, re.M)
    if entry['fault'] == 'missing_marker':
        require(not fatals and result['reason'] == 'MISSING_REQUIRED_COMPLETION_MARKER', 'MISSING_MARKER_CONTROL')
        require(result.get('functional_result') is not None, 'MISSING_MARKER_OTHERWISE_PASS')
        validate_functional(command, log, result['functional_result'], entry, child['run_id'])
    else:
        require(fatals == [entry['expected_fatal']] and result['reason'] == 'UVM_FATAL', 'FAULT_DIAGNOSTIC')
        require(re.findall(r'^# UVM_FATAL\s*:\s*(\d+)\s*$',log,re.M)==['1'], 'FAULT_FATAL_SUMMARY')
        require('ALU_UVM_PASS' not in log, 'FAULT_PREMATURE_PASS')
        require('+FAULT=' + entry['fault'] in command['command'], 'FAULT_CONTROL_ACTIVATION')
    return {'status': 'PASS', 'reason': 'EXACT_EXPECTED_CHILD_FAILURE', 'observed_fatals': fatals,
            'child_wrapper_exit': outer['exit_code'], 'child_run_id': child['run_id'], 'child_result': child}


def mutation_receipt(entry, inputs, lock, build):
    control = {'mechanism': 'isolated test-only control; production RTL unchanged', 'fault': entry['fault'],
               'activated_plusargs': [] if entry['fault'] == 'missing_marker' else ['+FAULT=' + entry['fault']],
               'required_marker_override': entry['fault'] == 'missing_marker', 'execution_input_sha256': inputs,
               'dut_revision': lock['observed_revision'], 'dut_sha256': lock['execution_files_sha256'],
               'compiled_build_receipt_sha256': build['receipt_sha256']}
    return {**control, 'mutation_sha256': canonical_hash(control)}


def main():
    global GIT_CONTEXT, WRITE_GATE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--expected-env-sha', required=True)
    parser.add_argument('--execution-qualification', type=Path)
    parser.add_argument('--absolute-deadline', type=float, help=argparse.SUPPRESS)
    parser.add_argument('--select', nargs='+')
    parser.add_argument('--source-cache', type=Path)
    parser.add_argument('--raw-fault', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--compiled-build', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--build-snapshot', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--run-id', help=argparse.SUPPRESS)
    parser.add_argument('--sim-bin', type=Path, default=Path('C:/MXR/Quartus/25.1/questa_fse/win64'))
    parser.add_argument('--uvm-lib', type=Path, default=Path('C:/MXR/Quartus/25.1/questa_fse/uvm-1.2'))
    parser.add_argument('--uvm-include', type=Path, default=Path('C:/MXR/Quartus/25.1/questa_fse/verilog_src/uvm-1.2/src'))
    parser.add_argument('--timeout', type=int, default=180)
    parser.add_argument('--exhaustive-timeout', type=int, default=900)
    parser.add_argument('--global-timeout', type=int, default=3600)
    args = parser.parse_args()
    require(not args.output.exists(), 'FRESH_OUTPUT_REQUIRED')
    require(min(args.timeout, args.exhaustive_timeout, args.global_timeout) > 0, 'POSITIVE_TIMEOUTS_REQUIRED')
    repo = Path(__file__).resolve().parents[1]
    src = repo / 'verification/alu_uvm'
    inv = json.loads((src / 'inventory.json').read_bytes())
    lock = json.loads((src / 'sources.json').read_bytes())
    entries = inv['required_substeps']
    names = [x['name'] for x in entries]
    require(names and len(names) == len(set(names)), 'INVENTORY_NAMES')
    require(not args.select or len(set(args.select)) == len(args.select) and set(args.select) <= set(names), 'INVALID_SELECTION')
    selected = [x for x in entries if not args.select or x['name'] in args.select]
    qualification_only = bool(args.select) and all(x['kind'] in ('runner',) for x in selected)
    require(not args.raw_fault or len(selected) == 1 and selected[0]['kind'] == 'fault' and args.compiled_build and args.build_snapshot and args.source_cache, 'RAW_FAULT_ARGUMENTS')
    require(not args.compiled_build or args.raw_fault, 'BUILD_REUSE_ONLY_CHILD')
    require(not args.source_cache or args.select, 'FULL_RUN_REQUIRES_REMOTE_DUT_CLONE')
    out = args.output.resolve()
    out.mkdir(parents=True)
    (out / 'tmp').mkdir()
    os.environ.update(TEMP=str(out/'tmp'), TMP=str(out/'tmp'), PYTHONOPTIMIZE='0', PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1')
    started = time.monotonic()
    global_deadline = min(started + args.global_timeout, args.absolute_deadline if args.absolute_deadline is not None else float('inf'))
    run_id = args.run_id or uuid.uuid4().hex
    report = {'run_id': run_id, 'started_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'command': [sys.executable, *sys.argv], 'source_revision': None,
              'source_dirty': None, 'expected_environment_revision': args.expected_env_sha,
              'serial_execution': True, 'raw_fault': args.raw_fault, 'selection': args.select,
              'qualification_only': qualification_only,
              'expected_inventory': names,
              'required_selected': [x['name'] for x in selected],
              'suites': [{'name': x['name'], 'kind': x['kind'], 'status': 'NOT RUN', 'commands': []} for x in selected],
              'builds': {}, 'command_attempts': [],
              'aggregate_exit_code': 1, 'milestone_pass': False, 'seed': SEED, 'seed_hex': '0x28A6BEEF',
              'functional_coverage': 'NOT RUN', 'constrained_randomization': 'NOT RUN', 'original_advanced_alu_apb': 'NOT RUN'}
    report['input_sha256'] = input_hashes()
    vendor_files = [] if qualification_only else [args.uvm_include/'uvm_pkg.sv', args.uvm_include/'uvm_macros.svh', tool(args.sim_bin,'vlog'), tool(args.sim_bin,'vsim'), args.sim_bin.parent/'modelsim.ini']
    report['configuration'] = {'sim_bin': str(args.sim_bin), 'uvm_lib': str(args.uvm_lib), 'uvm_include': str(args.uvm_include),
                               'timeout_per_command': args.timeout, 'exhaustive_timeout': args.exhaustive_timeout,
                               'global_timeout': args.global_timeout, 'python_version': sys.version,
                               'vendor_validation_scope': 'NOT RUN: process/predicate qualification only' if qualification_only else 'qualified installed simulator/UVM inputs',
                               'vendor_input_sha256': {str(p): digest(p) for p in vendor_files if p.is_file()}}
    gate = InfrastructureGate()
    WRITE_GATE = gate
    def save():
        if gate.blocker:
            report['infrastructure_blocker'] = gate.blocker
        report['elapsed_seconds'] = time.monotonic() - started
        json_write(out/'results.json', report)
    def invoke(command, cwd, logfile, bound=None):
        gate.check()
        remaining = global_deadline - time.monotonic()
        if remaining <= 0:
            gate.block('GLOBAL_TIMEOUT')
            gate.check()
        try:
            record, text = run(command, cwd, min(bound or args.timeout, remaining), logfile, absolute_deadline=global_deadline - 10)
        except Exception as error:
            # A receipt/I/O/helper exception never licenses another launch.
            record = dict(command=[str(x) for x in command], cwd=str(cwd),
                          log=str(logfile), exit_code=None, timed_out=False,
                          process_tree_complete=False, infrastructure_failure=True,
                          exception=repr(error), native_exit_observed=False,
                          note='Helper exception; consult partial log/sidecar, process state unresolved')
            report['command_attempts'].append(record)
            gate.block('COMMAND_RECEIPT_OR_LIFECYCLE_EXCEPTION: ' + repr(error))
            save()
            gate.check()
        report['command_attempts'].append(record)
        gate.observe(record)
        if time.monotonic() >= global_deadline:
            gate.block('GLOBAL_TIMEOUT_AFTER_COMMAND_OR_PERSISTENCE')
        gate.check()
        require_runtime_command(record)
        return record, text
    (out/'git-inspection').mkdir()
    GIT_CONTEXT = dict(gate=gate, directory=out/'git-inspection', ordinal=0, invoke=invoke,
                       commands=report['command_attempts'], save=save,
                       remaining=lambda: args.global_timeout - (time.monotonic()-started))
    save()
    def build(kind, source):
        wd = out/('build-' + kind)
        wd.mkdir()
        ini=wd/'modelsim.ini'
        ini.write_text('[Library]\nwork = '+(wd/'work').as_posix()+'\nothers = '+(args.sim_bin.parent/'modelsim.ini').as_posix()+'\n',encoding='utf-8',newline='\n')
        sv = [src/'alu_bus.sv', src/'alu_assertions.sv']
        extra = []
        if kind == 'uvm':
            sv = [src/'alu_bus.sv', source/'rtl/design.sv', src/'alu_assertions.sv', src/'alu_uvm_pkg.sv', src/'alu_uvm_top.sv']
            extra = ['-L', str(args.uvm_lib), '+incdir+' + str(args.uvm_include)]
        else:
            sv += [src/'alu_sva_control.sv']
        result = {'kind': kind, 'environment_revision': report['source_revision'], 'input_sha256': report['input_sha256'],
                  'compiled_input_sha256': {str(p): digest(p) for p in sv}, 'commands': [], 'work_library': str(wd/'work'),
                  'modelsim_ini':str(ini),'modelsim_ini_sha256':digest(ini)}
        json_write(wd/'build.json', result)
        for label, cmd in [('vlib', [tool(args.sim_bin,'vlib'), str(wd/'work')]),
                           ('vlog', [tool(args.sim_bin,'vlog'), '-sv', '-ini',ini.as_posix(),'-work', 'work', *extra, *sv])]:
            command, log = invoke(cmd, wd, wd/(label+'.log'))
            result['commands'].append(command)
            json_write(wd/'build.json', result)
            clean_command(command, log)
        require_usable_library(wd/'work')
        result['compiled_library_sha256'] = library_hashes(wd/'work')
        json_write(wd/'build.json', result)
        return {**result, 'receipt_path': str(wd/'build.json'), 'receipt_sha256': digest(wd/'build.json')}
    source = args.source_cache.resolve() if args.source_cache else out/'source'
    prereq = None
    try:
        report['source_revision'] = git(repo, 'rev-parse', 'HEAD')
        report['source_dirty'] = bool(git(repo, 'status', '--porcelain'))
        for kind, path in [('runner', 'scripts/run_alu_uvm.py'), ('inventory', 'verification/alu_uvm/inventory.json')]:
            report[kind + '_revision'] = git(repo, 'log', '-1', '--format=%H', '--', path) or 'UNCOMMITTED_DEBUG'
        require(sys.flags.optimize == 0, 'PYTHONOPTIMIZE_MUST_BE_ZERO')
        require(re.fullmatch('[0-9a-f]{40}', args.expected_env_sha) and report['source_revision'] == args.expected_env_sha, 'ENVIRONMENT_SHA_MISMATCH')
        require(not report['source_dirty'], 'DIRTY_ENVIRONMENT')
        require(args.select or not git(repo, 'branch', '--show-current'), 'FULL_RUN_REQUIRES_DETACHED_HEAD')
        if not qualification_only:
            require(args.execution_qualification is not None, 'ALU_EXECUTION_QUALIFICATION_REQUIRED')
            report['execution_qualification'] = accept_alu_qualification(args.execution_qualification, report['source_revision'])
        if qualification_only:
            report['simulator_version'] = 'NOT RUN: qualification-only selection launches no simulator'
            report['version_command'] = None
        else:
            c, t = invoke([tool(args.sim_bin,'vsim'), '-version'], out, out/'version.log')
            clean_command(c,t)
            report['version_command'], report['simulator_version'] = c, t.strip()
            require(len(report['configuration']['vendor_input_sha256']) == 5, 'MISSING_QUALIFIED_VENDOR_INPUT')
        if any(x['kind'] in ('functional', 'fault', 'portable') for x in selected):
            url = 'https://github.com/' + lock['owner'] + '/' + lock['repository'] + '.git'
            receipt = {**lock, 'supplier': str(args.source_cache) if args.source_cache else url, 'commands': []}
            report['source_lock'] = receipt
            if not args.source_cache:
                cmds = [['git', 'clone', '--quiet', '--no-checkout', '--no-hardlinks', '--config', 'core.autocrlf=false', '--config', 'core.longpaths=true', url, str(source)],
                        ['git', '-C', str(source), 'sparse-checkout', 'set', '--no-cone', *['/'+p for p in lock['execution_files']], '/.gitignore'],
                        ['git', '-C', str(source), 'checkout', '--quiet', '--detach', lock['revision']]]
                for i,cmd in enumerate(cmds):
                    c,t = invoke(cmd, out, out/f'source-{i}.log')
                    receipt['commands'].append(c)
                    require(c['exit_code'] == 0 and not c['timed_out'], 'SOURCE_CHECKOUT_FAILED')
            receipt.update(observed_revision=git(source,'rev-parse','HEAD'), clean=not bool(git(source,'status','--porcelain')),
                           execution_files_sha256={p:digest(source/p) for p in lock['execution_files']})
            require(receipt['observed_revision'] == lock['revision'] and receipt['clean'] and receipt['execution_files_sha256'] == lock['execution_sha256'], 'DUT_SOURCE_MISMATCH')
            require(git(source,'remote','get-url','origin') == url, 'DUT_ORIGIN_MISMATCH')
        if args.compiled_build:
            p = args.compiled_build.resolve()
            b = read_result(p)
            require(b['environment_revision'] == report['source_revision'] and b['input_sha256'] == report['input_sha256'], 'REUSED_BUILD_INPUT_MISMATCH')
            require(digest(Path(b['modelsim_ini']))==b['modelsim_ini_sha256'],'REUSED_LIBRARY_MAPPING_CHANGED')
            require(all(digest(Path(p)) == h for p,h in b['compiled_input_sha256'].items()), 'COMPILED_SOURCE_CHANGED')
            require(len(b['commands']) == 2 and all(c['exit_code'] == 0 and not c['timed_out'] for c in b['commands']), 'REUSED_BUILD_TOOL_FAILURE')
            require(all(not command_infrastructure_failed(c) for c in b['commands']), 'REUSED_BUILD_INFRASTRUCTURE_FAILURE')
            require_usable_library(b['work_library'])
            snapshot=read_result(args.build_snapshot)
            require(snapshot['receipt_sha256']==digest(p) and snapshot['library_sha256']==library_hashes(Path(b['work_library'])), 'REUSED_BUILD_BINARY_MISMATCH')
            report['builds']['uvm'] = {**b, 'receipt_path': str(p), 'receipt_sha256': digest(p), 'reused': True}
        elif any(x['kind'] in ('functional','fault') for x in selected):
            report['builds']['uvm'] = build('uvm', source)
        if any(x['kind'] == 'sva' for x in selected):
            report['builds']['sva'] = build('sva', source)
    except Exception as error:
        if isinstance(error, InfrastructureBlocked): gate.block(error)
        prereq = str(error)
        report['prerequisite_failure'] = prereq
    save()
    for entry, s in zip(selected, report['suites']):
        wd = out/entry['name']; wd.mkdir()
        if prereq or gate.blocker:
            s['reason'] = gate.blocker or prereq; save(); continue
        try:
            if entry['kind'] == 'runner':
                c,t = invoke([sys.executable,'-B',repo/'scripts/qualify_alu_runner.py','--output',wd/'fixtures'],repo,wd/'fixtures.log')
                s['commands'].append(c); clean_command(c,t)
                r = read_result(wd/'fixtures/results.json')
                require(r['status'] == 'PASS' and r['exit_code'] == 0 and r['checks'] == len(r['cases']) == 79 and len({x['name'] for x in r['cases']}) == 79 and all(x['passed'] for x in r['cases']), 'SYNTHETIC_FIXTURES')
                require(r['production_sha256'] == digest(Path(__file__)) and r['qualification_sha256'] == digest(repo/'scripts/qualify_alu_runner.py'), 'SYNTHETIC_SOURCE_IDENTITY')
                require(re.findall(r'^ALU_RUNNER_QUALIFICATION_PASS checks=(\d+) failures=0\s*$',t,re.M) == [str(r['checks'])], 'SYNTHETIC_MARKER')
                s.update(status='PASS',reason='SYNTHETIC_PREDICATE_FIXTURES',result=r)
            elif entry['kind'] == 'portable':
                os.environ['MODELSIM_BIN'] = 'C:/intelFPGA/20.1/modelsim_ase/win32aloem'
                c,t = invoke([sys.executable,'-B',repo/'scripts/run_alu_portable_owned.py','--source',source,'--output-dir',wd/'run'],source,wd/'wrapper.log',600)
                s['commands'].append(c);clean_command(c,t)
                r=read_result(wd/'run/results.json')
                require(r['overall']=='PASS' and r['source_revision']==lock['revision'] and not r['source_dirty'], 'PORTABLE_RESULT')
                actual=[(x['name'],x['status'],x['simulator_exit_code'],x['marker']) for x in r['simulations']]
                expected=[('portable','PASS',0,'PORTABLE_TEST_PASS ALU checks=1380'),('exhaustive','PASS',0,'ALU_EXHAUSTIVE_PASS tuples=524288 directed=254 identities=1792 comparisons=1579002')]
                require(actual==expected,'PORTABLE_CASES')
                for name,_,_,marker in expected:
                    data=read_transcript(wd/'run'/f'{name}.log')
                    require(len(re.findall(re.escape(marker),data))==1 and '# Errors: 0, Warnings: 0' in data and '$finish' in data,'PORTABLE_RAW_LOG')
                require(re.findall(r'^PASS ([^\r\n]+)\s*$',t,re.M)==['portable '+expected[0][3],'exhaustive '+expected[1][3]],'PORTABLE_WRAPPER_MARKERS')
                s.update(status='PASS',reason='PRESERVED_PORTABLE_AND_EXHAUSTIVE',result=r)
            elif entry['kind']=='fault' and not args.raw_fault:
                require_usable_library(report['builds']['uvm']['work_library'])
                require(any(x['name']==entry['passing_control'] and x['status']=='PASS' for x in report['suites']), 'PASSING_CONTROL_NOT_EXECUTED')
                child_nonce=uuid.uuid4().hex
                snapshot={'receipt_sha256':report['builds']['uvm']['receipt_sha256'],'library_sha256':library_hashes(Path(report['builds']['uvm']['work_library']))}
                json_write(wd/'build-snapshot.json',snapshot)
                cmd=[sys.executable,'-B',Path(__file__),'--output',wd/'child','--expected-env-sha',report['source_revision'],'--execution-qualification',args.execution_qualification,'--select',entry['name'],'--raw-fault','--source-cache',source,'--compiled-build',report['builds']['uvm']['receipt_path'],'--build-snapshot',wd/'build-snapshot.json','--run-id',child_nonce,'--sim-bin',args.sim_bin,'--uvm-lib',args.uvm_lib,'--uvm-include',args.uvm_include,'--timeout',str(args.timeout),'--global-timeout',str(max(1,int(global_deadline-time.monotonic()))),'--absolute-deadline',str(global_deadline)]
                c,t=invoke(cmd,repo,wd/'child-wrapper.log',args.timeout+60)
                c['child_run_id']=child_nonce;c['expected_library_sha256']=snapshot['library_sha256'];s['commands'].append(c)
                gate.check()
                child=read_result(wd/'child/results.json')
                if child.get('infrastructure_blocker'):
                    gate.block('CHILD_INFRASTRUCTURE_FAILURE: ' + child['infrastructure_blocker'])
                    gate.check()
                require_usable_library(report['builds']['uvm']['work_library'])
                log=read_transcript(wd/'child'/entry['name']/'simulation.log')
                s.update(validate_fault(entry,c,child,log,report,report['builds']['uvm']))
                s['passing_control']=entry['passing_control']
            else:
                is_sva=entry['kind']=='sva'
                build_info=report['builds']['sva' if is_sva else 'uvm']
                require_usable_library(build_info['work_library'])
                top='alu_sva_control' if is_sva else 'alu_uvm_top'
                plus=['+RUN_ID='+run_id]
                if is_sva:
                    plus+=['+SCENARIO='+entry['scenario']]
                    if entry['expected_detection']:plus+=['+EXPECT_SVA='+entry['expected_detection']]
                else:
                    plus+=['+CASE='+entry['case']]
                    if entry['kind']=='fault':
                        s['mutation']=mutation_receipt(entry,report['input_sha256'],report['source_lock'],build_info)
                        plus+=s['mutation']['activated_plusargs']
                command_do=DO
                if entry.get('capture'):
                    command_do='onerror {quit -force -code 1}; vcd file capture.vcd; vcd add /alu_uvm_top/bus/a /alu_uvm_top/bus/b /alu_uvm_top/bus/op /alu_uvm_top/bus/y /alu_uvm_top/bus/carry /alu_uvm_top/bus/zero /alu_uvm_top/bus/sample /alu_uvm_top/bus/serial_id; run -all; vcd flush; quit -force -code 0'
                cmd=[tool(args.sim_bin,'vsim'),'-c','-onfinish','exit','-voptargs=+acc','-sv_seed',str(SEED)]
                if not is_sva:cmd+=['-L',str(args.uvm_lib)]
                cmd+=['-ini',Path(build_info['modelsim_ini']).as_posix(),'work.'+top,*plus,'-do',command_do]
                s['expected_command']=[str(x) for x in cmd]
                s['modelsim_ini_sha256']=digest(Path(build_info['modelsim_ini']))
                require(s['modelsim_ini_sha256']==build_info['modelsim_ini_sha256'],'LIBRARY_MAPPING_CHANGED')
                s['library_before_sha256']=library_hashes(Path(build_info['work_library']))
                c,t=invoke(cmd,wd,wd/'simulation.log',args.exhaustive_timeout if entry.get('case')=='exhaustive' else args.timeout)
                s['commands'].append(c)
                gate.check()
                require_usable_library(build_info['work_library'])
                s['library_after_sha256']=library_hashes(Path(build_info['work_library']))
                require(c['command']==s['expected_command'],'EXACT_SIMULATOR_COMMAND')
                if is_sva:s['counts']=validate_sva(c,t,entry,run_id)
                else:
                    clean_command(c,t)
                    row=read_result(wd/'case.json')
                    s['functional_result']=validate_functional(c,t,row,entry,run_id)
                    if entry.get('fault')=='missing_marker':
                        validate_functional(c,t,row,entry,run_id,marker_label='ALU_INTENTIONALLY_MISSING_REQUIRED_COMPLETION')
                    if entry.get('capture'):
                        vcd=wd/'capture.vcd';require(vcd.is_file() and vcd.stat().st_size>0,'MISSING_CAPTURE')
                        s['waveform']={'file':str(vcd),'bytes':vcd.stat().st_size,'sha256':digest(vcd)}
                s.update(status='PASS',reason='EXECUTED')
        except Exception as error:
            if isinstance(error, InfrastructureBlocked): gate.block(error)
            prereq = 'PRIOR_REQUIRED_FAILURE: ' + entry['name'] + ': ' + str(error)
            s.update(status='FAIL',reason=str(error))
        print(entry['name'],s['status'],s.get('reason'),flush=True)
        save()
    try:
        if 'source_lock' in report and 'observed_revision' in report['source_lock']:
            report['source_lock']['clean_after_execution']=not bool(git(source,'status','--porcelain')) and all(digest(source/p)==h for p,h in lock['execution_sha256'].items())
        report['environment_inputs_unchanged']=git(repo,'rev-parse','HEAD')==report['source_revision'] and all(digest(repo/p)==h for p,h in report['input_sha256'].items())
        report['environment_clean_after_execution']=not bool(git(repo,'status','--porcelain'))
        report['vendor_inputs_unchanged']=all(digest(Path(p))==h for p,h in report['configuration']['vendor_input_sha256'].items())
        if not args.select:
            passed={s['name'] for s in report['suites'] if s['status']=='PASS'}
            for s in report['suites']:
                if s['kind']=='fault' and s['status']=='PASS' and s.get('passing_control') not in passed:s.update(status='FAIL',reason='PASSING_CONTROL_NOT_EXECUTED')
        report['within_global_budget'] = time.monotonic() < global_deadline
        if not report['within_global_budget']:
            gate.block('GLOBAL_TIMEOUT_BEFORE_AGGREGATE_COMPLETION')
        ok=(not gate.blocker and len(report['suites'])==len(selected) and all(s['status']=='PASS' for s in report['suites']) and report['environment_inputs_unchanged'] and report['vendor_inputs_unchanged'] and report.get('source_lock',{}).get('clean_after_execution',True) and report['environment_clean_after_execution'])
        report['aggregate_exit_code']=int(not ok)
        report['milestone_pass']=bool(ok and not args.select and not args.raw_fault)
    except Exception as error:
        report['final_validation_failure']=str(error)
    report['status'] = 'PASS' if report['aggregate_exit_code'] == 0 else 'FAIL'
    report['acceptance'] = 'CANDIDATE_ONLY'
    report['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    save()
    print('ALU_AGGREGATE_RESULT run='+run_id+' required='+str(len(selected))+' passed='+str(sum(s['status']=='PASS' for s in report['suites']))+' exit='+str(report['aggregate_exit_code'])+' milestone_pass='+str(report['milestone_pass']).lower(),flush=True)
    return report['aggregate_exit_code']


if __name__=='__main__':
    raise SystemExit(main())

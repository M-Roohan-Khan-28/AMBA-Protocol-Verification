"""Bounded deterministic CPU/AXI UVM regression using the qualified SoC executor.

Faults mutate disposable compilation inputs only. A parent qualification requires
the intended diagnostic, completed native ownership, and an actual child exit 1.
No coverage, randomization, full compliance or physical implementation claim.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
import traceback
import uuid

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / 'verification/rv32_uvm'
SPEC = json.loads((ENV / 'inventory.json').read_text())
SIM = Path('C:/MXR/Quartus/25.1/questa_fse/win64')
UVM = SIM.parent / 'uvm-1.2'
INC = SIM.parent / 'verilog_src/uvm-1.2/src'
BAD = (r'\*\*\s+(?:Error|Fatal):', r'^# UVM_(?:ERROR|FATAL).*?@', r'SOC_WATCHDOG')


def require(ok, why):
    if not ok: raise RuntimeError(why)


def hashes(base, directories):
    return {p.relative_to(base).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for d in directories for p in sorted((base/d).rglob('*')) if p.is_file()}


def emit_during_failure(journal, primary, event, **fields):
    """Keep the original failure authoritative; a failed journal cannot authorize PASS."""
    if journal is None or journal.broken:
        return
    try:
        journal.emit(event, **fields)
    except Exception as secondary:
        errors = getattr(primary, 'secondary_reporting_errors', [])
        errors.append(exception_record(secondary, event))
        primary.secondary_reporting_errors = errors


def journal_command(session, journal, label, argv, cwd, seconds, allowed=(0,), required=(), forbidden=()):
    if journal is None:
        return session.command(label, argv, cwd, seconds, allowed=allowed, required=required, forbidden=forbidden)
    journal.emit('command_launch_requested', label=label, argv=list(map(str, argv)), cwd=str(cwd),
                 budget_seconds=seconds, allowed_exit_codes=list(allowed),
                 required_markers=list(required), forbidden_patterns=list(forbidden))
    before = len(session.commands)
    try:
        result = session.command(label, argv, cwd, seconds, allowed=allowed, required=required, forbidden=forbidden)
    except BaseException as exc:
        rec = session.commands[-1] if len(session.commands) > before else None
        if rec and rec.get('status') != 'NOT RUN':
            emit_during_failure(journal, exc, 'command_receipt_observed', label=label, status=rec.get('status'),
                         exit_code=rec.get('exit_code'), process_complete=rec.get('process_complete'),
                         error=rec.get('error'), finished_at=rec.get('finished_at'))
        else:
            emit_during_failure(journal, exc, 'command_observation_unavailable', label=label, reason=type(exc).__name__)
        raise
    rec = session.commands[-1]
    journal.emit('command_receipt_observed', label=label, status=rec.get('status'),
                 exit_code=rec.get('exit_code'), process_complete=rec.get('process_complete'),
                 finished_at=rec.get('finished_at'), log_sha256=rec.get('log_sha256'))
    return result


def process_command_line():
    if os.name != "nt":
        return None
    import ctypes
    fn=ctypes.windll.kernel32.GetCommandLineW
    fn.restype=ctypes.c_wchar_p
    return fn()

def prelaunch_journal(args, budget, worker_argv_override=None, selected_override=None,
                      controller_run_id=None, fixture_fault=None,
                      prelaunch_observations=None, source_validation_sink=None,
                      run_owned_fn=None, read_log_fn=None):
    from soc_exec import run_owned, read_log, bounded_io, CLEANUP_SECONDS, FINALIZE_SECONDS
    from run_journal import RunJournal
    run_owned_call = run_owned_fn or run_owned
    read_log_call = read_log_fn or read_log
    observations = prelaunch_observations if prelaunch_observations is not None else []
    selected_names = (list(selected_override) if selected_override is not None else
                      [r['name'] for r in SPEC['cases'] if not args.select or r['name'] in args.select])
    worker_argv = (list(map(str, worker_argv_override)) if worker_argv_override is not None else
                   [sys.executable, '-B', str(Path(__file__).resolve()), *sys.argv[1:], '--worker'])

    def attach_prelaunch_context(exc, entry, phase, failed_conditions=None):
        entry['phase'] = phase
        if phase not in entry['phase_history']:
            entry['phase_history'].append(phase)
        original_context = getattr(exc, 'operation_context', None)
        context = {
            'phase': 'prelaunch_journal', 'operation': entry['operation'],
            'operation_phase': phase, 'repository': entry['repository'],
            'argv': entry['argv'], 'cwd': entry['cwd'],
            'log_path': entry['expected_log_path'],
            'original_bound_seconds': entry['original_bound_seconds'],
            'failed_conditions': list(failed_conditions or []),
            'original_operation_context': original_context
        }
        try:
            exc.operation_context = context
            exc.prelaunch_git_observations = {
                'count': len(observations),
                'operations': [{'sequence': item['sequence'], 'operation': item['operation'],
                                'phase': item['phase'], 'receipt_returned': item['receipt_returned'],
                                'failed_conditions': item['failed_conditions']}
                               for item in observations]
            }
        except Exception:
            # The original exception remains authoritative if its type cannot
            # carry diagnostic attributes; the shared report list is retained.
            entry['exception_context_attachment_error'] = type(exc).__name__

    def acceptance_conditions(receipt):
        unresolved = receipt.get('unresolved_owned')
        return {
            'status_complete': {'actual': receipt.get('status'), 'expected': 'COMPLETE',
                                'passed': receipt.get('status') == 'COMPLETE'},
            'process_complete': {'actual': receipt.get('process_complete'), 'expected': True,
                                 'passed': receipt.get('process_complete') is True},
            'zero_exit': {'actual': receipt.get('exit_code'), 'expected': 0,
                          'passed': receipt.get('exit_code') == 0},
            'owned_processes_resolved': {'actual': unresolved, 'expected': [],
                                         'passed': not unresolved}
        }

    def record_operation_exception(exc, entry, phase):
        entry['original_exception_operation_context'] = getattr(exc, 'operation_context', None)
        attach_prelaunch_context(exc, entry, phase)
        entry['exception'] = exception_record(exc, phase)
        entry['original_exception_observations'] = getattr(exc, 'observations', None)
        raise exc

    def git_observe(label, repo, tail):
        argv = ['git', '--no-optional-locks', '-C', str(repo), *tail]
        expected_log = args.output / (label + '.log')
        entry = {
            'sequence': len(observations) + 1, 'operation': label,
            'command_identity': hashlib.sha256(json.dumps(argv, separators=(',', ':')).encode()).hexdigest(),
            'repository': str(repo), 'argv': argv,
            'cwd': str(ROOT), 'expected_log_path': str(expected_log),
            'original_bound_seconds': 15, 'phase': 'command_receipt',
            'phase_history': ['command_receipt'], 'receipt_returned': False,
            'receipt': None, 'acceptance_conditions': None,
            'failed_conditions': [], 'log_read': None, 'utf8_decode': None,
            'source_cleanliness_validation': None
        }
        observations.append(entry)
        try:
            receipt = run_owned_call(argv, ROOT, expected_log, 15)
        except BaseException as exc:
            entry['receipt_returned'] = False
            entry['receipt_availability'] = 'NOT_RETURNED'
            record_operation_exception(exc, entry, 'command_receipt')
        entry['receipt_returned'] = True
        entry['receipt_availability'] = 'RETURNED'
        entry['receipt'] = receipt
        entry['receipt_log_path'] = receipt.get('log') if isinstance(receipt, dict) else None
        if not isinstance(receipt, dict):
            entry['acceptance_conditions'] = {'receipt_is_mapping': {
                'actual_type': type(receipt).__name__, 'expected': 'dict', 'passed': False}}
            entry['failed_conditions'] = ['receipt_is_mapping']
            exc = RuntimeError('PRELAUNCH_GIT_OBSERVATION_FAILED:' + label)
            attach_prelaunch_context(exc, entry, 'command_receipt', entry['failed_conditions'])
            entry['exception'] = exception_record(exc, 'command_receipt')
            raise exc
        conditions = acceptance_conditions(receipt)
        entry['acceptance_conditions'] = conditions
        entry['failed_conditions'] = [name for name, item in conditions.items() if not item['passed']]
        entry['receipt_accepted'] = not entry['failed_conditions']
        if entry['failed_conditions']:
            exc = RuntimeError('PRELAUNCH_GIT_OBSERVATION_FAILED:' + label)
            attach_prelaunch_context(exc, entry, 'command_receipt', entry['failed_conditions'])
            entry['exception'] = exception_record(exc, 'command_receipt')
            raise exc

        try:
            entry['phase'] = 'log_read'
            entry['phase_history'].append('log_read')
            log_path = Path(receipt['log'])
            raw = read_log_call(log_path)
            entry['log_read'] = {'path': str(log_path), 'returned': True,
                                 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
        except BaseException as exc:
            entry['log_read'] = {'path': str(receipt.get('log')), 'returned': False}
            record_operation_exception(exc, entry, 'log_read')
        try:
            entry['phase'] = 'utf8_decode'
            entry['phase_history'].append('utf8_decode')
            text = raw.decode('utf-8', errors='strict').strip()
            entry['utf8_decode'] = {'returned': True, 'text': text}
        except BaseException as exc:
            entry['utf8_decode'] = {'returned': False, 'bytes_sha256': hashlib.sha256(raw).hexdigest()}
            record_operation_exception(exc, entry, 'utf8_decode')
        return {'argv': argv, 'receipt': receipt, 'stdout': text}

    soc_head = git_observe('prelaunch-soc-head', args.soc_root, ['rev-parse', 'HEAD'])
    soc_clean = git_observe('prelaunch-soc-clean', args.soc_root, ['status', '--porcelain'])
    amba_head = git_observe('prelaunch-amba-head', ROOT, ['rev-parse', 'HEAD'])
    amba_clean = git_observe('prelaunch-amba-clean', ROOT, ['status', '--porcelain'])
    source_conditions = {
        'soc_head_matches_required_revision': {
            'actual': soc_head['stdout'], 'expected': SPEC['soc_revision'],
            'passed': soc_head['stdout'] == SPEC['soc_revision']},
        'soc_worktree_clean': {
            'actual_porcelain': soc_clean['stdout'], 'expected_porcelain': '',
            'passed': not soc_clean['stdout']},
        'amba_worktree_clean': {
            'actual_porcelain': amba_clean['stdout'], 'expected_porcelain': '',
            'passed': not amba_clean['stdout']}
    }
    source_failed = [name for name, item in source_conditions.items() if not item['passed']]
    if source_validation_sink is not None:
        source_validation_sink['prelaunch_source_validation'] = {
            'phase': 'source_cleanliness_validation', 'conditions': source_conditions,
            'failed_conditions': source_failed, 'passed': not source_failed
        }
    for item in observations:
        item['source_cleanliness_validation'] = {
            name: detail for name, detail in source_conditions.items()
            if (name.startswith('soc_') and 'soc-' in item['operation']) or
               (name.startswith('amba_') and 'amba-' in item['operation'])
        }
        if item['operation'] == 'prelaunch-amba-head':
            item['source_revision_output'] = {
                'actual': amba_head['stdout'], 'validated_by_existing_predicate': False,
                'meaning': 'record current AMBA revision only; not a rejection condition'}
        item['source_validation_failed_conditions'] = source_failed
        item['phase'] = 'source_cleanliness_validation'
        if item['phase_history'][-1] != 'source_cleanliness_validation':
            item['phase_history'].append('source_cleanliness_validation')
    if source_failed:
        exc = RuntimeError('PRELAUNCH_SOURCE_LOCK_OR_CLEAN_TREE_MISMATCH')
        exc.operation_context = {
            'phase': 'prelaunch_journal', 'operation': 'source_cleanliness_validation',
            'operation_phase': 'source_cleanliness_validation',
            'conditions': source_conditions, 'failed_conditions': source_failed
        }
        exc.prelaunch_git_observations = {
            'count': len(observations),
            'operations': [{'sequence': item['sequence'], 'operation': item['operation'],
                            'phase': item['phase'], 'receipt_returned': item['receipt_returned'],
                            'failed_conditions': item['failed_conditions']}
                           for item in observations]
        }
        for item in observations:
            item['source_validation_exception'] = exception_record(exc, 'source_cleanliness_validation')
        raise exc
    qualification_files = {}
    for name in ('results.json', 'outer.json', 'observation.json', 'controller.log'):
        path = args.qualification_json.parent / name
        qualification_files[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    amba_inputs = hashes(ROOT, ('verification/rv32_uvm',))
    amba_inputs['scripts/run_rv32_soc.py'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    amba_inputs['scripts/run_journal.py'] = hashlib.sha256((ROOT/'scripts/run_journal.py').read_bytes()).hexdigest()
    if args.controller_fixture_mode:
        amba_inputs['scripts/controller_fixture_worker.py'] = hashlib.sha256(
            (ROOT/'scripts/controller_fixture_worker.py').read_bytes()).hexdigest()
    intent = {
        'run_id': controller_run_id or uuid.uuid4().hex,
        'created_monotonic': __import__('time').monotonic(),
        'parent_argv': [sys.executable, *sys.argv],
        'parent_process_command_line':process_command_line(), 'parent_sys_argv':list(sys.argv),
        'parent_python_flags': {'dont_write_bytecode':sys.dont_write_bytecode, 'optimize':sys.flags.optimize},
        'parent_cwd': os.getcwd(), 'worker_argv':worker_argv, 'worker_cwd':str(ROOT),
        'global_inventory':[r['name'] for r in SPEC['cases']],
        'requested_selection':list(args.select or []), 'selected_inventory':selected_names,
        'complete_inventory':not bool(args.select),
        'source_locks':{'amba_revision':amba_head['stdout'], 'soc_revision':soc_head['stdout'],
                        'required_soc_revision':SPEC['soc_revision']},
        'source_inputs_sha256':{'soc':hashes(args.soc_root,('rtl','tb','programs','scripts')),
                                'amba':amba_inputs,
                                'qualification_bundle':qualification_files},
        'prelaunch_git_observations':{'soc_head':soc_head,'soc_clean':soc_clean,
                                      'amba_head':amba_head,'amba_clean':amba_clean},
        'budgets_seconds':{'compile':SPEC['compile_seconds'],'simulation':SPEC['simulation_seconds'],
                           'worker_advanced':SPEC['advanced_seconds'],'worker_enclosing':SPEC['enclosing_seconds'],
                           'selected_outer_worker':budget-15,'cleanup':CLEANUP_SECONDS,'finalization':FINALIZE_SECONDS,
                           'external_observer':os.environ.get('RV32_EXTERNAL_OBSERVER_SECONDS','NOT_RECORDED_IN_PROCESS')},
        'outputs':{'run_directory':str(args.output),'worker_log':str(args.output/'worker.log'),
                   'progress':str(args.output/'progress.jsonl'),'intent':str(args.output/'run-intent.json'),
                   'results':str(args.output/'results.json'),'outer':str(args.output/'outer.json'),
                   'worker_receipt':str(args.output/'worker-receipt.json'),
                   'finalization_marker':str(args.output/'finalization-complete.json')},
        'authority':'PLAN_ONLY_UNTIL_RUNNER_ACCEPTS_FINAL_BUNDLE'
    }
    journal = RunJournal(args.output, bounded_io, create=True,
                         test_fault='create_progress' if fixture_fault == 'prelaunch-journal' else None)
    journal.write_intent(intent)
    journal.emit('run_planned', run_id=intent['run_id'], global_inventory=intent['global_inventory'],
                 requested_selection=intent['requested_selection'], selected_inventory=selected_names,
                 source_locks=intent['source_locks'])
    return journal, intent


def exception_record(exc, phase):
    chain=[];current=exc.__cause__ or exc.__context__
    while current is not None and len(chain)<8:
        chain.append({'type':type(current).__name__,'message':str(current),'repr':repr(current)})
        current=current.__cause__ or current.__context__
    return {'phase':phase,'type':type(exc).__name__,'message':str(exc),'repr':repr(exc),
            'traceback':''.join(traceback.format_exception(type(exc),exc,exc.__traceback__))[-8192:],
            'cause_chain':chain,'operation_context':getattr(exc,'operation_context',None),
            'structured_observations':getattr(exc,'observations',None),
            'prelaunch_git_observations':getattr(exc,'prelaunch_git_observations',None)}


def persist_worker_result(record, journal, save_json, path):
    """Report an unacknowledged save through the owned worker log, not a second save."""
    phase = 'candidate_result_save'
    def failure_evidence():
        failed = [c for c in record.get('commands',[]) if c.get('status')=='FAIL']
        return {**{k:record.get(k) for k in
                 ('error','primary_failure','secondary_reporting_errors','result_persistence_error','counts')},
                'failed_commands':failed,
                'failed_case':record.get('failed_case')}
    try:
        save_json(path, record)
        if not journal.broken:
            phase = 'worker_result_candidate_written'
            journal.emit(phase,status=record['status'],counts=record['counts'],
                         results_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    except Exception as exc:
        detail = exception_record(exc, phase)
        detail['path'] = str(path)
        record['status'] = 'FAIL'
        if not record.get('error'):
            record['error'] = str(exc)
            record['primary_failure'] = exception_record(exc, phase)
        key = 'result_persistence_error' if phase == 'candidate_result_save' else 'secondary_reporting_errors'
        if key == 'result_persistence_error':
            record[key] = detail
        else:
            record.setdefault(key, []).append(detail)
        print('WORKER_RESULT_FINALIZATION_FAILED '+repr(exc),flush=True)
        print('WORKER_FAILURE_EVIDENCE '+json.dumps(failure_evidence()),flush=True)
        return 1
    if record['status'] != 'PASS':
        print('WORKER_FAILURE_EVIDENCE '+json.dumps(failure_evidence()),flush=True)
    return 0 if record['status']=='PASS' else 1


def write_finalization_marker(out, report, run_id, bounded_io, seconds):
    """A neutral ACK written only after the locked controller finalizer returns."""
    path=Path(out)/'finalization-complete.json'
    payload={}
    def write():
        raw=(Path(out)/'outer.json').read_bytes()
        marker={'schema':'rv32-controller-finalization-v1','controller_run_id':run_id,
                'output_identity':str(Path(out).resolve()),'outer_path':str((Path(out)/'outer.json').resolve()),
                'outer_sha256':hashlib.sha256(raw).hexdigest(),'outer_size_bytes':len(raw),
                'outer_status':report.get('status'),'outer_exit':report.get('outer_exit'),
                'finalizer_return_observed_monotonic':time.monotonic()}
        data=(json.dumps(marker,sort_keys=True,separators=(',',':'))+'\n').encode('utf-8')
        with path.open('xb',buffering=0) as stream:
            stream.write(data);stream.flush();os.fsync(stream.fileno())
        payload.update(marker)
    bounded_io(write,seconds)
    print('CONTROLLER_FINALIZATION_COMPLETE '+json.dumps(payload,sort_keys=True),flush=True)
    return payload


def mutation(soc, out, name):
    changes = {
        'data': ('rtl/cpu/alu.sv', 'ALU_ADD: alu_result = operand_a + operand_b;', 'ALU_ADD: alu_result = operand_a + operand_b + 32\'d1;'),
        'address': ('rtl/axi/axi_lite_master.sv', 'axi.araddr<=req_addr;', 'axi.araddr<=req_addr+32\'d4;'),
        'control': ('rtl/cpu/riscv_core.sv', 'assign debug_reg_write=debug_retire && reg_write && rd!=0;', 'assign debug_reg_write=debug_retire && reg_write && rd!=0 && 1\'b0;'),
        'duplicate_write': ('rtl/axi/axi_lite_master.sv', 'WRITE: if(axi.bvalid && axi.bready) begin response_error<=axi.bresp!=0; state<=DONE; end', 'WRITE: if(axi.bvalid && axi.bready) begin response_error<=axi.bresp!=0; state<=WRITE; axi.awvalid<=1; axi.wvalid<=1; end'),
        'duplicate_read': ('rtl/axi/axi_lite_master.sv', 'response_data<=axi.rdata; response_error<=axi.rresp!=0; state<=DONE;', 'response_data<=axi.rdata; response_error<=axi.rresp!=0; state<=READ; axi.arvalid<=1;'),
        'progress': ('verification/rv32_uvm/rv32_soc_uvm.sv',
                     'wire ro=count[4]>=delay_for(v.mode,4,seen[4]);', "wire ro=1'b0;")}
    if name == 'fetch':
        original = soc/'programs/isa.hex'; data = original.read_text().splitlines()
        before = data[0]; data[0] = f'{int(before,16) ^ (1<<20):08x}'
        target = out/'mutated.hex'; target.write_text('\n'.join(data)+'\n', newline='\n')
        return {str(original): target}, {'path':str(original),'before':before,'after':data[0],
            'original_sha256':hashlib.sha256(original.read_bytes()).hexdigest(),
            'mutated_sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
    rel, before, after = changes[name]
    original = (ROOT if rel.startswith('verification/') else soc)/rel
    data = original.read_text(); require(data.count(before)==1, 'MUTATION_ANCHOR_NOT_UNIQUE')
    target = out/Path(rel).name; target.write_text(data.replace(before,after), newline='\n')
    return {str(original):target}, {'path':rel,'before':before,'after':after,
        'original_sha256':hashlib.sha256(original.read_bytes()).hexdigest(),
        'mutated_sha256':hashlib.sha256(target.read_bytes()).hexdigest()}


def compile_design(session, soc, out, replacements=None, journal=None):
    replacements = replacements or {}
    build = out/'build'; build.mkdir()
    files = [soc/x for x in (soc/'scripts/cpu.f').read_text().split()]
    files = [soc/'tb/axi_lite_if.sv', *files, soc/'rtl/memory/sram.sv',
             soc/'rtl/axi/axi_lite_master.sv', soc/'rtl/axi/axi_lite_slave.sv',
             ENV/'rv32_soc_uvm.sv', ENV/'rv32_soc_assertions.sv']
    journal_command(session,journal,'vlib',[str(SIM/'vlib.exe'),'work'],build,30)
    journal_command(session,journal,'compile', [str(SIM/'vlog.exe'),'-sv','-L',str(UVM),
        '+incdir+'+str(INC), '+incdir+'+str(ENV),
        *[str(replacements.get(str(f), f)) for f in files]], build, SPEC['compile_seconds'], forbidden=BAD)
    return build


def simulation(session, soc, out, build, row, replacements=None, journal=None):
    replacements = replacements or {}
    assertions = row['kind']=='assertions'
    cmd=[str(SIM/'vsim.exe'),'-c','-onfinish','stop','-sv_seed',str(SPEC['seed']),'-L',str(UVM),
         'work.rv32_sva_controls' if assertions else 'work.rv32_soc_uvm']
    if not assertions:
        program = (soc/'programs' if row['program'] in ('isa','integration') else ENV/'programs')/(row['program']+'.hex')
        cmd += [f"-gSCENARIO={row['scenario']}",f"-gDEPTH={row['depth']}",
                '-gPROGRAM='+str(replacements.get(str(program),program)), '+GOLDEN='+str(program)]
        if not replacements: cmd += ['+WAVE='+str(out/(row['name']+'.vcd'))]
    cmd += ['-do','onerror {quit -force -code 1}; run -all; quit -force -code 0']
    marker = (r'^# SOC_ASSERT_QUALIFICATION_PASS legal=1 negative=11\s*$' if assertions else
              rf"^# SOC_UVM_PASS scenario={row['scenario']}\s*$")
    text=journal_command(session,journal,row['name'],cmd,build,SPEC['simulation_seconds'],required=(marker,),forbidden=BAD)
    if assertions:
        got=re.findall(r'^# SOC_ASSERT_CASE_PASS case=(\d+) detections=(\d+) code=(\w*)',text,re.M)
        codes=['','B_ELIGIBILITY','R_ELIGIBILITY','B_ELIGIBILITY','R_ELIGIBILITY','AW_HOLD','W_HOLD','AR_HOLD','B_HOLD','R_HOLD','CPU_HOLD','CPU_EARLY']
        require(got==[(str(i),str(int(i>0)),c) for i,c in enumerate(codes)],'ASSERTION_INVENTORY_MISMATCH')
        require(re.findall(r'^# SOC_ASSERT_DETECTED code=(\w+)',text,re.M)==codes[1:],'ASSERTION_DIAGNOSTIC_MISMATCH')
        return {'legal':1,'expected_negative':11,'cases':got}
    counts=re.findall(r'^# SOC_UVM_COUNTS (.*)$',text,re.M)
    accounting=re.findall(r'^# SOC_UVM_ACCOUNTING (.*)$',text,re.M)
    require(len(counts)==len(accounting)==1,'ACCOUNTING_MARKER_MISSING_OR_DUPLICATE')
    c={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',counts[0])}
    a={k:int(v,16 if k.endswith('mask') else 10) for k,v in re.findall(r'(\w+)=([0-9a-fA-F]+)',accounting[0])}
    require(c['scenario']==row['scenario'] and c['observations']>0 and c['comparisons']>0,'EMPTY_OR_WRONG_SCENARIO')
    require(c['accepted']==c['completed']+c['faulted']+c['cancelled'],'CPU_ACCOUNTING')
    require(c['completed']==a['good_w']+a['good_r'] and c['faulted']==a['bad_w']+a['bad_r'],'COMPLETION_ACCOUNTING')
    for channel in ('aw','w','b'):
        require(c[channel]==a['good_w']+a['bad_w']+a['cancelled_'+channel],'WRITE_ACCOUNTING')
    for channel in ('ar','r'):
        require(c[channel]==a['good_r']+a['bad_r']+a['cancelled_'+channel],'READ_ACCOUNTING')
    require(c['commits']==a['good_w']+c['cancelled_commits'],'COMMIT_ACCOUNTING')
    if 1<=row['scenario']<=10:require(a['instruction_mask']==0x7fffffff and a['branch_mask']==0xfff,'INSTRUCTION_INVENTORY')
    if 5<=row['scenario']<=10:require(c['cancelled']==a['resets']==1,'RESET_INVENTORY')
    return {'counts':c,'accounting':a}


def fault_child(args):
    from soc_exec import Session,save_json
    session=Session(args.output,315)
    rec={'status':'FAIL','expected_detection':False,'fault':args.fault_child,'commands':[]}
    try:
        replacements, rec['mutation']=mutation(args.soc_root,args.output,args.fault_child)
        build=compile_design(session,args.soc_root,args.output,replacements)
        row={'name':'fault_simulation','kind':'functional','scenario':4,'depth':1024,'program':'isa'}
        try:
            simulation(session,args.soc_root,args.output,build,row,replacements)
            rec['error']='FAULT_NOT_DETECTED'
        except Exception as exc:
            last=session.commands[-1]
            from soc_exec import read_log
            text=read_log(args.output/'fault_simulation.log').decode(errors='replace')
            expected=next(x['diagnostic'] for x in SPEC['cases'] if x.get('fault')==args.fault_child)
            lines=[s for s in text.splitlines() if re.search(r'\*\*\s+(?:Error|Fatal):|^# UVM_(?:ERROR|FATAL).*?@',s)]
            rec.update(error=str(exc),native_exit=last.get('exit_code'),diagnostics=lines)
            rec['expected_detection']=(last.get('process_complete') is True and not last.get('unresolved_owned')
                and last.get('exit_code') in (0,1) and len(lines)==1 and expected in lines[0]
                and 'SOC_UVM_PASS' not in text and str(exc) in ('UNEXPECTED_DIAGNOSTIC','MISSING_REQUIRED_MARKER','UNEXPECTED_EXIT'))
    except Exception as exc: rec['error']=str(exc)
    rec['commands']=session.commands
    save_json(args.output/'fault-results.json',rec)
    print('FAULT_CHILD_FAILED intended_detection='+str(rec['expected_detection']),flush=True)
    return 1  # This child describes a deliberately failed DUT run, never PASS.


def worker(args):
    from soc_exec import Session,save_json,run_owned,bounded_io,read_log
    from execution_evidence import provenance,accept_qualification,BundleError,load_bundle
    from run_journal import RunJournal
    journal=RunJournal(args.output,bounded_io)
    run_intent=bounded_io(lambda:json.loads((args.output/'run-intent.json').read_text()))
    require(run_intent.get('schema')=='rv32i-run-journal-v1' and run_intent.get('run_id')==journal.run_id,
            'RUN_INTENT_IDENTITY_MISMATCH')
    selected=[r for r in SPEC['cases'] if not args.select or r['name'] in args.select]
    record={'status':'FAIL','acceptance':'CANDIDATE_ONLY','source_lock':SPEC['soc_revision'],
        'seed':SPEC['seed'],'suites':[dict(r,status='NOT RUN') for r in selected],
        'inventory':[r['name'] for r in SPEC['cases']],
        'requested_selection':list(args.select or []),'selected_inventory':[r['name'] for r in selected],
        'complete_inventory':not bool(args.select), 'coverage':'NOT RUN','randomization':'NOT RUN',
        'original_advanced_ALU_APB':'NOT RUN','error':None}
    session=Session(args.output,SPEC['advanced_seconds'])
    active_case=None
    try:
        journal.emit('worker_started',argv=[sys.executable,*sys.argv],cwd=os.getcwd(),pid=os.getpid(),
                     selected_inventory=record['selected_inventory'])
        provenance_start=len(session.commands)
        journal.emit('source_provenance_validation_started',soc_root=str(args.soc_root))
        expected=provenance(session,args.soc_root)
        provenance_receipts=[{'label':c.get('label'),'status':c.get('status'),'exit_code':c.get('exit_code'),
                              'process_complete':c.get('process_complete'),'finished_at':c.get('finished_at')}
                             for c in session.commands[provenance_start:]]
        require(expected['revision']==SPEC['soc_revision']==run_intent['source_locks']['soc_revision'],
                'SOC_SOURCE_LOCK_MISMATCH')
        record['execution_provenance']=expected
        journal.emit('source_provenance_observed',revision=expected['revision'],inputs=expected['inputs'],
                     command_receipts=provenance_receipts)
        record['qualification']=accept_qualification(args.qualification_json.parent,expected)
        record['amba_revision']=journal_command(session,journal,'amba-head',
            ['git','--no-optional-locks','-C',str(ROOT),'rev-parse','HEAD'],args.output,15).strip()
        require(not journal_command(session,journal,'amba-clean',
            ['git','--no-optional-locks','-C',str(ROOT),'status','--porcelain'],args.output,15).strip(),
            'AMBA_SOURCE_NOT_CLEAN')
        require(record['amba_revision']==run_intent['source_locks']['amba_revision'],
                'AMBA_REVISION_CHANGED_AFTER_INTENT')
        record['soc_inputs_before']=hashes(args.soc_root,('rtl','tb','programs','scripts'))
        record['amba_inputs_before']=hashes(ROOT,('verification/rv32_uvm',))
        record['amba_inputs_before']['scripts/run_rv32_soc.py']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        record['amba_inputs_before']['scripts/run_journal.py']=hashlib.sha256((ROOT/'scripts/run_journal.py').read_bytes()).hexdigest()
        require(record['soc_inputs_before']==run_intent['source_inputs_sha256']['soc'] and
                record['amba_inputs_before']==run_intent['source_inputs_sha256']['amba'],
                'EXECUTION_INPUTS_CHANGED_AFTER_INTENT')
        qualification_after={name:hashlib.sha256((args.qualification_json.parent/name).read_bytes()).hexdigest()
                             for name in ('results.json','outer.json','observation.json','controller.log')}
        require(qualification_after==run_intent['source_inputs_sha256']['qualification_bundle'],
                'QUALIFICATION_INPUTS_CHANGED_AFTER_INTENT')
        journal.emit('worker_intent_reconciled',run_id=run_intent['run_id'],amba_revision=record['amba_revision'],
                     soc_revision=expected['revision'],soc_input_count=len(record['soc_inputs_before']),
                     amba_input_count=len(record['amba_inputs_before']),qualification_inputs=qualification_after)
        record['simulator_version']=journal_command(session,journal,'version',
            [str(SIM/'vsim.exe'),'-version'],args.output,15).strip()
        journal.emit('worker_inputs_verified',soc_revision=expected['revision'],amba_revision=record['amba_revision'],
                     soc_file_count=len(record['soc_inputs_before']),amba_file_count=len(record['amba_inputs_before']))
        build=None
        for index,row in enumerate(record['suites'],1):
            active_case=row
            row['status']='FAIL'
            journal.emit('case_start',case=row['name'],kind=row['kind'],selected_index=index,
                         selected_count=len(record['suites']))
            try:
                if row['kind'] in ('functional','assertions'):
                    if build is None:
                        build=compile_design(session,args.soc_root,args.output,journal=journal)
                    row['result']=simulation(session,args.soc_root,args.output,build,row,journal=journal)
                elif row['kind']=='fault':
                    out=args.output/row['name'];out.mkdir()
                    cmd=[sys.executable,'-B',__file__,'--soc-root',str(args.soc_root),'--output',str(out),
                         '--qualification-json',str(args.qualification_json),'--fault-child',row['fault']]
                    journal.emit('command_launch_requested',case=row['name'],label='fault_child',argv=cmd,cwd=str(ROOT),budget_seconds=330)
                    receipt=run_owned(cmd,ROOT,out/'child.log',330,session.deadline-10)
                    row['child']=receipt
                    fields=dict(case=row['name'],label='fault_child',status=receipt.get('status'),
                                 exit_code=receipt.get('exit_code'),process_complete=receipt.get('process_complete'),
                                 finished_at=receipt.get('finished_at'),unresolved_owned=receipt.get('unresolved_owned'))
                    try:
                        require(receipt['status']=='COMPLETE' and receipt['process_complete'] and receipt['exit_code']==1 and
                            not receipt['unresolved_owned'], receipt.get('error') or 'FAULT_QUALIFICATION_FAILED')
                        child=bounded_io(lambda:json.loads((out/'fault-results.json').read_text()))
                        require(child.get('expected_detection') is True,'FAULT_QUALIFICATION_FAILED')
                    except Exception as exc:
                        emit_during_failure(journal,exc,'command_receipt_observed',**fields)
                        raise
                    row['result']=child
                    journal.emit('command_receipt_observed',**fields)
                else:
                    out=args.output/'portable';portable=Session(args.output,SPEC['portable_seconds'])
                    row['portable_commands']=portable.commands
                    cmd=[sys.executable,'-B',str(args.soc_root/'scripts/observe_execution.py'),'--output',str(out),
                         '--cwd',str(args.soc_root),'--budget',str(SPEC['portable_seconds']),'--',sys.executable,'-B',
                         str(args.soc_root/'scripts/soc_runner.py'),'regression','--output-dir',str(out),'--existing-output']
                    os.environ['MODELSIM_BIN']='C:/intelFPGA/20.1/modelsim_ase/win32aloem'
                    journal_command(portable,journal,'portable-enclosing',cmd,args.output,SPEC['portable_seconds']-10,
                                    required=('OBSERVED_EXECUTION_PASS',))
                    data,_,_=load_bundle(out)
                    require(data['status']=='PASS' and data['passed_runs']==data['expected_runs']==24 and
                        data['checker_qualification']['positive']==1 and data['checker_qualification']['expected_negative']==8,
                        'PORTABLE_INVENTORY')
                    row['result']={'runs':24,'checker':data['checker_qualification'],'commands':portable.commands}
                journal.emit('case_terminal',case=row['name'],outcome='PASS_CANDIDATE')
                row['status']='PASS'
                print('SOC_REQUIRED_PASS '+row['name'],flush=True)
            except KeyboardInterrupt as exc:
                row['status']='INCOMPLETE';row['error']='WORKER_INTERRUPTED'
                emit_during_failure(journal,exc,'case_terminal',case=row['name'],outcome='INCOMPLETE',diagnostic=type(exc).__name__)
                raise
            except Exception as exc:
                row['status']='FAIL';row['error']=str(exc)
                record['failed_case']=row['name']
                emit_during_failure(journal,exc,'case_terminal',case=row['name'],outcome='FAIL',diagnostic=str(exc))
                raise
            finally:
                active_case=None
        require(record['soc_inputs_before']==hashes(args.soc_root,('rtl','tb','programs','scripts')),'SOC_INPUT_CHANGED')
        after=hashes(ROOT,('verification/rv32_uvm',));after['scripts/run_rv32_soc.py']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        after['scripts/run_journal.py']=hashlib.sha256((ROOT/'scripts/run_journal.py').read_bytes()).hexdigest()
        require(record['amba_inputs_before']==after,'AMBA_INPUT_CHANGED')
        record['input_hashes_unchanged']=True;record['status']='PASS'
        journal.emit('worker_candidate_complete',selected_inventory=record['selected_inventory'],
                     input_hashes_unchanged=True)
    except KeyboardInterrupt as exc:
        record.update(status='FAIL',error='WORKER_INTERRUPTED',primary_failure=exception_record(exc,'worker'))
        emit_during_failure(journal,exc,'worker_interrupted',diagnostic=type(exc).__name__,active_case=active_case.get('name') if active_case else None)
        record['secondary_reporting_errors']=getattr(exc,'secondary_reporting_errors',[])
    except Exception as exc:
        record.update(status='FAIL',error=str(exc),primary_failure=exception_record(exc,'worker'))
        if isinstance(exc,BundleError):record['error_detail']=exc.details
        emit_during_failure(journal,exc,'worker_failed',diagnostic=str(exc),active_case=active_case.get('name') if active_case else None)
        record['secondary_reporting_errors']=getattr(exc,'secondary_reporting_errors',[])
    record['commands']=session.commands
    record['counts']={s:sum(r['status']==s for r in record['suites']) for s in ('PASS','FAIL','INCOMPLETE','NOT RUN')}
    code=persist_worker_result(record,journal,save_json,args.output/'results.json')
    print(json.dumps({k:record[k] for k in ('status','counts','error')}),flush=True)
    return code

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--soc-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--qualification-json',type=Path,required=True)
    p.add_argument('--select',nargs='+',choices=[r['name'] for r in SPEC['cases']])
    p.add_argument('--worker',action='store_true');p.add_argument('--existing-output',action='store_true')
    p.add_argument('--fault-child',choices=[r['fault'] for r in SPEC['cases'] if r['kind']=='fault'])
    p.add_argument('--controller-fixture-mode',choices=('normal','failure','bookkeeping','unconfirmed'))
    p.add_argument('--controller-fixture-fault',choices=('prelaunch-journal','finalization-ack','outer-missing'))
    args=p.parse_args();args.soc_root=args.soc_root.resolve();args.output=args.output.resolve()
    sys.path.insert(0,str(args.soc_root/'scripts'))
    import soc_exec as soc_exec_module
    from soc_exec import run_owned,bounded_io,save_json,FINALIZE_SECONDS
    from execution_evidence import finalize_controller
    from run_journal import RunJournal,read_events,reconcile
    if args.fault_child:
        require(not args.controller_fixture_mode,'CONTROLLER_FIXTURE_ARGUMENT_CONFLICT')
        return fault_child(args)
    if args.worker:
        require(not args.controller_fixture_mode,'CONTROLLER_FIXTURE_ARGUMENT_CONFLICT')
        return worker(args)
    require(not args.controller_fixture_fault or bool(args.controller_fixture_mode),
            'CONTROLLER_FIXTURE_FAULT_REQUIRES_FIXTURE_MODE')
    require(not args.controller_fixture_fault or
            ((args.controller_fixture_fault=='prelaunch-journal' and args.controller_fixture_mode=='normal') or
             (args.controller_fixture_fault=='finalization-ack' and args.controller_fixture_mode=='failure') or
             (args.controller_fixture_fault=='outer-missing' and args.controller_fixture_mode=='normal')),
            'CONTROLLER_FIXTURE_FAULT_MODE_MISMATCH')
    controller_run_id=uuid.uuid4().hex
    report={'status':'FAIL','outer_exit':1,'worker_exit':None,'error':None,
            'controller_run_id':controller_run_id,'controller_phase':'OUTPUT_PREPARATION',
            'worker_launch':{'requested':False,'observed':False,'requested_monotonic':None,
                             'observed_monotonic':None,'argv_sha256':None},
            'primary_controller_error':None,'primary_worker_error':None,
            'secondary_reporting_error':None,'finalization_error':None,
            'prelaunch_git_observations':[], 'prelaunch_source_validation':None}
    journal=None;intent=None;data=None
    phase='OUTPUT_PREPARATION'
    try:
        if not args.existing_output:bounded_io(lambda:args.output.mkdir(parents=True,exist_ok=False))
        budget=SPEC['enclosing_seconds'] if not args.select or 'portable_baseline' in args.select else SPEC['advanced_seconds']
        worker_argv_override=None;selected_override=None
        if args.controller_fixture_mode:
            require(not args.worker and not args.fault_child and not args.select and not args.existing_output,
                    'CONTROLLER_FIXTURE_ARGUMENT_CONFLICT')
            worker_argv_override=[sys.executable,'-B',str(ROOT/'scripts/controller_fixture_worker.py'),
                                  '--mode',args.controller_fixture_mode,'--output',str(args.output)]
            selected_override=['controller_fixture_case']
        worker_seconds=.5 if args.controller_fixture_mode=='unconfirmed' else budget-15
        phase='PRELAUNCH_JOURNAL'
        report['controller_phase']=phase
        journal,intent=prelaunch_journal(args,budget,worker_argv_override,selected_override,
                                         controller_run_id,args.controller_fixture_fault,
                                         prelaunch_observations=report['prelaunch_git_observations'],
                                         source_validation_sink=report)
        worker_argv=intent['worker_argv']
        phase='WORKER_LAUNCH_REQUESTED';report['controller_phase']=phase
        journal.emit('worker_launch_requested',argv=worker_argv,cwd=str(ROOT),budget_seconds=worker_seconds)
        report['worker_launch']={'requested':True,'observed':False,'requested_monotonic':time.monotonic(),
                                 'observed_monotonic':None,
                                 'argv_sha256':hashlib.sha256(json.dumps(worker_argv,separators=(',',':')).encode()).hexdigest()}
        # The parent relinquishes journal ownership before the worker can append.
        # A fresh instance is opened only after the executor confirms timely completion.
        journal=None
        phase='WORKER_EXECUTION';report['controller_phase']=phase
        receipt=run_owned(worker_argv,ROOT,args.output/'worker.log',worker_seconds)
        report['worker_launch']['observed']=True
        report['worker_launch']['observed_monotonic']=time.monotonic()
        report.update(worker=receipt,worker_exit=receipt.get('exit_code'),
                      primary_worker_error=receipt.get('error'))
        try:
            save_json(args.output/'worker-receipt.json',receipt)
            report['worker_receipt_persisted']=True
        except Exception as persist_exc:
            report['secondary_reporting_error']='WORKER_RECEIPT_PERSIST_FAILED:'+repr(persist_exc)
            raise
        if receipt.get('status')!='COMPLETE' or receipt.get('process_complete') is not True:
            report['secondary_reporting_error']='WORKER_COMPLETION_NOT_CONFIRMED'
            raise RuntimeError('WORKER_COMPLETION_NOT_CONFIRMED')
        if not args.controller_fixture_mode and receipt.get('exit_code')!=0:
            # Failure evidence is diagnostic only. Even if a candidate file was
            # eventually written, the worker's nonzero exit cannot be accepted.
            try:
                from soc_exec import read_log
                lines=[line for line in read_log(args.output/'worker.log').decode(errors='replace').splitlines()
                       if line.startswith('WORKER_FAILURE_EVIDENCE ')]
                require(len(lines)==1,'WORKER_FAILURE_EVIDENCE_MISSING_OR_DUPLICATE')
                report['worker_failure_evidence']=json.loads(lines[0].split(' ',1)[1])
                report['primary_worker_error']=report['worker_failure_evidence'].get('error') or report['primary_worker_error']
            except Exception as evidence_exc:
                report['worker_failure_evidence_read_error']=exception_record(evidence_exc,'worker_failure_evidence_read')
        journal=RunJournal(args.output,bounded_io)
        journal.emit('worker_receipt_observed',status=receipt.get('status'),process_complete=receipt.get('process_complete'),
                     exit_code=receipt.get('exit_code'),finished_at=receipt.get('finished_at'),
                     unresolved_owned=receipt.get('unresolved_owned'))
        data=bounded_io(lambda:json.loads((args.output/'results.json').read_text()))
        report['primary_worker_error']=report.get('worker_failure_evidence',{}).get('error') or data.get('error')
        selected=intent['selected_inventory']
        case_names=[r.get('name') for r in data.get('suites',[])]
        require(receipt.get('status')=='COMPLETE' and receipt.get('process_complete') is True and
                receipt.get('exit_code')==0 and not receipt.get('unresolved_owned') and data.get('status')=='PASS',
                'SOC_REQUIRED_FAILED')
        require(data.get('selected_inventory')==selected and case_names==selected and
                data.get('counts')=={'PASS':len(selected),'FAIL':0,'INCOMPLETE':0,'NOT RUN':0} and
                all(r.get('status')=='PASS' for r in data.get('suites',[])), 'SOC_SELECTED_RESULT_INVENTORY_MISMATCH')
        for name in selected:
            journal.emit('case_result_accepted',case=name,basis='VALIDATED_FINAL_RESULT_BUNDLE')
        report.update(status='PASS',outer_exit=0,selected_inventory=selected)
    except KeyboardInterrupt as exc:
        report.update(status='FAIL',outer_exit=1,error='OUTER_INTERRUPTED:'+type(exc).__name__)
        report['primary_controller_error']=exception_record(exc,phase)
        if journal is not None:
            try:
                journal.emit('outer_interrupted',diagnostic=type(exc).__name__)
            except Exception as reporting_exc:
                report['secondary_reporting_error']='OUTER_INTERRUPTION_JOURNAL_FAILED:'+repr(reporting_exc)
    except Exception as exc:
        report['error']=str(exc)
        report['primary_controller_error']=exception_record(exc,phase)
        if journal is not None:
            try: journal.emit('outer_failed',diagnostic=str(exc))
            except Exception as reporting_exc:
                report['secondary_reporting_error']='OUTER_FAILURE_JOURNAL_FAILED:'+repr(reporting_exc)
    if intent is not None:
        try:
            events=read_events(args.output/'progress.jsonl')
            accepted=[r['name'] for r in data.get('suites',[]) if report.get('outer_exit')==0 and r.get('status')=='PASS'] if data else []
            report['progress_reconciliation']=reconcile(intent,events,accepted)
            report['progress_sha256']=hashlib.sha256((args.output/'progress.jsonl').read_bytes()).hexdigest()
            report['intent_sha256']=hashlib.sha256((args.output/'run-intent.json').read_bytes()).hexdigest()
        except Exception as exc:
            report.update(status='FAIL',outer_exit=1,progress_reconciliation_error=str(exc))
            if report.get('worker') is not None:
                report['secondary_reporting_error']=report.get('secondary_reporting_error') or str(exc)
    phase='FINALIZATION';report['controller_phase']=phase
    original_module_bounded_io=soc_exec_module.bounded_io
    original_module_save_json=soc_exec_module.save_json
    fault_scope=None
    try:
        if args.controller_fixture_fault=='finalization-ack':
            outer_path=(args.output/'outer.json').resolve()
            fault_scope={'target_path':str(outer_path),'outer_save_calls':0,'bounded_ack_fault_calls':0}
            def missing_ack_outer_save(path,record):
                if Path(path).resolve()!=outer_path:
                    return original_module_save_json(path,record)
                fault_scope['outer_save_calls']+=1
                def missing_ack_outer_write(fn,seconds=FINALIZE_SECONDS,observations=None,_control=None):
                    fault_scope['bounded_ack_fault_calls']+=1
                    return original_module_bounded_io(fn,seconds,observations,'missing_ack')
                soc_exec_module.bounded_io=missing_ack_outer_write
                try:
                    return original_module_save_json(path,record)
                finally:
                    soc_exec_module.bounded_io=original_module_bounded_io
            # execution_evidence imports save_json at call time. This targets only
            # its outer.json persistence boundary; candidate read/hash stays normal.
            soc_exec_module.save_json=missing_ack_outer_save
        if args.controller_fixture_fault=='outer-missing':
            raise FileNotFoundError('CONTROLLED_OUTER_REPORT_MISSING')
        finalize_controller(args.output,report,args.output/'results.json')
        write_finalization_marker(args.output,report,controller_run_id,bounded_io,FINALIZE_SECONDS)
    except Exception as exc:
        report.update(status='FAIL',outer_exit=1)
        report['finalization_error']=exception_record(exc,phase)
        print('CONTROLLER_FINALIZATION_ERROR '+json.dumps(report['finalization_error'],sort_keys=True),flush=True)
    finally:
        soc_exec_module.bounded_io=original_module_bounded_io
        soc_exec_module.save_json=original_module_save_json
        if fault_scope is not None:
            print('CONTROLLER_ACK_FAULT_SCOPE '+json.dumps(fault_scope,sort_keys=True),flush=True)
    print(json.dumps({k:v for k,v in report.items() if k!='worker'}),flush=True)
    return report['outer_exit']

if __name__=='__main__':
    try:sys.exit(main())
    except Exception as exc:print('FAIL '+repr(exc),flush=True);sys.exit(1)

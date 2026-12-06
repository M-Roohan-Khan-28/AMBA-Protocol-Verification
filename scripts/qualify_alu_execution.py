"""Finite ALU adapter qualification; native and synthetic controls are labelled."""
import argparse
import copy
import json
from pathlib import Path
import sys
import time
from alu_execution import (ROOT, VENDOR, run, json_write, input_hashes, verify_dependency,
                           native_complete, require_runtime_command, validate_candidate,
                           soc_exec, execution_evidence)

NAMES=['normal','intended_nonzero','timeout_owned_tree','startup_failure',
       'native_receipt_required','unconfirmed_receipt_rejected','receipt_persistence_failure',
       'replaceable_result_persistence','result_persistence_failure',
       'candidate_legal','candidate_crlf_legal','candidate_missing_marker','candidate_duplicate_marker',
       'candidate_missing_case','candidate_changed_input','candidate_failed_case',
       'timeout_suppresses_dependent','unconfirmed_suppresses_dependent',
       'residual_library_lock_rejected','mandatory_persistence_suppresses','shared_absolute_deadline']


def require(value,code):
    if not value:raise RuntimeError(code)


def fixture(mode):
    import subprocess
    if mode=='normal':print('ALU_EXECUTION_FIXTURE_OK',flush=True);return 0
    if mode=='nonzero':print('ALU_EXECUTION_FIXTURE_NONZERO',flush=True);return 7
    if mode=='sleep':print('ALU_EXECUTION_FIXTURE_SLEEP',flush=True);time.sleep(20);return 0
    if mode=='tree':
        p=subprocess.Popen([sys.executable,'-B',__file__,'--fixture','sleep'])
        print('ALU_OWNED_CHILD_PID='+str(p.pid),flush=True);time.sleep(20);return 0
    raise ValueError(mode)


def expected_rejection(fn,code):
    try:fn()
    except Exception as exc:
        require(code in str(exc),'WRONG_DIAGNOSTIC:'+repr(exc));return repr(exc)
    raise RuntimeError('EXPECTED_REJECTION_MISSING:'+code)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--expected-env-sha',required=True)
    p.add_argument('--executor-qualification',type=Path,required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    inputs=input_hashes()
    report={'status':'FAIL','source_revision':a.expected_env_sha,'input_sha256':inputs,
            'cases':[{'name':n,'status':'NOT RUN'} for n in NAMES], 'acceptance':'CANDIDATE_ONLY',
            'scope':'Finite native ALU adapter controls plus labelled synthetic acceptance controls; no HDL'}
    receipts={}
    def command(mode):return [sys.executable,'-B',str(Path(__file__).resolve()),'--fixture',mode]
    try:
        verify_dependency()
        provenance=execution_evidence.provenance(soc_exec.Session(out,40),VENDOR)
        require(provenance['revision']==a.expected_env_sha,'QUALIFIER_SOURCE_REVISION')
        report['executor_qualification']=execution_evidence.accept_qualification(a.executor_qualification,provenance)
        for row in report['cases']:
            n=row['name'];row.update(status='FAIL',started_at=time.monotonic())
            wd=out/n;wd.mkdir()
            if n in ('normal','intended_nonzero','timeout_owned_tree','startup_failure'):
                row['kind']='native ALU command adapter'
                mode={'normal':'normal','intended_nonzero':'nonzero','timeout_owned_tree':'tree','startup_failure':'normal'}[n]
                argv=command(mode) if n!='startup_failure' else [str(wd/'missing.exe')]
                c,t=run(argv,wd,1.5 if n=='timeout_owned_tree' else 5,wd/'command.log')
                row['command']=c;receipts[n]=c
                if n=='startup_failure':
                    require('Missing executable' in c['native_receipt']['error'] and not c['native_receipt']['owned'],'STARTUP_DIAGNOSTIC')
                    expected_rejection(lambda:require_runtime_command(c),'ALU_COMMAND_NOT_ACCEPTED')
                elif n=='timeout_owned_tree':
                    require(c['timed_out'] and c['exit_code']==124 and c['process_tree_complete'],'TIMEOUT_OR_CLEANUP')
                    require(c['native_receipt']['error']=='COMMAND_DEADLINE' and len(c['native_receipt']['owned'])>=2,'TIMEOUT_TREE_NOT_OWNED')
                    require(all(x['wait']==0 for x in c['native_receipt']['owned']),'TIMEOUT_RETAINED_HANDLES')
                    expected_rejection(lambda:require_runtime_command(c),'ALU_COMMAND_NOT_ACCEPTED')
                else:
                    require_runtime_command(c)
                    require(c['exit_code']==(0 if n=='normal' else 7),'NATIVE_EXIT')
                    require(('ALU_EXECUTION_FIXTURE_OK' if n=='normal' else 'ALU_EXECUTION_FIXTURE_NONZERO') in t,'FIXTURE_MARKER')
            elif n in ('native_receipt_required','unconfirmed_receipt_rejected'):
                row['kind']='synthetic mutation of an actual retained receipt'
                c=copy.deepcopy(receipts['normal'])
                if n=='native_receipt_required':c.pop('native_receipt')
                else:c['native_receipt']['owned'][0]['wait']=258
                row['diagnostic']=expected_rejection(lambda:require_runtime_command(c),'ALU_COMMAND_NOT_ACCEPTED')
            elif n=='receipt_persistence_failure':
                row['kind']='native completed child then actual sidecar creation failure'
                (wd/'command.log.receipt.json').mkdir()
                row['diagnostic']=expected_rejection(lambda:run(command('normal'),wd,5,wd/'command.log'),'FINALIZATION_ERROR')
                require('ALU_EXECUTION_FIXTURE_OK' in (wd/'command.log').read_text(),'PERSISTENCE_CONTROL_CHILD_NOT_REACHED')
            elif n=='replaceable_result_persistence':
                row['kind']='real ALU bounded overwrite, flush/fsync/close/ACK'
                row['first']=json_write(wd/'result.json',{'value':1})
                row['second']=json_write(wd/'result.json',{'value':2})
                require(json.loads(soc_exec.read_log(wd/'result.json'))=={'value':2},'OVERWRITE_RESULT')
            elif n=='result_persistence_failure':
                row['kind']='actual invalid result target, no late acceptance'
                row['diagnostic']=expected_rejection(lambda:json_write(wd,{'status':'PASS'}),'FINALIZATION_ERROR')
            elif n.startswith('candidate_'):
                row['kind']='synthetic ALU candidate acceptance; not HDL or native proof'
                inv=json.loads((ROOT/'verification/alu_uvm/inventory.json').read_bytes())['required_substeps']
                c={'source_revision':a.expected_env_sha,'input_sha256':inputs,
                   'expected_inventory':[x['name'] for x in inv], 'required_selected':['smoke'],
                   'suites':[{'name':'smoke','status':'PASS'}], 'aggregate_exit_code':0,'milestone_pass':False,
                   'environment_inputs_unchanged':True,'environment_clean_after_execution':True,
                   'vendor_inputs_unchanged':True,'within_global_budget':True,
                   'command_attempts':[receipts['normal']], 'run_id':'synthetic-acceptance'}
                lock=json.loads((ROOT/'verification/alu_uvm/sources.json').read_bytes())
                c['source_lock']={'observed_revision':lock['revision'],
                                  'execution_files_sha256':lock['execution_sha256'], 'clean_after_execution':True}
                log='ALU_AGGREGATE_RESULT run=synthetic-acceptance required=1 passed=1 exit=0 milestone_pass=false\n'
                expected={'candidate_missing_marker':'ALU_AGGREGATE_MARKER','candidate_duplicate_marker':'ALU_AGGREGATE_MARKER',
                          'candidate_missing_case':'ALU_CANDIDATE_CASES','candidate_changed_input':'ALU_CANDIDATE_SOURCE_MISMATCH',
                          'candidate_failed_case':'ALU_REQUIRED_RESULT_FAILED'}
                if n=='candidate_missing_marker':log=''
                if n=='candidate_crlf_legal':log=log.replace('\n','\r\n')
                if n=='candidate_duplicate_marker':log+=log
                if n=='candidate_missing_case':c['suites']=[]
                if n=='candidate_changed_input':c['input_sha256']={}
                if n=='candidate_failed_case':c['suites'][0]['status']='FAIL'
                action=lambda:validate_candidate(c,log,a.expected_env_sha,['smoke'],inputs)
                if n in ('candidate_legal','candidate_crlf_legal'):action()
                else:row['diagnostic']=expected_rejection(action,expected[n])
            elif n in ('timeout_suppresses_dependent','unconfirmed_suppresses_dependent'):
                row['kind']='production InfrastructureGate over actual or explicitly mutated receipt; no dependent launch'
                from run_alu_uvm import InfrastructureGate
                c=copy.deepcopy(receipts['timeout_owned_tree'] if n.startswith('timeout') else receipts['normal'])
                if n.startswith('unconfirmed'):c['process_tree_complete']=False
                gate=InfrastructureGate();gate.observe(c)
                row['diagnostic']=expected_rejection(gate.check,'COMMAND_INFRASTRUCTURE_FAILURE')
                row['dependent_launches']=0
            elif n=='residual_library_lock_rejected':
                row['kind']='real disposable file with production library predicate'
                from run_alu_uvm import require_usable_library
                (wd/'_lockfile').write_bytes(b'qualification-only, not a simulator lock')
                row['diagnostic']=expected_rejection(lambda:require_usable_library(wd),'RESIDUAL_WORK_LIBRARY_LOCK')
            elif n=='mandatory_persistence_suppresses':
                row['kind']='actual mandatory ALU write error closes production launch gate'
                import run_alu_uvm as runner
                previous=runner.WRITE_GATE;gate=runner.InfrastructureGate();runner.WRITE_GATE=gate
                try:
                    row['write_diagnostic']=expected_rejection(lambda:runner.json_write(wd,{'status':'PASS'}),'FINALIZATION_ERROR')
                    row['diagnostic']=expected_rejection(gate.check,'MANDATORY_PERSISTENCE_FAILURE')
                    row['dependent_launches']=0
                finally:runner.WRITE_GATE=previous
            elif n=='shared_absolute_deadline':
                row['kind']='native ALU command cut off by earlier enclosing deadline; unchanged cleanup'
                deadline=time.monotonic()+1.5
                c,t=run(command('sleep'),wd,20,wd/'command.log',absolute_deadline=deadline)
                row['command']=c
                require(c['native_receipt']['deadline']==deadline and c['native_receipt']['error']=='COMMAND_DEADLINE'
                        and c['process_tree_complete'] and c['exit_code']==124,'ABSOLUTE_DEADLINE_FAILED')
            row.update(status='PASS',finished_at=time.monotonic())
            print('ALU_EXECUTION_CONTROL_PASS '+n,flush=True)
        require(input_hashes()==inputs,'QUALIFICATION_INPUTS_CHANGED')
        report['status']='PASS'
    except Exception as exc:
        report['error']=repr(exc);print('ALU_EXECUTION_CONTROL_FAILED '+repr(exc),flush=True)
    report['counts']={s:sum(c['status']==s for c in report['cases']) for s in ('PASS','FAIL','NOT RUN')}
    json_write(out/'results.json',report)
    print('ALU_EXECUTION_QUALIFICATION_'+report['status']+' checks='+str(len(NAMES)),flush=True)
    return int(report['status']!='PASS')


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--fixture':sys.exit(fixture(sys.argv[2]))
    sys.exit(main())

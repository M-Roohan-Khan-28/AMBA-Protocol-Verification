"""Finite COHERENT adapter qualification; native and synthetic controls are labelled."""
import argparse
import copy
import json
from pathlib import Path
import sys
import time
from coherent_execution import (ROOT, VENDOR, run, json_write, input_hashes, verify_dependency,
                           native_complete, require_runtime_command, validate_candidate, validate_structure,
                           soc_exec, execution_evidence)

NAMES=['normal','intended_nonzero','timeout_owned_tree','startup_failure',
       'native_receipt_required','unconfirmed_receipt_rejected','receipt_persistence_failure',
       'replaceable_result_persistence','result_persistence_failure',
       'candidate_legal','candidate_crlf_legal','candidate_missing_marker','candidate_duplicate_marker',
       'candidate_missing_case','candidate_changed_input','candidate_failed_case',
       'timeout_suppresses_dependent','unconfirmed_suppresses_dependent',
       'residual_library_lock_rejected','mandatory_persistence_suppresses','shared_absolute_deadline']
NAMES += ['wrong_exit_binding','wrong_argv_binding','wrong_cwd_binding','wrong_log_binding',
          'result_ack_missing','finalization_marker_missing','candidate_wrong_inventory','candidate_wrong_dut_lock']
NAMES += ['suite_legal','suite_missing_command','suite_wrong_kind','suite_wrong_count','suite_missing_marker','suite_wrong_simulator']


def require(vcoherente,code):
    if not vcoherente:raise RuntimeError(code)


def fixture(mode):
    import subprocess
    if mode=='normal':print('COHERENT_EXECUTION_FIXTURE_OK',flush=True);return 0
    if mode=='nonzero':print('COHERENT_EXECUTION_FIXTURE_NONZERO',flush=True);return 7
    if mode=='sleep':print('COHERENT_EXECUTION_FIXTURE_SLEEP',flush=True);time.sleep(20);return 0
    if mode=='tree':
        p=subprocess.Popen([sys.executable,'-B',__file__,'--fixture','sleep'])
        print('COHERENT_OWNED_CHILD_PID='+str(p.pid),flush=True);time.sleep(20);return 0
    raise VcoherenteError(mode)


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
            'scope':'Finite native COHERENT adapter controls plus labelled synthetic acceptance controls; no HDL'}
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
                row['kind']='native COHERENT command adapter'
                mode={'normal':'normal','intended_nonzero':'nonzero','timeout_owned_tree':'tree','startup_failure':'normal'}[n]
                argv=command(mode) if n!='startup_failure' else [str(wd/'missing.exe')]
                c,t=run(argv,wd,1.5 if n=='timeout_owned_tree' else 5,wd/'command.log')
                row['command']=c;receipts[n]=c
                if n=='startup_failure':
                    require('Missing executable' in c['native_receipt']['error'] and not c['native_receipt']['owned'],'STARTUP_DIAGNOSTIC')
                    expected_rejection(lambda:require_runtime_command(c),'COHERENT_COMMAND_NOT_ACCEPTED')
                elif n=='timeout_owned_tree':
                    require(c['timed_out'] and c['exit_code']==124 and c['process_tree_complete'],'TIMEOUT_OR_CLEANUP')
                    require(c['native_receipt']['error']=='COMMAND_DEADLINE' and len(c['native_receipt']['owned'])>=2,'TIMEOUT_TREE_NOT_OWNED')
                    require(all(x['wait']==0 for x in c['native_receipt']['owned']),'TIMEOUT_RETAINED_HANDLES')
                    expected_rejection(lambda:require_runtime_command(c),'COHERENT_COMMAND_NOT_ACCEPTED')
                else:
                    require_runtime_command(c)
                    require(c['exit_code']==(0 if n=='normal' else 7),'NATIVE_EXIT')
                    require(('COHERENT_EXECUTION_FIXTURE_OK' if n=='normal' else 'COHERENT_EXECUTION_FIXTURE_NONZERO') in t,'FIXTURE_MARKER')
            elif n in ('native_receipt_required','unconfirmed_receipt_rejected'):
                row['kind']='synthetic mutation of an actual retained receipt'
                c=copy.deepcopy(receipts['normal'])
                if n=='native_receipt_required':c.pop('native_receipt')
                else:c['native_receipt']['owned'][0]['wait']=258
                row['diagnostic']=expected_rejection(lambda:require_runtime_command(c),'COHERENT_COMMAND_NOT_ACCEPTED')
            elif n=='receipt_persistence_failure':
                row['kind']='native completed child then actual sidecar creation failure'
                (wd/'command.log.receipt.json').mkdir()
                row['diagnostic']=expected_rejection(lambda:run(command('normal'),wd,5,wd/'command.log'),'FINALIZATION_ERROR')
                require('COHERENT_EXECUTION_FIXTURE_OK' in (wd/'command.log').read_text(),'PERSISTENCE_CONTROL_CHILD_NOT_REACHED')
            elif n=='replaceable_result_persistence':
                row['kind']='real COHERENT bounded overwrite, flush/fsync/close/ACK'
                row['first']=json_write(wd/'result.json',{'vcoherente':1})
                row['second']=json_write(wd/'result.json',{'vcoherente':2})
                require(json.loads(soc_exec.read_log(wd/'result.json'))=={'vcoherente':2},'OVERWRITE_RESULT')
            elif n=='result_persistence_failure':
                row['kind']='actual invalid result target, no late acceptance'
                row['diagnostic']=expected_rejection(lambda:json_write(wd,{'status':'PASS'}),'FINALIZATION_ERROR')
            elif n.startswith('candidate_'):
                row['kind']='synthetic COHERENT candidate acceptance; not HDL or native proof'
                inv=json.loads((ROOT/'verification/coherent_uvm/inventory.json').read_bytes())['required_substeps']
                c={'source_revision':a.expected_env_sha,'input_sha256':inputs,
                   'status':'PASS','counts':{'PASS':1,'FAIL':0,'NOT RUN':0},
                   'expected_inventory':[x['name'] for x in inv], 'required_selected':['smoke'],
                   'suites':[{'name':'smoke','status':'PASS'}], 'aggregate_exit_code':0,'milestone_pass':False,
                   'environment_inputs_unchanged':True,'environment_clean_after_execution':True,
                   'vendor_inputs_unchanged':True,'within_global_budget':True,
                   'command_attempts':[receipts['normal']], 'run_id':'synthetic-acceptance'}
                lock=json.loads((ROOT/'verification/coherent_uvm/sources.json').read_bytes())
                c['source_lock']={'observed_revision':lock['revision'],
                                  'execution_files_sha256':lock['execution_sha256'], 'clean_after_execution':True}
                log='COHERENT_AGGREGATE_RESULT run=synthetic-acceptance required=1 passed=1 exit=0 milestone_pass=false\n'
                expected={'candidate_missing_marker':'COHERENT_AGGREGATE_MARKER','candidate_duplicate_marker':'COHERENT_AGGREGATE_MARKER',
                          'candidate_missing_case':'COHERENT_CANDIDATE_CASES','candidate_changed_input':'COHERENT_CANDIDATE_SOURCE_MISMATCH',
                          'candidate_failed_case':'COHERENT_REQUIRED_RESULT_FAILED',
                          'candidate_wrong_inventory':'COHERENT_CANDIDATE_INVENTORY',
                          'candidate_wrong_dut_lock':'COHERENT_CANDIDATE_DUT_LOCK'}
                if n=='candidate_missing_marker':log=''
                if n=='candidate_crlf_legal':log=log.replace('\n','\r\n')
                if n=='candidate_duplicate_marker':log+=log
                if n=='candidate_missing_case':c['suites']=[]
                if n=='candidate_changed_input':c['input_sha256']={}
                if n=='candidate_failed_case':c['suites'][0]['status']='FAIL'
                if n=='candidate_wrong_inventory':c['expected_inventory']=[]
                if n=='candidate_wrong_dut_lock':c['source_lock']['observed_revision']='0'*40
                action=lambda:validate_structure(c,log,a.expected_env_sha,['smoke'],inputs)
                if n in ('candidate_legal','candidate_crlf_legal'):action()
                else:row['diagnostic']=expected_rejection(action,expected[n])
            elif n in ('timeout_suppresses_dependent','unconfirmed_suppresses_dependent'):
                row['kind']='production InfrastructureGate over actual or explicitly mutated receipt; no dependent launch'
                from run_coherent_uvm import InfrastructureGate
                c=copy.deepcopy(receipts['timeout_owned_tree'] if n.startswith('timeout') else receipts['normal'])
                if n.startswith('unconfirmed'):c['process_tree_complete']=False
                gate=InfrastructureGate();gate.observe(c)
                row['diagnostic']=expected_rejection(gate.check,'COMMAND_INFRASTRUCTURE_FAILURE')
                row['dependent_launches']=0
            elif n=='residual_library_lock_rejected':
                row['kind']='real disposable file with production library predicate'
                from run_coherent_uvm import require_usable_library
                (wd/'_lockfile').write_bytes(b'qualification-only, not a simulator lock')
                row['diagnostic']=expected_rejection(lambda:require_usable_library(wd),'RESIDUAL_WORK_LIBRARY_LOCK')
            elif n=='mandatory_persistence_suppresses':
                row['kind']='actual mandatory COHERENT write error closes production launch gate'
                import run_coherent_uvm as runner
                previous=runner.WRITE_GATE;gate=runner.InfrastructureGate();runner.WRITE_GATE=gate
                try:
                    row['write_diagnostic']=expected_rejection(lambda:runner.json_write(wd,{'status':'PASS'}),'FINALIZATION_ERROR')
                    row['diagnostic']=expected_rejection(gate.check,'MANDATORY_PERSISTENCE_FAILURE')
                    row['dependent_launches']=0
                finally:runner.WRITE_GATE=previous
            elif n=='shared_absolute_deadline':
                row['kind']='native COHERENT command cut off by earlier enclosing deadline; unchanged cleanup'
                deadline=time.monotonic()+1.5
                c,t=run(command('sleep'),wd,20,wd/'command.log',absolute_deadline=deadline)
                row['command']=c
                require(c['native_receipt']['deadline']==deadline and c['native_receipt']['error']=='COMMAND_DEADLINE'
                        and c['process_tree_complete'] and c['exit_code']==124,'ABSOLUTE_DEADLINE_FAILED')
            elif n.startswith('wrong_'):
                row['kind']='synthetic field mismatch against actual retained native receipt'
                c=copy.deepcopy(receipts['normal'])
                field={'wrong_exit_binding':'exit_code','wrong_argv_binding':'command','wrong_cwd_binding':'cwd','wrong_log_binding':'log'}[n]
                c[field]=9 if field=='exit_code' else ['wrong.exe'] if field=='command' else str(wd/'wrong')
                row['diagnostic']=expected_rejection(lambda:require_runtime_command(c),'COHERENT_COMMAND_BINDING')
            elif n=='result_ack_missing':
                row['kind']='real bounded persistence with intentionally absent ACK; unchanged five seconds'
                row['diagnostic']=expected_rejection(lambda:json_write(wd/'result.json',{'value':1},_control='missing_ack'),'FINALIZATION_UNCONFIRMED')
            elif n=='finalization_marker_missing':
                row['kind']='existing accepted dependency bundle copied and deliberately stripped of its finalization marker'
                from coherent_execution import sha
                for filename in ['results.json','outer.json','observation.json','controller.log']:
                    (wd/filename).write_bytes(soc_exec.read_log(a.executor_qualification/filename))
                lines=(wd/'controller.log').read_bytes().splitlines(keepends=True)
                (wd/'controller.log').write_bytes(b''.join(x for x in lines if not x.startswith(b'EXECUTION_FINALIZED ')))
                obs=json.loads((wd/'observation.json').read_bytes());obs['controller_log_sha256']=sha((wd/'controller.log').read_bytes())
                json_write(wd/'observation.json',obs)
                row['diagnostic']=expected_rejection(lambda:execution_evidence.load_bundle(wd),'EXECUTION_FINALIZATION_MARKER_MISSING')
            elif n.startswith('suite_'):
                row['kind']='synthetic Coherent suite predicate; no simulator execution claimed'
                from run_coherent_uvm import validate_suite_payload
                entry=next(x for x in json.loads((ROOT/'verification/coherent_uvm/inventory.json').read_bytes())['required_substeps'] if x['name']=='smoke')
                counts={('pre_cancel' if k=='preaccept_cancelled' else k):v for k,v in entry['expected'].items()}
                counts.update(outstanding=0,observations=100,comparisons=1000)
                counts.update(entry.get('minimums',{}))
                suite={'name':'smoke','kind':'functional','counts':dict(counts),'commands':[{'command':['vsim.exe','-c','-onfinish','exit','-sv_seed','682016495','-L','uvm','-ini','fixture.ini','work.coherent_top','+SCENARIO=smoke','-do','fixture']} ]}
                log='# COH_UVM_PASS scenario=smoke '+' '.join(f'{k}={v}' for k,v in counts.items())+'\n'
                if n=='suite_missing_command':suite['commands']=[]
                if n=='suite_wrong_kind':suite['kind']='sva'
                if n=='suite_wrong_count':suite['counts']['accepted']=15
                if n=='suite_missing_marker':log=''
                if n=='suite_wrong_simulator':suite['commands'][0]['command'][0]='python.exe'
                action=lambda:validate_suite_payload(entry,suite,log)
                if n=='suite_legal':action()
                else:row['diagnostic']=expected_rejection(action,{'suite_missing_command':'SUITE_COMMAND_REQUIRED','suite_wrong_kind':'SUITE_IDENTITY','suite_wrong_count':'FUNCTIONAL_COUNTS','suite_missing_marker':'MISSING_OR_DUPLICATE_FUNCTIONAL_MARKER','suite_wrong_simulator':'SUITE_SIMULATOR_COMMAND'}[n])
            row.update(status='PASS',finished_at=time.monotonic())
            print('COHERENT_EXECUTION_CONTROL_PASS '+n,flush=True)
        require(input_hashes()==inputs,'QUALIFICATION_INPUTS_CHANGED')
        report['status']='PASS'
    except Exception as exc:
        report['error']=repr(exc);print('COHERENT_EXECUTION_CONTROL_FAILED '+repr(exc),flush=True)
    report['counts']={s:sum(c['status']==s for c in report['cases']) for s in ('PASS','FAIL','NOT RUN')}
    json_write(out/'results.json',report)
    print('COHERENT_EXECUTION_QUALIFICATION_'+report['status']+' checks='+str(len(NAMES)),flush=True)
    return int(report['status']!='PASS')


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--fixture':sys.exit(fixture(sys.argv[2]))
    sys.exit(main())

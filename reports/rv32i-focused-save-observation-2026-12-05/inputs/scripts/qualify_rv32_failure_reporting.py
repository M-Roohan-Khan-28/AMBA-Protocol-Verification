"""Three synthetic-command controls using the real worker and bounded journal/save.

Worker returns are in-process. No simulator or native execution child is launched.
A failed save is diagnostic evidence only, even if its file later becomes readable.
"""
import argparse
import copy
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch
import run_rv32_soc as runner
import run_journal

INVENTORY = (
    ('command_failure_and_journal_ack', False, True, False),
    ('unconfirmed_cleanup_and_journal_ack', True, True, False),
    ('primary_and_result_ack', True, True, True),
)


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def classify_case(row, expected_receipt, lose_result):
    """Classify captured memory/worker evidence; never infer save ACK from disk."""
    errors = []
    def check(ok, message):
        if not ok: errors.append(message)
    data = row.get('candidate_snapshot')
    evidence = row.get('failure_evidence')
    check(row.get('worker_exit') == 1, 'EXPECTED_WORKER_RETURN_1')
    check(not row.get('exception'), 'UNEXPECTED_SETUP_OR_WORKER_EXCEPTION')
    check(row.get('launched') == ['isa_w_first'], 'INTENDED_COMMAND_NOT_REACHED')
    check(row.get('journal_injection_armed') is True, 'INTENDED_JOURNAL_INJECTION_NOT_ARMED')
    check(isinstance(data, dict), 'CANDIDATE_SNAPSHOT_MISSING')
    check(isinstance(evidence, dict), 'FAILURE_EVIDENCE_MISSING_OR_INVALID')
    data = data if isinstance(data, dict) else {}
    evidence = evidence if isinstance(evidence, dict) else {}
    check(data.get('status') == 'FAIL' and data.get('acceptance') == 'CANDIDATE_ONLY'
          and data.get('error') == 'COMMAND_DEADLINE', 'UNEXPECTED_PRIMARY_FAILURE')
    check(data.get('counts') == {'PASS':0,'FAIL':1,'INCOMPLETE':0,'NOT RUN':1}, 'WORKER_CASE_ACCOUNTING')
    check(evidence.get('error') == 'COMMAND_DEADLINE' and
          evidence.get('failed_commands') == [expected_receipt], 'PRIMARY_RECEIPT_MISSING_OR_UNEXPECTED')
    secondary = evidence.get('secondary_reporting_errors')
    check(isinstance(secondary, list) and len(secondary) == 1, 'EXPECTED_SECONDARY_ERROR_MISSING_OR_INVALID')
    sec = secondary[0] if isinstance(secondary, list) and len(secondary) == 1 and isinstance(secondary[0],dict) else {}
    context = sec.get('operation_context')
    context = context if isinstance(context,dict) else {}
    exception = context.get('exception')
    exception = exception if isinstance(exception,dict) else {}
    observations = exception.get('structured_observations')
    observations = observations if isinstance(observations,list) else []
    reached = any(isinstance(x,dict) and x.get('phase') == 'injected_missing_ack' for x in observations)
    row['journal_injection_reached'] = reached
    check(context.get('operation') == 'append_event' and context.get('path') == row.get('progress_path')
          and exception.get('message') == 'FINALIZATION_UNCONFIRMED' and sec.get('cause_chain')
          and reached, 'EXPECTED_JOURNAL_ACK_LOSS_NOT_CONFIRMED')
    save = row.get('result_save')
    save = save if isinstance(save,dict) else {}
    check(save.get('calls') == 1, 'RESULT_SAVE_CALL_COUNT')
    persist = evidence.get('result_persistence_error')
    if lose_result:
        observations = persist.get('structured_observations',[]) if isinstance(persist,dict) else []
        observations = observations if isinstance(observations,list) else []
        reached = any(isinstance(x,dict) and x.get('phase') == 'injected_missing_ack' for x in observations)
        row['result_injection_reached'] = reached
        check(save.get('injection_armed') is True and save.get('accepted') is False
              and isinstance(persist,dict) and persist.get('message') == 'FINALIZATION_UNCONFIRMED'
              and reached, 'EXPECTED_RESULT_ACK_LOSS_NOT_CONFIRMED')
    else:
        row['result_injection_reached'] = False
        check(save.get('accepted') is True and not persist and not save.get('error'),
              'UNEXPECTED_RESULT_SAVE_REJECTION')
    check(not row.get('log_persistence_error'), 'WORKER_LOG_PERSISTENCE_FAILED')
    row.update(status='FAIL' if errors else 'PASS', diagnostics=errors,
               worker_case_counts=data.get('counts'), primary_failure=evidence.get('primary_failure') or data.get('primary_failure'),
               result_persistence_error=persist, native_child_launches=0)
    return row


def run_inventory(execute):
    rows = [{'name':spec[0], 'status':'NOT RUN', 'reason':'NOT_STARTED'} for spec in INVENTORY]
    for index,spec in enumerate(INVENTORY):
        try:
            rows[index] = execute(spec)
        except Exception as exc:
            rows[index].update(status='FAIL', exception=runner.exception_record(exc,'qualifier_control'),
                               diagnostics=['QUALIFIER_CONTROL_EXCEPTION'])
        if rows[index].get('status') != 'PASS':
            for row in rows[index+1:]: row['reason']='SUPPRESSED_AFTER_UNEXPECTED_FAILURE:'+spec[0]
            break
    counts = {s:sum(r['status']==s for r in rows) for s in ('PASS','FAIL','INCOMPLETE','NOT RUN')}
    return {'authority':'SYNTHETIC_COMMANDS_REAL_WORKER_REPORTING', 'inventory':[s[0] for s in INVENTORY],
            'cases':rows, 'counts':counts, 'exit':0 if counts['PASS']==len(INVENTORY) else 1,
            'worker_returns':'in-process, not native exits', 'simulator_launches':0}


def execute_case(a, spec, bundle, qualify, source, amba, soc_exec, execution_evidence):
    name, cleanup, lose_journal, lose_result = spec
    original_io, original_save = soc_exec.bounded_io, soc_exec.save_json
    selected=['isa_w_first','isa_varying_stalls']
    out=a.output/name
    row={'name':name,'status':'FAIL','progress_path':str(out/'progress.jsonl'),
         'launched':[],'journal_injection_armed':False,'result_save':{'calls':0,'accepted':None,'injection_armed':False}}
    captured=io.StringIO()
    unresolved=[{'pid':999,'creation_filetime':42,'wait':258,'exit_value':124}] if cleanup else []
    expected_receipt={'label':'isa_w_first','status':'FAIL','error':'COMMAND_DEADLINE',
                      'exit_code':124,'process_complete':not cleanup,'unresolved_owned':unresolved,
                      'cleanup_error':'OWNED_COMPLETION_UNCONFIRMED' if cleanup else None,
                      'finished_at':1.0,'synthetic':True}
    head='synthetic-amba-identity'
    class SyntheticSession:
        def __init__(self,*args): self.commands=[]
        def command(self,label,*args,**kwargs):
            if label=='isa_w_first':
                row['launched'].append(label); self.commands.append(dict(expected_receipt))
                raise RuntimeError('COMMAND_DEADLINE')
            require(label!='isa_varying_stalls','DEPENDENT_COMMAND_LAUNCHED')
            self.commands.append({'label':label,'status':'PASS','process_complete':True,'exit_code':0,
                                  'finished_at':1.0,'synthetic':True})
            return head if label=='amba-head' else '' if label=='amba-clean' else 'synthetic version'
    class ControlledJournal(run_journal.RunJournal):
        def emit(self,event,**fields):
            require(not self.broken,'BROKEN_JOURNAL_REENTERED')
            if lose_journal and event=='command_receipt_observed' and fields.get('label')=='isa_w_first':
                row['journal_injection_armed']=True
                original=self.bounded_io
                self.bounded_io=lambda fn,seconds: original_io(fn,seconds,_control='missing_ack')
                try:return super().emit(event,**fields)
                finally:self.bounded_io=original
            return super().emit(event,**fields)
    def controlled_save(path, record):
        row['candidate_snapshot']=copy.deepcopy(record)
        save=row['result_save']; save['calls']+=1
        try:
            if not lose_result:
                value=original_save(path,record)
            else:
                save['injection_armed']=True
                with patch.object(soc_exec,'bounded_io',lambda fn,seconds=soc_exec.FINALIZE_SECONDS,observations=None,_control=None:
                                  original_io(fn,seconds,observations,'missing_ack')):
                    value=original_save(path,record)
        except Exception as exc:
            save.update(accepted=False,error=runner.exception_record(exc,'controlled_result_save'))
            raise
        save['accepted']=True
        return value
    def simulation(session,soc,output,build,case,journal=None):
        return runner.journal_command(session,journal,case['name'],['synthetic'],output,120)
    with redirect_stdout(captured):
        try:
            original_io(lambda:out.mkdir())
            intent={'run_id':name,'selected_inventory':selected,
                    'source_locks':{'soc_revision':runner.SPEC['soc_revision'],'amba_revision':head},
                    'source_inputs_sha256':{'soc':source,'amba':amba,'qualification_bundle':qualify}}
            baseline=run_journal.RunJournal(out,original_io,create=True)
            baseline.write_intent(intent)
            with patch.object(soc_exec,'Session',SyntheticSession), patch.object(soc_exec,'save_json',controlled_save), \
                 patch.object(run_journal,'RunJournal',ControlledJournal), \
                 patch.object(execution_evidence,'provenance',lambda *args:{'revision':runner.SPEC['soc_revision'],'inputs':{}}), \
                 patch.object(execution_evidence,'accept_qualification',lambda *args:{'synthetic':True}), \
                 patch.object(runner,'compile_design',lambda *args,**kwargs:out), patch.object(runner,'simulation',simulation):
                row['worker_exit']=runner.worker(SimpleNamespace(output=out,soc_root=a.soc_root,select=selected,
                                                                 qualification_json=bundle/'results.json'))
        except Exception as exc:
            row['exception']=runner.exception_record(exc,'setup_or_worker')
    text=captured.getvalue()
    # Existing enclosing log retains the capture even if the separate log cannot finalize.
    print('CONTROL_WORKER_LOG_BEGIN '+name,flush=True)
    print(text,end='',flush=True)
    print('CONTROL_WORKER_LOG_END '+name,flush=True)
    try:
        evidence=[json.loads(x.split(' ',1)[1]) for x in text.splitlines() if x.startswith('WORKER_FAILURE_EVIDENCE ')]
        if len(evidence)==1: row['failure_evidence']=evidence[0]
        else: row['failure_evidence_count']=len(evidence)
    except Exception as exc: row['evidence_parse_error']=runner.exception_record(exc,'failure_evidence_parse')
    try: original_io(lambda:(out/'worker.log').write_text(text,encoding='utf-8',newline='\n'))
    except Exception as exc: row['log_persistence_error']=runner.exception_record(exc,'worker_log_save')
    return classify_case(row,expected_receipt,lose_result)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--soc-root',type=Path,required=True); p.add_argument('--output',type=Path,required=True)
    p.add_argument('--observe-io',action='store_true')
    a=p.parse_args()
    sys.path.insert(0,str(a.soc_root/'scripts'))
    import soc_exec, execution_evidence
    observer=None
    if a.observe_io:
        from observe_rv32_reporting_io import ReportingObserver
        observer=ReportingObserver(soc_exec); observer.install()
    report=None
    try:
        def prepare():
            a.output.mkdir(exist_ok=False)
            bundle=a.output/'synthetic-bundle';bundle.mkdir()
            for name in ('results.json','outer.json','observation.json','controller.log'):
                (bundle/name).write_text('synthetic reporting control\n',encoding='utf-8')
            qualify={n:hashlib.sha256((bundle/n).read_bytes()).hexdigest()
                     for n in ('results.json','outer.json','observation.json','controller.log')}
            source=runner.hashes(a.soc_root,('rtl','tb','programs','scripts'))
            amba=runner.hashes(runner.ROOT,('verification/rv32_uvm',))
            for name in ('run_rv32_soc.py','run_journal.py'):
                amba['scripts/'+name]=hashlib.sha256((runner.ROOT/'scripts'/name).read_bytes()).hexdigest()
            return bundle,qualify,source,amba
        bundle,qualify,source,amba=soc_exec.bounded_io(prepare)
        report=run_inventory(lambda spec:execute_case(a,spec,bundle,qualify,source,amba,soc_exec,execution_evidence))
    except Exception as exc:
        report=run_inventory(lambda spec:(_ for _ in ()).throw(exc))
    try:
        # Keep observation active through the actual final report save. Diagnostic
        # snapshots go to the enclosing log only, after the measured decision.
        return finish_report(report,a.output/'qualification.json',soc_exec.save_json)
    finally:
        if observer:
            observer.restore()
            print('REPORTING_IO_OBSERVATION '+json.dumps(observer.snapshot()),flush=True)


def finish_report(report,path,save):
    # Persist once after complete accounting; never accept a later-readable file as ACK.
    try:
        save(path,report)
    except Exception as exc:
        print('QUALIFICATION_REPORT_FAILURE_EVIDENCE '+json.dumps({'report':report,
              'persistence_error':runner.exception_record(exc,'qualification_report_save')}),flush=True)
        return 1
    print('QUALIFICATION_REPORT_ACCEPTED '+json.dumps(report),flush=True)
    if report['exit']==0: print('RV32_FAILURE_REPORTING_QUALIFICATION_PASS cases=3',flush=True)
    return report['exit']


if __name__=='__main__':
    raise SystemExit(main())

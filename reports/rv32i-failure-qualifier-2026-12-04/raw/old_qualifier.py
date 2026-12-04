"""Synthetic command receipts plus real bounded missing-ACK reporting controls.

No simulator or native child launches. The production worker and journal run;
command execution and provenance acceptance are deliberately synthetic here.
"""
import argparse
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


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--soc-root', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(exist_ok=False)
    sys.path.insert(0, str(a.soc_root / 'scripts'))
    import soc_exec
    import execution_evidence
    original_io = soc_exec.bounded_io
    original_save = soc_exec.save_json
    selected = ['isa_w_first', 'isa_varying_stalls']
    bundle = a.output / 'synthetic-bundle'
    bundle.mkdir()
    for name in ('results.json','outer.json','observation.json','controller.log'):
        (bundle/name).write_text('synthetic reporting control\n', encoding='utf-8')
    qualify = {n: hashlib.sha256((bundle/n).read_bytes()).hexdigest()
               for n in ('results.json','outer.json','observation.json','controller.log')}
    source = runner.hashes(a.soc_root, ('rtl','tb','programs','scripts'))
    amba = runner.hashes(runner.ROOT, ('verification/rv32_uvm',))
    for name in ('run_rv32_soc.py','run_journal.py'):
        amba['scripts/'+name]=hashlib.sha256((runner.ROOT/'scripts'/name).read_bytes()).hexdigest()
    results=[]
    for name, cleanup, lose_journal, lose_result in (
        ('command_failure_and_journal_ack',False,True,False),
        ('unconfirmed_cleanup_and_journal_ack',True,True,False),
        ('primary_and_result_ack',True,True,True),
    ):
        out=a.output/name;out.mkdir()
        head='synthetic-amba-identity'
        intent={'run_id':name,'selected_inventory':selected,
                'source_locks':{'soc_revision':runner.SPEC['soc_revision'],'amba_revision':head},
                'source_inputs_sha256':{'soc':source,'amba':amba,'qualification_bundle':qualify}}
        baseline=run_journal.RunJournal(out,original_io,create=True)
        baseline.write_intent(intent)
        launched=[];failed_emits=[];save_calls=[]
        unresolved=[{'pid':999,'creation_filetime':42,'wait':258,'exit_value':124}] if cleanup else []
        expected_receipt={'label':'isa_w_first','status':'FAIL','error':'COMMAND_DEADLINE',
                          'exit_code':124,'process_complete':not cleanup,'unresolved_owned':unresolved,
                          'cleanup_error':'OWNED_COMPLETION_UNCONFIRMED' if cleanup else None,
                          'finished_at':1.0,'synthetic':True}

        class SyntheticSession:
            def __init__(self,*args): self.commands=[]
            def command(self,label,*args,**kwargs):
                if label=='isa_w_first':
                    launched.append(label);self.commands.append(dict(expected_receipt))
                    raise RuntimeError('COMMAND_DEADLINE')
                require(label!='isa_varying_stalls','DEPENDENT_COMMAND_LAUNCHED')
                self.commands.append({'label':label,'status':'PASS','process_complete':True,
                                      'exit_code':0,'finished_at':1.0,'synthetic':True})
                return head if label=='amba-head' else '' if label=='amba-clean' else 'synthetic version'

        class ControlledJournal(run_journal.RunJournal):
            def emit(self,event,**fields):
                require(not self.broken,'BROKEN_JOURNAL_REENTERED')
                if lose_journal and event=='command_receipt_observed' and fields.get('label')=='isa_w_first':
                    failed_emits.append(event)
                    original=self.bounded_io
                    self.bounded_io=lambda fn,seconds: original_io(fn,seconds,_control='missing_ack')
                    try:return super().emit(event,**fields)
                    finally:self.bounded_io=original
                return super().emit(event,**fields)

        def controlled_save(path,record):
            save_calls.append(str(path))
            if not lose_result:return original_save(path,record)
            with patch.object(soc_exec,'bounded_io',lambda fn,seconds=soc_exec.FINALIZE_SECONDS,observations=None,_control=None:
                              original_io(fn,seconds,observations,'missing_ack')):
                return original_save(path,record)

        def simulation(session,soc,output,build,row,journal=None):
            return runner.journal_command(session,journal,row['name'],['synthetic'],output,120)

        captured=io.StringIO()
        with patch.object(soc_exec,'Session',SyntheticSession), patch.object(soc_exec,'save_json',controlled_save), \
             patch.object(run_journal,'RunJournal',ControlledJournal), \
             patch.object(execution_evidence,'provenance',lambda *args:{'revision':runner.SPEC['soc_revision'],'inputs':{}}), \
             patch.object(execution_evidence,'accept_qualification',lambda *args:{'synthetic':True}), \
             patch.object(runner,'compile_design',lambda *args,**kwargs:out), \
             patch.object(runner,'simulation',simulation), redirect_stdout(captured):
            code=runner.worker(SimpleNamespace(output=out,soc_root=a.soc_root,select=selected,
                                               qualification_json=bundle/'results.json'))
        text=captured.getvalue();(out/'worker.log').write_text(text,encoding='utf-8',newline='\n')
        data=json.loads((out/'results.json').read_text())
        evidence=[json.loads(x.split(' ',1)[1]) for x in text.splitlines() if x.startswith('WORKER_FAILURE_EVIDENCE ')]
        require(code==1 and len(evidence)==1,'EXPECTED_NONZERO_AND_FAILURE_EVIDENCE')
        e=evidence[0];sec=e['secondary_reporting_errors'][0]
        require(data['status']=='FAIL' and data['acceptance']=='CANDIDATE_ONLY' and data['error']=='COMMAND_DEADLINE','PRIMARY_LOST')
        require(data['counts']=={'PASS':0,'FAIL':1,'INCOMPLETE':0,'NOT RUN':1},'INVENTORY_NOT_SUPPRESSED')
        require(e['error']=='COMMAND_DEADLINE' and e['failed_commands']==[expected_receipt],'RECEIPT_LOST')
        require(launched==['isa_w_first'] and len(save_calls)==1 and len(failed_emits)==1,'UNEXPECTED_RETRY')
        context=sec['operation_context']
        require(context['operation']=='append_event' and context['path']==str(out/'progress.jsonl') and
                context['exception']['structured_observations'] and sec['cause_chain'],'SECONDARY_CONTEXT_LOST')
        require(bool(e['result_persistence_error'])==lose_result,'PERSISTENCE_FAILURE_MISSING_OR_UNEXPECTED')
        if lose_result:
            require(e['result_persistence_error']['message']=='FINALIZATION_UNCONFIRMED' and
                    e['result_persistence_error']['structured_observations'],'RESULT_ACK_EVIDENCE_LOST')
        results.append({'name':name,'status':'PASS','worker_exit':code,'counts':data['counts'],
                        'candidate_exists':True,'failure_evidence':e,'native_child_launches':0})
    report={'authority':'SYNTHETIC_REPORTING_ONLY','cases':results,'counts':{'PASS':len(results),'FAIL':0},'exit':0}
    original_save(a.output/'qualification.json',report)
    print('RV32_FAILURE_REPORTING_QUALIFICATION_PASS cases='+str(len(results)),flush=True)
    return 0


if __name__=='__main__':
    raise SystemExit(main())

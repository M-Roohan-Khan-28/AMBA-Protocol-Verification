"""Focused synthetic controls for the actual reporting qualifier decision path."""
import argparse,ast,copy,hashlib,io,json,sys
from contextlib import redirect_stdout
from pathlib import Path
import qualify_rv32_failure_reporting as q


def main():
    p=argparse.ArgumentParser()
    for name in ('soc-root','output','old-qualifier','historical-results','historical-log'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();sys.path.insert(0,str(a.soc_root/'scripts'))
    import soc_exec
    a.output.mkdir(exist_ok=False)
    old=soc_exec.bounded_io(lambda:a.old_qualifier.read_text(encoding='utf-8'))
    historical=soc_exec.bounded_io(lambda:json.loads(a.historical_results.read_text(encoding='utf-8')))
    log=soc_exec.bounded_io(lambda:a.historical_log.read_text(encoding='utf-8'))
    evidence=[json.loads(x.split(' ',1)[1]) for x in log.splitlines() if x.startswith('WORKER_FAILURE_EVIDENCE ')][0]
    expected={'label':'isa_w_first','status':'FAIL','error':'COMMAND_DEADLINE','synthetic':True}
    def valid(lose=False):
        obs=[{'phase':'operation_completed'},{'phase':'injected_missing_ack'}]
        secondary={'operation_context':{'operation':'append_event','path':'synthetic/progress.jsonl',
                    'exception':{'message':'FINALIZATION_UNCONFIRMED','structured_observations':obs}},
                   'cause_chain':[{'type':'FinalizationError'}]}
        return {'name':'synthetic','worker_exit':1,'launched':['isa_w_first'],'journal_injection_armed':True,
                'progress_path':'synthetic/progress.jsonl',
                'candidate_snapshot':{'status':'FAIL','acceptance':'CANDIDATE_ONLY','error':'COMMAND_DEADLINE',
                    'counts':{'PASS':0,'FAIL':1,'INCOMPLETE':0,'NOT RUN':1}},
                'failure_evidence':{'error':'COMMAND_DEADLINE','failed_commands':[expected],
                    'secondary_reporting_errors':[secondary],
                    'result_persistence_error':{'message':'FINALIZATION_UNCONFIRMED','structured_observations':obs} if lose else None},
                'result_save':{'calls':1,'accepted':not lose,'injection_armed':lose}}
    results=[]
    def check(name,fn):
        try:
            detail=fn();results.append({'name':name,'status':'PASS','detail':detail})
        except Exception as exc:results.append({'name':name,'status':'FAIL','error':repr(exc)})
    def classified(row, diagnostic=None,lose=False):
        got=q.classify_case(row,expected,lose)
        assert got['status']==('FAIL' if diagnostic else 'PASS'),got
        if diagnostic:assert diagnostic in got['diagnostics'],got
        return got
    check('intended-command-and-secondary',lambda:classified(valid()))
    check('intended-result-save-ack-loss',lambda:classified(valid(True),lose=True))
    def early():
        row=valid();row.update(candidate_snapshot=copy.deepcopy(historical),failure_evidence=copy.deepcopy(evidence),
                              launched=[],journal_injection_armed=False)
        row['result_save'].update(accepted=False,error={'message':'FINALIZATION_UNCONFIRMED'})
        return row
    check('early-journal-before-intended-command',lambda:classified(early(),'INTENDED_COMMAND_NOT_REACHED'))
    for absent in (False,True):
        def secondary_control(absent=absent):
            row=valid()
            if absent:row['failure_evidence'].pop('secondary_reporting_errors')
            else:row['failure_evidence']['secondary_reporting_errors']=[]
            return classified(row,'EXPECTED_SECONDARY_ERROR_MISSING_OR_INVALID')
        check('absent-secondary' if absent else 'empty-secondary',secondary_control)
    def save_rejected():
        row=valid();row['result_save']['accepted']=False
        row['failure_evidence']['result_persistence_error']={'message':'FINALIZATION_UNCONFIRMED'}
        return classified(row,'UNEXPECTED_RESULT_SAVE_REJECTION')
    check('unexpected-result-save-rejection',save_rejected)
    def missing_snapshot():
        row=valid();row.pop('candidate_snapshot')
        return classified(row,'CANDIDATE_SNAPSHOT_MISSING')
    check('missing-candidate-snapshot',missing_snapshot)
    def malformed_nested():
        row=valid();row['failure_evidence']['secondary_reporting_errors'][0]['operation_context']=[]
        row['result_save']=None
        return classified(row,'EXPECTED_JOURNAL_ACK_LOSS_NOT_CONFIRMED')
    check('malformed-nested-evidence',malformed_nested)
    def suppress():
        calls=[]
        def execute(spec):calls.append(spec[0]);return classified(early(),'INTENDED_COMMAND_NOT_REACHED')
        report=q.run_inventory(execute)
        assert len(calls)==1 and report['exit']==1
        assert report['counts']=={'PASS':0,'FAIL':1,'INCOMPLETE':0,'NOT RUN':2}
        assert all(r['reason'].startswith('SUPPRESSED') for r in report['cases'][1:])
        return report
    check('suppression-complete-three-control-accounting',suppress)
    def all_expected():
        def execute(spec):
            row=valid(spec[3]);row['name']=spec[0]
            return classified(row,lose=spec[3])
        report=q.run_inventory(execute)
        assert report['exit']==0 and report['counts']['PASS']==3
        return report
    check('three-intended-controls-accepted',all_expected)
    def old_new():
        tree=ast.parse(old); main_node=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='main')
        loop=next(x for x in main_node.body if isinstance(x,ast.For) and isinstance(x.target,ast.Tuple))
        start=next(i for i,x in enumerate(loop.body) if isinstance(x,ast.Expr) and isinstance(x.value,ast.Call)
                   and isinstance(x.value.func,ast.Name) and x.value.func.id=='require')
        segment=ast.Module(body=loop.body[start:],type_ignores=[])
        scope={'require':q.require,'code':1,'evidence':[evidence]}
        try:exec(compile(segment,str(a.old_qualifier),'exec'),scope)
        except IndexError as exc:old_result={'type':type(exc).__name__,'message':str(exc)}
        else:raise AssertionError('OLD_QUALIFIER_DID_NOT_RAISE_INDEXERROR')
        new=classified(early(),'INTENDED_COMMAND_NOT_REACHED')
        assert new['failure_evidence']==evidence and new['candidate_snapshot']==historical
        return {'old_post_worker_validation':old_result,'new':new,
                'scope':'actual old post-worker AST block; synthetic in-process values; no worker invocation'}
    check('old-indexerror-new-retained-failure',old_new)
    def report_loss():
        report=suppress();capture=io.StringIO()
        def fail(*args):raise soc_exec.FinalizationError('FINALIZATION_UNCONFIRMED',[{'phase':'ack_received','received':False}])
        with redirect_stdout(capture):code=q.finish_report(report,Path('synthetic.json'),fail)
        text=capture.getvalue();assert code==1 and 'QUALIFICATION_REPORT_FAILURE_EVIDENCE ' in text
        parsed=json.loads(text.split(' ',1)[1]);assert parsed['report']==report
        assert 'QUALIFICATION_REPORT_ACCEPTED' not in text
        return {'exit':code,'captured':parsed}
    check('qualification-report-rejection-enclosing-evidence',report_loss)
    report={'authority':'SYNTHETIC_IN_PROCESS_QUALIFIER_LOGIC','cases':results,
            'counts':{s:sum(r['status']==s for r in results) for s in ('PASS','FAIL')},
            'old_source_sha256':hashlib.sha256(old.encode()).hexdigest(),
            'qualifier_sha256':hashlib.sha256(Path(q.__file__).read_bytes()).hexdigest(),
            'native_worker_simulator_launches':0}
    soc_exec.save_json(a.output/'controls.json',report)
    print('FAILURE_QUALIFIER_CONTROLS '+json.dumps(report),flush=True)
    return int(report['counts']['FAIL']!=0)


if __name__=='__main__':raise SystemExit(main())

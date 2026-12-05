"""Single actual incomplete fixture under the locked eight-second enclosure."""
import argparse
import hashlib
import json
from pathlib import Path
import sys


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--soc-root',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False)
    here=Path(__file__).resolve().parent;amba=here/'amba';soc=a.soc_root.resolve()
    sys.path[:0]=[str(amba/'scripts'),str(soc/'scripts')]
    from soc_exec import run_owned,read_log,save_json
    from run_journal import read_events,reconcile
    command=[sys.executable,'-B',str(here/'observe_incomplete_fixture.py'),'--mode','incomplete',
             '--output',str(out/'fixture'),'--soc-root',str(soc)]
    r={'status':'FAIL','simulator_launches':0,'fixture_bound_seconds':8,
       'argv':command,'hashes':{str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in
           (Path(__file__),here/'observe_incomplete_fixture.py',amba/'scripts/journal_fixture.py',
            amba/'scripts/run_journal.py',amba/'scripts/qualify_run_journal.py',soc/'scripts/soc_exec.py')}}
    try:
        receipt=run_owned(command,amba,out/'fixture.log',8);r['receipt']=receipt
        text=read_log(out/'fixture.log').decode('utf-8',errors='replace')
        entries=[json.loads(line.split(' ',1)[1]) for line in text.splitlines()
                 if line.startswith('JOURNAL_FIXTURE_OBSERVATION ')]
        r['observations']=entries
        r['intended_marker_count']=text.splitlines().count('FIXTURE_ABRUPT_STOP_AFTER_DURABLE_START')
        r['fixture_result_exists']=(out/'fixture/fixture-result.json').exists()
        events=read_events(out/'fixture/progress.jsonl')
        intent=json.loads((out/'fixture/run-intent.json').read_text(encoding='utf-8'))
        rows=reconcile(intent,events);r['reconciliation']=rows
        checks={'owned_complete':receipt['status']=='COMPLETE' and receipt['process_complete'] is True and not receipt['unresolved_owned'],
                'native_exit_75':receipt['exit_code']==75,'marker':r['intended_marker_count']==1,
                'no_candidate':not r['fixture_result_exists'],'observed_incomplete':rows['cases'][0]['reconciliation']=='INCOMPLETE_NO_TERMINAL' and not rows['cases'][0]['accepted_completed_result'],
                'diagnostic_output_complete':len(entries)==1 and entries[0]['exit_intent']==75 and entries[0]['failure'] is None and len(entries[0]['operations'])==6 and all(x['outcome']=='ACCEPTED' and len(x['decision_inputs'])==1 for x in entries[0]['operations']),
                'no_tool_launch_marker':not any(x in text for x in ('vsim.exe','vlog.exe','TraceRpt'))}
        r['checks']=checks
        r['status']='PASS' if all(checks.values()) else 'FAIL'
    except Exception as exc:r['error']=repr(exc)
    r['qualifier_exit']=0 if r['status']=='PASS' else 1
    save_json(out/'qualification.json',r)
    print('FOCUSED_INCOMPLETE_RESULT '+json.dumps({'status':r['status'],'native_exit':r.get('receipt',{}).get('exit_code'),'qualifier_exit':r['qualifier_exit'],'checks':r.get('checks')}),flush=True)
    return r['qualifier_exit']


if __name__=='__main__':
    raise SystemExit(main())

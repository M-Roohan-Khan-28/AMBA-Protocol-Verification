"""One instrumented production Git invocation; late completion is observation only."""
import argparse,json,os,sys,time,hashlib,threading
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
assert not a.output.exists();a.output.mkdir()
sys.path.insert(0,str(a.repo/'scripts'))
from process_lifecycle import run,command_infrastructure_failed
source={str(p.relative_to(a.repo)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [a.repo/'scripts/process_lifecycle.py',a.repo/'scripts/run_alu_uvm.py']}
record,text=run(['git','--no-optional-locks','-C',str(a.repo),'rev-parse','HEAD'],a.repo,30,a.output/'git-001.log')
record_json=json.dumps(record,sort_keys=True)
writers=[t for t in threading.enumerate() if t.name=='command-evidence-writer']
late=[]
limit=time.monotonic()+20
for t in writers:
    start=time.monotonic();t.join(max(0,limit-time.monotonic()))
    late.append(dict(name=t.name,ident=t.ident,wait_seconds=time.monotonic()-start,thread_completed=not t.is_alive()))
assert json.dumps(record,sort_keys=True)==record_json
complete=all(not t.is_alive() for t in writers)
result={'scope':'instrumented production-helper short-command diagnostic, not integrated retry','command':record,'acknowledged_text':text,'input_sha256':source,'writer_completion_after_return':late,'all_writers_complete_before_final_hash':complete,'original_command_record_unchanged':True,'runner_process':'still executing; outer guard records termination'}
if complete:
    result['final_files_after_writer_completion']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in a.output.iterdir() if p.is_file()}
else:result['final_files_after_writer_completion']='NOT HASHED: writer incomplete; owning process will end; outer guard must confirm termination'
result['exit_code']=1 if command_infrastructure_failed(record) or not complete else 0
(a.output/'results.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'status':'PASS' if result['exit_code']==0 else 'FAIL','native_exit':record['exit_code'],'persistence_complete':record['persistence_complete'],'writer_complete_before_return':record.get('persistence',{}).get('writer_thread_complete'),'late_writers_complete':complete,'reason':record.get('reason'),'persistence':record.get('persistence')}),flush=True)
sys.exit(result['exit_code'])

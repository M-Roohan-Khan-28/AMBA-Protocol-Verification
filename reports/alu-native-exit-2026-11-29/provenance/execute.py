"""Serial task-owned outer guard, using the unchanged earlier helper revision."""
import argparse,hashlib,json,os,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--label',required=True);p.add_argument('--cwd',type=Path,required=True);p.add_argument('--bound',type=float,required=True);p.add_argument('command',nargs=argparse.REMAINDER);a=p.parse_args()
root=Path(__file__).resolve().parents[1]
assert a.label.replace('-','').isalnum() and a.cwd.resolve().is_relative_to(root)
assert a.command and a.command[0]=='--' and 0<a.bound<=600
cmd=a.command[1:];out=root/'records'/(a.label+'.json');assert not out.exists()
os.environ.update(TEMP=str(root/'tmp'),TMP=str(root/'tmp'),PYTHONOPTIMIZE='0',PYTHONDONTWRITEBYTECODE='1',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1')
helper=root.parent/'recovery-261129-c42e71/repo/scripts/process_lifecycle.py'
assert hashlib.sha256(helper.read_bytes()).hexdigest()=='848858e9083a1219deee67d53b5ea9c4a1d0bcd9f7ddb0983a503042e5ee3887'
sys.path.insert(0,str(helper.parent))
from process_lifecycle import run
from datetime import datetime,timezone
from ctypes import wintypes
sys.path.insert(0,str(root/'repo/scripts'))
# The old helper remains the imported execution authority; identity reader only.
from qualify_process_lifecycle import process_identity
checkpoint=root/'CHECKPOINT.json'
state={'status':'RUNNING','label':a.label,'command':cmd,'cwd':str(a.cwd),
       'outer_bound':a.bound,'launcher_identity':process_identity(os.getpid()),
       'active_owned_receipt':str(root/'records'/(a.label+'.log.receipt.json')),
       'started_utc':datetime.now(timezone.utc).isoformat(),
       'resume_instruction':'Reconcile launcher and owned receipt PID/creation identities before launching anything else.'}
checkpoint.write_text(json.dumps(state,indent=2),encoding='utf-8')
record,text=run(cmd,a.cwd,a.bound,root/'records'/(a.label+'.log'),drain_timeout=5)
state.update(status='COMPLETED',last_completed_command=cmd,exit_code=record['exit_code'],
             process_tree_complete=record['process_tree_complete'],finished_utc=datetime.now(timezone.utc).isoformat())
checkpoint.write_text(json.dumps(state,indent=2),encoding='utf-8')
record.update(outer_helper_source='9b1f1967d7072e571446e8972c47272628654e0b',outer_helper_sha256=hashlib.sha256(helper.read_bytes()).hexdigest(),outer_scope='Independent enclosing owned-job guard; not the helper under qualification')
with out.open('x',encoding='utf-8',newline='\n') as f:json.dump(record,f,indent=2)
print(json.dumps({k:record[k] for k in ('exit_code','timed_out','process_tree_complete','cleanup_complete','infrastructure_failure','seconds','sha256')}),flush=True)
sys.exit(record['exit_code'] if record['exit_code'] is not None and not record['infrastructure_failure'] else 1)

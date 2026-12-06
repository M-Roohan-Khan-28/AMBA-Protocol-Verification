"""Finite qualification of the same SoC command component; no HDL is launched."""
import json
import os
from pathlib import Path
import sys
import time
from soc_exec import Session, run_owned, save_json, read_log

from execution_evidence import inventory, provenance
NAMES = inventory()


def fixture(mode):
    import subprocess
    if mode == 'success': print('FIXTURE_OK',flush=True);return 0
    if mode == 'nonzero': print('FIXTURE_NONZERO',flush=True);return 7
    if mode == 'fatal': print('** Fatal: INTENTIONAL_ZERO_EXIT',flush=True);return 0
    if mode == 'sleep':
        print('FIXTURE_SLEEP',flush=True);time.sleep(20);return 0
    if mode == 'short_sleep':
        print('SHORT_CHILD',flush=True);time.sleep(.6);return 0
    if mode in ('tree','output','short_tree'):
        command=[sys.executable,'-B',__file__,'--fixture','short_sleep' if mode=='short_tree' else 'sleep']
        child=subprocess.Popen(command,close_fds=False)
        print('OWNED_CHILD_PID='+str(child.pid),flush=True)
        time.sleep(.3)
        print('ROOT_EXIT_WITH_CHILD',flush=True)
        return 0
    raise ValueError(mode)


def qualify(out, selected=None):
    out=Path(out)
    from acceptance_controls import NAMES as FOCUSED_NAMES
    names = NAMES if selected is None else FOCUSED_NAMES if selected == 'acceptance' else [selected]
    if any(n not in NAMES for n in names): raise ValueError('Unknown qualification name')
    report={'status':'FAIL','inventory':names,'complete_inventory':selected is None,'cases':[{'name':n,'status':'NOT RUN'} for n in names],
            'started_at':time.monotonic(),'error':None,'acceptance':'CANDIDATE_ONLY'}
    def require(ok, reason):
        if not ok: raise RuntimeError(reason)
    def command(mode): return [sys.executable,'-B',str(Path(__file__).resolve()),'--fixture',mode]
    try:
        report['provenance'] = provenance(Session(out, 40))
        for row in report['cases']:
            name=row['name']; row['status']='FAIL'; row['started_at']=time.monotonic()
            work=out/name; work.mkdir()
            session=Session(work,30)
            from acceptance_controls import NAMES as ACCEPTANCE_NAMES, control
            if name in ACCEPTANCE_NAMES:
                row.update(control(name, work))
            elif name in ('success_exit','intentional_nonzero','startup_failure','compiler_timeout','root_exit_descendant','descendant_output'):
                mode={'success_exit':'success','intentional_nonzero':'nonzero','startup_failure':'success',
                      'compiler_timeout':'sleep','root_exit_descendant':'tree','descendant_output':'output'}[name]
                argv=command(mode) if name!='startup_failure' else [str(work/'missing.exe')]
                rec=run_owned(argv,work,work/'command.log',1.5 if name=='compiler_timeout' else 5)
                row['receipt']=rec; row['kind']='native process'
                if name=='startup_failure':
                    require('Missing executable' in (rec['error'] or '') and not rec['owned'],'wrong startup diagnostic')
                else:
                    require(rec['process_complete'],'NATIVE_COMPLETION_UNCONFIRMED')
                    require(all(x['wait']==0 for x in rec['owned']),'retained handle not signalled')
                    text=read_log(work/'command.log').decode(errors='replace')
                    expected={'success_exit':('COMPLETE',0,'FIXTURE_OK'),
                              'intentional_nonzero':('COMPLETE',7,'FIXTURE_NONZERO'),
                              'compiler_timeout':('FAIL',124,'FIXTURE_SLEEP'),
                              'root_exit_descendant':('FAIL',0,'ROOT_EXIT_WITH_CHILD'),
                              'descendant_output':('FAIL',0,'ROOT_EXIT_WITH_CHILD')}[name]
                    require((rec['status'],rec['exit_code'])==expected[:2] and expected[2] in text,'wrong native outcome')
                    if name=='compiler_timeout': require(rec['error']=='COMMAND_DEADLINE','wrong timeout')
                    if name in ('root_exit_descendant','descendant_output'):
                        require(rec['error']=='ROOT_EXIT_WITH_ACTIVE_DESCENDANT' and len(rec['owned'])>=2,'descendant not retained')
            elif name=='short_descendant_completion':
                row['kind']='native root exit followed by natural descendant completion within unchanged bound'
                rec=run_owned(command('short_tree'),work,work/'command.log',5)
                row['receipt']=rec
                require(rec['status']=='COMPLETE' and rec['exit_code']==0 and rec['process_complete'],'short descendant not completed')
                require(len(rec['owned'])>=2 and all(x['wait']==0 for x in rec['owned']),'short descendant completion not retained')
                require(not any(x['event']=='termination_requested' for x in rec['events']),'natural child was terminated')
            elif name in ('missing_marker','unexpected_fatal'):
                row['kind']='native process plus log decision'
                expected='MISSING_REQUIRED_MARKER' if name=='missing_marker' else 'UNEXPECTED_DIAGNOSTIC'
                try:
                    session.command('command',command('success' if name=='missing_marker' else 'fatal'),work,5,
                                    required=('ABSENT_MARKER',) if name=='missing_marker' else (),
                                    forbidden=(r'\*\* Fatal:',))
                except RuntimeError as exc: require(str(exc)==expected,'wrong log failure: '+str(exc))
                else: raise RuntimeError('fault escaped')
                row['commands']=session.commands
            elif name=='finalization_error':
                row['kind']='real file finalization error (directory target)'
                try: save_json(work,{'status':'PASS'})
                except RuntimeError as exc:
                    require(str(exc).startswith('FINALIZATION_ERROR:'),'wrong finalization failure');row['diagnostic']=str(exc)
                else: raise RuntimeError('finalization fault escaped')
            elif name=='suppressed_inventory':
                row['kind']='native startup failure plus actual Session suppression'
                planned=[{'name':x,'status':'NOT RUN'} for x in ('first','second','third')]
                try: session.command('first',[str(work/'absent.exe')],work,5)
                except Exception: planned[0]['status']='FAIL'
                else: raise RuntimeError('missing executable accepted')
                try: session.command('second',command('success'),work,5)
                except RuntimeError as exc: require(str(exc)=='DEPENDENT_LAUNCH_SUPPRESSED','wrong suppression')
                else: raise RuntimeError('dependent launched')
                require(len(session.commands)==1,'extra command receipt')
                row['planned']=planned;row['commands']=session.commands
            elif name=='aggregate_deadline':
                row['kind']='native process with earlier aggregate deadline'
                rec=run_owned(command('sleep'),work,work/'command.log',20,absolute_deadline=time.monotonic()+1.5)
                row['receipt']=rec
                require(rec['error']=='COMMAND_DEADLINE' and rec['process_complete'] and rec['exit_code']==124,'aggregate deadline/cleanup failed')
            elif name=='unconfirmed_completion_decision':
                row['kind']='synthetic decision control; not native cleanup evidence'
                import soc_exec
                original=soc_exec.run_owned
                try:
                    soc_exec.run_owned=lambda *a,**k:{'status':'FAIL','process_complete':False,'error':'OWNED_COMPLETION_UNCONFIRMED','exit_code':124}
                    try: session.command('unconfirmed',command('success'),work,5)
                    except RuntimeError as exc: require(str(exc)=='OWNED_COMPLETION_UNCONFIRMED','wrong unconfirmed diagnostic')
                    else: raise RuntimeError('unconfirmed accepted')
                finally: soc_exec.run_owned=original
                try: session.command('dependent',command('success'),work,5)
                except RuntimeError as exc: require(str(exc)=='DEPENDENT_LAUNCH_SUPPRESSED','unconfirmed did not suppress')
                else: raise RuntimeError('unconfirmed dependent launched')
                row['commands']=session.commands
            else:
                row['kind']='actual entry-point preflight with absent tool; no HDL'
                mode={'stage_preflight':'stage','checker_preflight':'checker','aggregate_preflight':'regression'}[name]
                runner=Path(__file__).with_name('soc_runner.py')
                child_out=work/'entry'
                previous=os.environ.get('MODELSIM_BIN');os.environ['MODELSIM_BIN']=str(work/'absent-tools')
                try:
                    rec=run_owned([sys.executable,'-B',str(runner),mode,'--output-dir',str(child_out)],work,work/'entry.log',30)
                finally:
                    if previous is None: os.environ.pop('MODELSIM_BIN',None)
                    else: os.environ['MODELSIM_BIN']=previous
                row['receipt']=rec
                require(rec['process_complete'] and rec['exit_code']==1,'entry did not fail closed')
                outer=json.loads((child_out/'outer.json').read_text());row['outer']=outer
                data=json.loads((child_out/('RESULTS.json' if mode=='checker' else 'results.json')).read_text())
                require('tool' in data.get('error','').lower() or 'executable' in data.get('error','').lower(),'wrong preflight error')
                require(data.get('status',data.get('overall'))=='FAIL','preflight incorrectly passed')
                if mode=='regression': require(len(data['suppressed'])==24,'functional inventory incomplete')
                if mode=='checker': require(len(data['suppressed_cases'])==9,'checker inventory incomplete')
                row['child_result']=data
            row['finished_at']=time.monotonic();row['status']='PASS'
            print('QUALIFICATION_CASE_PASS '+name,flush=True)
        report['status']='PASS'
    except Exception as exc:
        report['error']=repr(exc)
        print('QUALIFICATION_FAIL '+repr(exc),flush=True)
    report['finished_at']=time.monotonic()
    report['counts']={s:sum(x['status']==s for x in report['cases']) for s in ('PASS','FAIL','NOT RUN')}
    save_json(out/'results.json',report)
    print(json.dumps({'status':report['status'],'counts':report['counts']}),flush=True)
    return 0 if report['status']=='PASS' else 1


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--fixture': sys.exit(fixture(sys.argv[2]))
    from soc_runner import launch
    if len(sys.argv)!=3 or sys.argv[1]!='--output-dir': raise SystemExit('Use --output-dir FRESH_DIRECTORY')
    sys.exit(launch('qualification',sys.argv[2],[]))

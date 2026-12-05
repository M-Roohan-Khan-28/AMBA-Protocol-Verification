"""Observe one production controller/worker run, with the original acceptance rules.

This external observer changes only the diagnostic entrypoint and adds supported
vsim reporting options. Native execution and bounded I/O decisions stay locked.
"""
import ctypes
from ctypes import wintypes
import hashlib
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
AMBA = HERE / 'amba'
sys.path.insert(0, str(AMBA / 'scripts'))
import run_rv32_soc as runner
import run_journal


def main():
    args = sys.argv[1:]
    if args[args.index('--select') + 1] != 'isa_w_first':
        raise RuntimeError('DIAGNOSTIC_SELECTION_MISMATCH')
    soc = Path(args[args.index('--soc-root') + 1])
    sys.path.insert(0, str(soc / 'scripts'))
    import soc_exec
    prelaunch = runner.prelaunch_journal
    command = runner.journal_command
    journal_bounded = run_journal.RunJournal._bounded
    original_identity = soc_exec.identity
    original_io = soc_exec.bounded_io
    images = {}; journal_events = []; dropped = {'images': 0, 'journal': 0}
    query = soc_exec.K.QueryFullProcessImageNameW
    query.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    query.restype = wintypes.BOOL

    def identity(handle):
        value = original_identity(handle)
        key = (value['pid'], value['creation_filetime'])
        if key not in images:
            if len(images) >= 256:
                dropped['images'] += 1
                return value
            buf = ctypes.create_unicode_buffer(32768); size = wintypes.DWORD(len(buf))
            begin = time.monotonic()
            ok = bool(query(handle,0,buf,ctypes.byref(size)))
            err = 0 if ok else ctypes.get_last_error()
            images[key] = {**value, 'query_start':begin,'query_return':time.monotonic(),
                           'api_success':ok,'error':err,'image':buf.value if ok else None}
        return value

    def observed_journal(self, phase, operation, path, fn, seconds):
        if len(journal_events) >= 100:
            dropped['journal'] += 1
            return journal_bounded(self,phase,operation,path,fn,seconds)
        rec = {'phase':phase,'operation':operation,'path':str(path),'entered':time.monotonic(),
               'limit':seconds,'observations':[]}
        saved = self.bounded_io
        def observe_io(callback, bound):
            return original_io(callback,bound,rec['observations'])
        self.bounded_io = observe_io
        try:
            value = journal_bounded(self,phase,operation,path,fn,seconds)
            rec['status']='COMPLETE';return value
        except BaseException as exc:
            rec['status']='FAILED';rec['exception']=runner.exception_record(exc,phase);raise
        finally:
            self.bounded_io=saved
            rec['returned']=time.monotonic();rec['observation_cap_reached']=len(rec['observations'])>=48
            journal_events.append(rec)

    def launch_worker(args_obj,budget,worker_argv_override=None,selected_override=None,controller_run_id=None,fixture_fault=None,prelaunch_observations=None,source_validation_sink=None):
        if worker_argv_override is not None or fixture_fault is not None:
            raise RuntimeError('DIAGNOSTIC_ONLY_NONFIXTURE')
        argv=[sys.executable,'-B',str(Path(__file__).resolve()),*args,'--worker']
        return prelaunch(args_obj,budget,argv,selected_override,controller_run_id,fixture_fault,
                         prelaunch_observations=prelaunch_observations,source_validation_sink=source_validation_sink)

    def observe_command(session,journal,label,argv,cwd,seconds,**kwargs):
        if label=='isa_w_first':
            assert seconds==120 and '-gSCENARIO=2' in argv and '-gDEPTH=1024' in argv
            argv=list(argv);argv.insert(1,'-stats')
            argv[argv.index('-do')+1]=('onerror {quit -force -code 1}; '
                'puts SOC_DIAGNOSTIC_LOAD_COMPLETE; puts SOC_DIAGNOSTIC_RUN_BEGIN; run -all; '
                'puts SOC_DIAGNOSTIC_RUN_RETURN; quit -force -code 0')
        return command(session,journal,label,argv,cwd,seconds,**kwargs)

    runner.prelaunch_journal=launch_worker
    runner.journal_command=observe_command
    run_journal.RunJournal._bounded=observed_journal
    soc_exec.identity=identity
    try:
        return runner.main()
    finally:
        runner.prelaunch_journal=prelaunch;runner.journal_command=command
        run_journal.RunJournal._bounded=journal_bounded;soc_exec.identity=original_identity
        print('WFIRST_DIAGNOSTIC_OBSERVATIONS '+json.dumps({
            'context':'worker' if '--worker' in args else 'controller',
            'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'identities':list(images.values()),'journal_operations':journal_events,
            'dropped':dropped}),flush=True)


if __name__=='__main__':
    raise SystemExit(main())

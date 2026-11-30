"""Separate SoC advanced gate; imports only the qualified, pinned SoC executor."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

SOC_REVISION='4c50d2236e4a38057d9145457f3bb2c1a81ee1d5'
ROOT=Path(__file__).resolve().parents[1]
BUDGET=450
SIM=Path('C:/MXR/Quartus/25.1/questa_fse/win64')
UVM=SIM.parent/'uvm-1.2'
INCLUDE=SIM.parent/'verilog_src/uvm-1.2/src'
BAD=(r'\*\*\s+(?:Error|Fatal):',r'^# UVM_(?:ERROR|FATAL).*?@',r'RV32_CAPABILITY_TIMEOUT')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--soc-root',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--qualification-json',type=Path,required=True)
    p.add_argument('--worker',action='store_true')
    p.add_argument('--existing-output',action='store_true')
    p.add_argument('--finalization-only',type=Path,help='Historical result content used solely as fixture data; NO HDL')
    args=p.parse_args();soc=args.soc_root.resolve();out=args.output.resolve()
    sys.path.insert(0,str(soc/'scripts'))
    from soc_exec import Session,run_owned,save_json,bounded_io
    from execution_evidence import provenance,accept_qualification,finalize_controller,sha,BundleError
    if not args.worker:
        report={'status':'FAIL','worker_exit':None,'outer_exit':1,'error':None}
        try:
            if not args.existing_output: bounded_io(lambda:out.mkdir(parents=True,exist_ok=False))
            r=run_owned([sys.executable,'-B',__file__,*sys.argv[1:],'--worker'],ROOT,out/'worker.log',BUDGET)
            report['worker']=r;report['worker_exit']=r['exit_code']
            data=bounded_io(lambda:json.loads((out/'results.json').read_text()))
            if r['status']!='COMPLETE' or not r['process_complete'] or r['exit_code']!=0 or data['status']!='PASS':
                raise RuntimeError('ADVANCED_GATE_FAILED')
            report.update(status='PASS',outer_exit=0)
        except Exception as exc:report['error']=str(exc)
        try:finalize_controller(out,report,out/'results.json')
        except Exception as exc:
            report.update(status='FAIL',outer_exit=1,error=str(exc))
        print(json.dumps({k:v for k,v in report.items() if k!='worker'}),flush=True)
        return report['outer_exit']
    record={'status':'FAIL','acceptance':'CANDIDATE_ONLY','scope':'capability gate only; not full SoC milestone',
            'suites':[{'name':n,'status':'NOT RUN'} for n in ['uvm_sva_legal','uvm_sva_expected_negative']],
            'source_lock':SOC_REVISION,'seed':682016495,'coverage':'NOT RUN','randomization':'NOT RUN',
            'original_advanced_ALU_APB':'NOT RUN','error':None,'commands':[]}
    session=Session(out,BUDGET-15)
    try:
        expected=provenance(session,soc)
        record['execution_provenance']=expected
        if expected['revision']!=SOC_REVISION:raise RuntimeError('SOC_SOURCE_LOCK_MISMATCH')
        record['qualification']=accept_qualification(args.qualification_json.parent,expected)
        head=session.command('soc-head',['git','--no-optional-locks','-C',str(soc),'rev-parse','HEAD'],out,15).strip()
        if head!=SOC_REVISION:raise RuntimeError('SOC_SOURCE_LOCK_MISMATCH')
        if session.command('soc-status',['git','--no-optional-locks','-C',str(soc),'status','--porcelain'],out,15).strip():
            raise RuntimeError('SOC_SOURCE_NOT_CLEAN')
        record['amba_revision']=session.command('amba-head',['git','--no-optional-locks','-C',str(ROOT),'rev-parse','HEAD'],out,15).strip()
        if session.command('amba-status',['git','--no-optional-locks','-C',str(ROOT),'status','--porcelain'],out,15).strip():
            raise RuntimeError('AMBA_SOURCE_NOT_CLEAN')
        files=[Path(__file__),soc/'scripts/soc_exec.py',ROOT/'verification/rv32_uvm/rv32_capability.sv']
        record['inputs']={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
        if args.finalization_only:
            fixture=bounded_io(lambda:args.finalization_only.read_bytes())
            data=json.loads(fixture)
            if data.get('counts')!={'PASS':2,'FAIL':0,'NOT RUN':0}:
                raise RuntimeError('FINALIZATION_FIXTURE_INVALID')
            record.update(scope='FINALIZATION_ONLY; historical simulation content is fixture data, NO HDL',
                          fixture_sha256=sha(fixture),fixture_counts=data['counts'],hdl_invocations=0,status='PASS')
            # NOT RUN suite rows remain explicit; this is not a capability PASS.
        else:
            record['simulator_version']=session.command('version',[str(SIM/'vsim.exe'),'-version'],out,15).strip()
            if not UVM.is_dir() or not (INCLUDE/'uvm_macros.svh').is_file():raise RuntimeError('UVM_LIBRARY_MISSING')
            build=out/'build';build.mkdir()
            session.command('vlib',[str(SIM/'vlib.exe'),'work'],build,30)
            session.command('compile',[str(SIM/'vlog.exe'),'-sv','-L',str(UVM),'+incdir+'+str(INCLUDE),str(files[-1])],build,120,forbidden=BAD)
            for case,row in enumerate(record['suites']):
                row['status']='FAIL'
                do='onerror {quit -force -code 1}; run -all; quit -force -code 0'
                argv=[str(SIM/'vsim.exe'),'-c','-onfinish','stop','-sv_seed','682016495','-L',str(UVM),'work.rv32_capability']
                if case:argv+=['+NEGATIVE']
                argv+=['-do',do]
                text=session.command(row['name'],argv,build,120,required=(rf'^# RV32_CAPABILITY_PASS negative={case} detections={case}\s*$',),forbidden=BAD)
                detections=re.findall(r'^# RV32_ASSERT_DETECTED (\w+) time=',text,re.M)
                if detections!=(['CAP_ACK'] if case else []):raise RuntimeError('WRONG_ASSERTION_DETECTION')
                row.update(status='PASS',detections=detections)
            record['status']='PASS'
    except Exception as exc:
        record['error']=str(exc)
        if isinstance(exc,BundleError):record['error_detail']=exc.details
    return finish(record,session,out)


def finish(record,session,out):
    from soc_exec import save_json
    record['commands']=session.commands
    record['counts']={s:sum(x['status']==s for x in record['suites']) for s in ['PASS','FAIL','NOT RUN']}
    save_json(out/'results.json',record)
    print(json.dumps({k:record[k] for k in ['status','counts','error']}),flush=True)
    return 0 if record['status']=='PASS' else 1


if __name__=='__main__':
    try:sys.exit(main())
    except Exception as exc:print('FAIL '+repr(exc),flush=True);sys.exit(1)

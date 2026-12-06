"""Serial, finite Coherent UVM/SVA worker behind the unchanged owned executor."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time
import uuid
from coherent_execution import (ROOT, VENDOR, run, json_write as persisted_json_write,
    input_hashes, sha, verify_dependency, require_runtime_command,
    validate_retained_command, validate_fault_child, command_infrastructure_failed, accept_coherent_qualification, soc_exec)
from coherent_faults import FAULTS

SEED=682016495
SIM=Path('C:/MXR/Quartus/25.1/questa_fse/win64')
UVM=SIM.parent/'uvm-1.2'
INCLUDE=SIM.parent/'verilog_src/uvm-1.2/src'
PORTABLE=Path('C:/intelFPGA/20.1/modelsim_ase/win32aloem')
DO='onerror {quit -force -code 1}; run -all; quit -force -code 0'
WRITE_GATE=None

def require(value,code):
    if not value:raise RuntimeError(code)

class InfrastructureGate:
    def __init__(self):self.blocker=None
    def block(self,reason):
        if self.blocker is None:self.blocker=str(reason)
    def observe(self,record):
        if command_infrastructure_failed(record):self.block('COMMAND_INFRASTRUCTURE_FAILURE')
    def check(self):
        if self.blocker:raise RuntimeError(self.blocker)

def require_usable_library(directory):
    directory=Path(directory)
    require(directory.is_dir(),'WORK_LIBRARY_MISSING')
    require(not any(p.is_file() and (p.name.lower()=='_lockfile' or p.name.lower().endswith(('_lock','.lock')))
                    for p in directory.rglob('*')),'RESIDUAL_WORK_LIBRARY_LOCK')

def json_write(path,value):
    try:return persisted_json_write(path,value)
    except Exception as exc:
        if WRITE_GATE:WRITE_GATE.block('MANDATORY_PERSISTENCE_FAILURE')
        raise

def clean(command,text,allow_fatal=False):
    require_runtime_command(command)
    require(command['exit_code']==0,'TOOL_EXIT')
    require(not re.search(r'\*\*\s*(Error|Fatal)\b|Errors:\s*[1-9]|svverification|licen[cs]e.*(?:fail|unavailable)',text,re.I),'SIMULATOR_ERROR')
    require(not re.search(r'^# UVM_ERROR .*?@|UVM_ERROR\s*:\s*[1-9]',text,re.M),'UVM_ERROR')
    if not allow_fatal:require(not re.search(r'^# UVM_FATAL .*?@|UVM_FATAL\s*:\s*[1-9]',text,re.M),'UVM_FATAL')

def parse_functional(text,entry,marker='COH_UVM_PASS'):
    lines=re.findall(r'^# '+re.escape(marker)+r' (.*)$',text,re.M)
    require(len(lines)==1,'MISSING_OR_DUPLICATE_FUNCTIONAL_MARKER')
    values=dict(re.findall(r'(\w+)=([^\s]+)',lines[0]))
    require(values.pop('scenario')==entry['scenario'],'SCENARIO_IDENTITY')
    counts={k:int(v) for k,v in values.items()}
    for k,v in entry['expected'].items():
        require(counts.get('pre_cancel' if k=='preaccept_cancelled' else k)==v,'ACCOUNTING_'+k)
    require(counts['issued']==counts['accepted']+counts['pre_cancel'] and
            counts['accepted']==counts['completed']+counts['aborted'] and counts['outstanding']==0,'ACCOUNTING_RECONCILIATION')
    require(counts['observations']>0 and counts['comparisons']>counts['observations'],'EMPTY_ORACLE')
    for field,minimum in entry.get('minimums',{}).items():require(counts.get(field,-1)>=minimum,'REQUIRED_OBSERVATION_'+field)
    require(not re.search(r'^# COH_ASSERT ',text,re.M),'FUNCTIONAL_ASSERTION_FAILURE')
    return counts

def validate_suite_payload(entry,row,text,raw_fault=False):
    """Same pure semantic checks used by parent acceptance and labelled controls."""
    require(row.get('name')==entry['name'] and row.get('kind')==entry['kind'],'SUITE_IDENTITY')
    records=row.get('commands',[]);require(len(records)==1,'SUITE_COMMAND_REQUIRED')
    argv=records[0].get('command',[])
    require(argv and Path(argv[0]).name.lower()=='vsim.exe','SUITE_SIMULATOR_COMMAND')
    ini_option='-modelsimini' if entry['kind']=='portable' else '-ini'
    require(ini_option in argv and '-do' in argv and '-c' in argv and '-onfinish' in argv,'SUITE_ARGUMENTS')
    require(argv[-2]=='-do','SUITE_DO_POSITION')
    if entry['kind']!='portable':
        require('-sv_seed' in argv and argv[argv.index('-sv_seed')+1]==str(SEED) and '-L' in argv,'SUITE_CONFIGURATION')
    if entry['kind']=='sva':
        require('work.coherent_sva_control' in argv and '+CONTROL='+entry['name'] in argv and '+PROPERTY='+entry['property'] in argv
                and ('+NEGATIVE' in argv)==entry['negative'],'SVA_COMMAND')
        detections=re.findall(r'^# COH_ASSERT (\w+) at=',text,re.M)
        require(detections==([entry['property']] if entry['negative'] else []) and row.get('detections')==detections,'ASSERTION_DIAGNOSTICS')
        marker=f"COH_SVA_PASS name={entry['name']} expected={int(entry['negative'])} observed={len(detections)}"
        require(text.count(marker)==1 and '$finish' in text,'ASSERTION_COMPLETION')
    elif entry['kind']=='portable':
        require('work.'+entry['top'] in argv and all(x in argv for x in entry.get('plus',[])),'BASELINE_COMMAND')
        markers=re.findall(entry['pattern'],text,re.M)
        require(len(markers)==1 and row.get('marker')==markers[0] and '$finish' in text and 'Errors: 0, Warnings: 0' in text,'BASELINE_CONTRACT')
        values={k:int(v) for k,v in re.findall(r'(contention_waits|waits|simultaneous|busy_waits|invalidation_waits)=(\d+)',markers[0])}
        for k,v in entry.get('minimums',{}).items():require(values.get(k,-1)>=v,'BASELINE_'+k)
    else:
        require('work.coherent_top' in argv and '+SCENARIO='+entry['scenario'] in argv,'FUNCTIONAL_COMMAND')
        if raw_fault and entry['fault']!='missing_marker':
            require(re.findall(r'^# UVM_FATAL .*?\[(\w+)\]',text,re.M)==[entry['diagnostic']]
                    and re.findall(r'^# UVM_FATAL\s*:\s*(\d+)\s*$',text,re.M)==['1']
                    and 'COH_UVM_PASS' not in text,'FAULT_DIAGNOSTIC')
        else:
            counts=parse_functional(text,entry)
            require(row.get('functional_counts' if raw_fault else 'counts')==counts,'FUNCTIONAL_COUNTS')

def main():
    global WRITE_GATE
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--expected-env-sha',required=True)
    p.add_argument('--execution-qualification',type=Path,required=True)
    p.add_argument('--absolute-deadline',type=float,required=True)
    p.add_argument('--select',nargs='+');p.add_argument('--raw-fault');p.add_argument('--source-cache',type=Path)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);(out/'tmp').mkdir()
    os.environ.update(TEMP=str(out/'tmp'),TMP=str(out/'tmp'),PYTHONOPTIMIZE='0',PYTHONDONTWRITEBYTECODE='1',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1')
    gate=InfrastructureGate();WRITE_GATE=gate;deadline=a.absolute_deadline
    inv=json.loads((ROOT/'verification/coherent_uvm/inventory.json').read_bytes())['required_substeps']
    names=[x['name'] for x in inv]
    require(not a.select or len(set(a.select))==len(a.select) and set(a.select)<=set(names),'INVALID_SELECTION')
    entries=[x for x in inv if not a.select or x['name'] in a.select]
    require(not a.raw_fault or len(entries)==1 and entries[0]['name']=='fault_'+a.raw_fault and a.source_cache,'FAULT_ARGUMENTS')
    report={'run_id':uuid.uuid4().hex,'status':'FAIL','source_revision':a.expected_env_sha,'input_sha256':input_hashes(),
       'expected_inventory':names,'required_selected':[x['name'] for x in entries],
       'suites':[{'name':x['name'],'kind':x['kind'],'status':'NOT RUN'} for x in entries],
       'command_attempts':[],'aggregate_exit_code':1,'milestone_pass':False,'seed':SEED,
       'functional_coverage':'NOT RUN','constrained_randomization':'NOT RUN','original_advanced_alu_apb':'NOT RUN',
       'command':[sys.executable,*sys.argv],'started_at':time.monotonic(),'absolute_deadline':deadline,
       'dependency_origin':'5fa85d0db3ec959defdf602d9c614fd145dfcb14'}
    def invoke(argv,cwd,log,seconds=120):
        gate.check();require(time.monotonic()<deadline-10,'GLOBAL_TIMEOUT')
        try:c,t=run(argv,cwd,seconds,log,absolute_deadline=deadline-10)
        except Exception as exc:gate.block('COMMAND_EVIDENCE_FAILURE:'+repr(exc));raise
        report['command_attempts'].append(c);gate.observe(c);gate.check();require_runtime_command(c)
        return c,t
    def git(repo,*args):
        c,t=invoke(['git','--no-optional-locks','-C',str(repo),*args],repo,out/f'git-{len(report["command_attempts"]):03d}.log',30)
        require(c['exit_code']==0,'GIT_FAILURE:'+t);return t.strip()
    def build(name,source,sv=True):
        wd=out/name;wd.mkdir();bin=SIM if sv else PORTABLE
        # Explicit local mapping, installed files remain unchanged.
        ini=wd/'modelsim.ini';ini.write_bytes(('[Library]\nwork = '+(wd/'work').as_posix()+'\nothers = '+(bin.parent/'modelsim.ini').as_posix()+'\n').encode())
        c,t=invoke([bin/'vlib.exe','work'],wd,wd/'vlib.log',30);clean(c,t)
        files=[source/x for x in lock['execution_files'] if x.endswith('.sv') and (not sv or x.startswith('rtl/'))]
        if sv:files += [ROOT/'verification/coherent_uvm'/x for x in ['coherent_if.sv','coherent_pkg.sv','coherent_sva.sv','coherent_top.sv','coherent_sva_control.sv']]
        argv=[bin/'vlog.exe','-sv','-modelsimini',ini,'-work','work']
        if sv:argv += ['-L',UVM,'+incdir+'+str(INCLUDE)]
        c,t=invoke([*argv,*files],wd,wd/'compile.log');clean(c,t)
        require('Errors: 0' in t,'COMPILE_SUMMARY');require_usable_library(wd/'work')
        return {'directory':wd,'ini':ini,'bin':bin,'ini_sha256':sha(ini.read_bytes()),'compile':c}
    def simulation(entry,wd,b):
        require_usable_library(b['directory']/'work');require(sha(b['ini'].read_bytes())==b['ini_sha256'],'INI_CHANGED')
        kind=entry['kind'];plus=[];sv=kind!='portable'
        top='coherent_sva_control' if kind=='sva' else 'coherent_top'
        if kind=='sva':
            plus=['+CONTROL='+entry['name'],'+PROPERTY='+entry['property']]
            if entry['negative']:plus+=['+NEGATIVE']
        elif sv:plus=['+SCENARIO='+entry['scenario'],'+PLAN='+(ROOT/'verification/coherent_uvm'/(entry['scenario']+'.plan')).as_posix()]
        else:top=entry['top'];plus=entry.get('plus',[])
        do=DO if sv else 'run -all; quit -f'
        if entry.get('capture') and not a.raw_fault:
            signals=' '.join('/coherent_top/b/'+x for x in ['clk','rst_n','req_valid','req_ready','req_write','req_addr','req_wdata','req_strb','rsp_valid','rsp_ready','rsp_rdata','mem_ready','inv_valid','inv_ack','core_req','core_ack','core_pc'])
            do='onerror {quit -force -code 1}; vcd file capture.vcd; vcd add '+signals+'; run -all; vcd flush; quit -force -code 0'
        argv=[b['bin']/'vsim.exe','-c','-onfinish','exit']
        if sv:argv+=['-voptargs=+acc','-sv_seed',str(SEED),'-L',UVM]
        argv+=['-ini' if sv else '-modelsimini',b['ini'].as_posix(),'work.'+top,*plus,'-do',do]
        c,t=invoke(argv,wd,wd/'simulation.log');clean(c,t,allow_fatal=bool(a.raw_fault))
        require_usable_library(b['directory']/'work')
        return c,t
    lock=json.loads((ROOT/'verification/coherent_uvm/sources.json').read_bytes())
    source=a.source_cache or out/'dut';builds={};failure=None
    try:
        verify_dependency();require(git(ROOT,'rev-parse','HEAD')==a.expected_env_sha and not git(ROOT,'status','--porcelain'),'ENVIRONMENT_NOT_CLEAN')
        report['execution_qualification']=accept_coherent_qualification(a.execution_qualification,a.expected_env_sha)
        if not a.source_cache:
            c,t=invoke(['git','clone','--no-checkout','--config','core.autocrlf=false','--config','core.longpaths=true',
                'https://github.com/M-Roohan-Khan-28/RV32I-Coherent-Memory-SoC.git',source],out,out/'clone.log',180)
            require(c['exit_code']==0,'DUT_CLONE_FAILED')
            git(source,'sparse-checkout','set','rtl','tb','scripts');git(source,'checkout','--detach',lock['revision'])
        require(git(source,'rev-parse','HEAD')==lock['revision'] and not git(source,'status','--porcelain'),'DUT_REVISION_OR_DIRTY')
        actual={x:sha((source/x).read_bytes()) for x in lock['execution_files']}
        require(actual==lock['execution_sha256'],'DUT_BYTES')
        report['source_lock']={'observed_revision':lock['revision'],'execution_files_sha256':actual}
        report['tools']={}
        vendor_files=[SIM/'vsim.exe',SIM/'vlog.exe',SIM.parent/'modelsim.ini',INCLUDE/'uvm_pkg.sv',INCLUDE/'uvm_macros.svh']
        vendor_files += [f for f in UVM.rglob('*') if f.is_file()]
        report['installed_input_sha256']={str(f):sha(f.read_bytes()) for f in vendor_files}
        for name,bin in [('questa',SIM),('modelsim',PORTABLE)]:
            c,t=invoke([bin/'vsim.exe','-version'],out,out/(name+'-version.log'),15);clean(c,t);report['tools'][name]=t.strip()
        for row,entry in zip(report['suites'],entries):
            if failure:row['reason']='PRIOR_REQUIRED_FAILURE: '+failure;continue
            row['status']='FAIL';row['started_at']=time.monotonic();wd=out/entry['name'];wd.mkdir()
            try:
                if entry['kind']=='fault' and not a.raw_fault:
                    require(any(r['name']==entry['passing_control'] and r['status']=='PASS' for r in report['suites']),'PASSING_CONTROL_REQUIRED')
                    c,t=invoke([sys.executable,'-B',__file__,'--output',wd/'child','--expected-env-sha',a.expected_env_sha,
                        '--execution-qualification',a.execution_qualification,'--absolute-deadline',str(deadline-15),
                        '--select',entry['name'],'--raw-fault',entry['fault'],'--source-cache',source],ROOT,wd/'child.log',300)
                    require(c['exit_code']==1,'EXPECTED_CHILD_NONZERO')
                    child=json.loads(soc_exec.read_log(wd/'child/results.json'))
                    validate_fault_child(entry,c,child,t,a.expected_env_sha,report['input_sha256'])
                    row.update(child_wrapper_exit=1,child_command=c,child_result=child)
                else:
                    if entry['kind']=='fault':
                        fault=entry['fault']
                        mutated=wd/'fault-source';mutated.mkdir()
                        for x in lock['execution_files']:
                            if x.endswith('.sv') and x.startswith('rtl/'):
                                target=mutated/x;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((source/x).read_bytes())
                        if fault!='missing_marker':
                            path,old,new,_,_=FAULTS[fault];f=mutated/path;original=f.read_bytes();s=original.decode();require(s.count(old)==1,'FAULT_ANCHOR_NOT_UNIQUE')
                            f.write_bytes(s.replace(old,new).encode());row['mutation']={'path':path,'before_sha256':sha(original),'after_sha256':sha(f.read_bytes()),'old':old,'new':new}
                        b=build('build-fault',mutated)
                    else:
                        k='portable' if entry['kind']=='portable' else 'uvm'
                        if k not in builds:builds[k]=build('build-'+k,source,k!='portable')
                        b=builds[k]
                    c,t=simulation(entry,wd,b);row['commands']=[c]
                    if entry['kind']=='sva':
                        detections=re.findall(r'^# COH_ASSERT (\w+) at=',t,re.M)
                        require(detections==([entry['property']] if entry['negative'] else []),'ASSERTION_DIAGNOSTICS')
                        marker=f"COH_SVA_PASS name={entry['name']} expected={int(entry['negative'])} observed={len(detections)}"
                        require(t.count(marker)==1 and '$finish' in t,'ASSERTION_COMPLETION');row['detections']=detections
                    elif entry['kind']=='portable':
                        matches=re.findall(entry['pattern'],t,re.M);require(len(matches)==1 and '$finish' in t and 'Errors: 0, Warnings: 0' in t,'BASELINE_CONTRACT')
                        values={k:int(v) for k,v in re.findall(r'(contention_waits|waits|simultaneous|busy_waits|invalidation_waits)=(\d+)',matches[0])}
                        for field,minimum in entry.get('minimums',{}).items():require(values.get(field,-1)>=minimum,'BASELINE_'+field)
                        row['marker']=matches[0]
                    elif a.raw_fault:
                        fatals=re.findall(r'^# UVM_FATAL .*?\[(\w+)\]',t,re.M)
                        if entry['fault']=='missing_marker':
                            row['functional_counts']=parse_functional(t,entry);require(not fatals,'UNRELATED_FATAL')
                            try:parse_functional(t,entry,marker='COH_INTENTIONALLY_ABSENT_REQUIRED_MARKER')
                            except RuntimeError as exc:
                                require(str(exc)=='MISSING_OR_DUPLICATE_FUNCTIONAL_MARKER','WRONG_MARKER_DIAGNOSTIC')
                                row['intended_fault']=True;raise
                            raise RuntimeError('EXPECTED_MARKER_REJECTION_MISSING')
                        require(fatals==[entry['diagnostic']] and 'COH_UVM_PASS' not in t,'WRONG_FAULT_DIAGNOSTIC:'+str(fatals))
                        require(re.findall(r'^# UVM_FATAL\s*:\s*(\d+)\s*$',t,re.M)==['1'],'FAULT_FATAL_SUMMARY')
                        row['intended_fault']=True;raise RuntimeError('INTENDED_FAULT:'+entry['diagnostic'])
                    else:row['counts']=parse_functional(t,entry)
                    if entry.get('capture') and not a.raw_fault:
                        data=(wd/'capture.vcd').read_bytes();require(bool(data),'MISSING_CAPTURE');row['waveform']={'path':str(wd/'capture.vcd'),'bytes':len(data),'sha256':sha(data)}
                if entry['kind']!='fault':validate_suite_payload(entry,row,t)
                row['status']='PASS'
            except Exception as exc:row['reason']=repr(exc);failure=entry['name']+': '+repr(exc)
            row['finished_at']=time.monotonic();print('COHERENT_STEP '+row['name']+' '+row['status']+' '+row.get('reason',''),flush=True)
            json_write(out/'results.json',report)
    except Exception as exc:report['error']=repr(exc);failure=repr(exc)
    try:
        if report.get('source_lock'):
            report['source_lock']['clean_after_execution']=not git(source,'status','--porcelain') and all(sha((source/x).read_bytes())==h for x,h in lock['execution_sha256'].items())
        report['environment_inputs_unchanged']=input_hashes()==report['input_sha256'] and git(ROOT,'rev-parse','HEAD')==a.expected_env_sha
        report['environment_clean_after_execution']=not git(ROOT,'status','--porcelain')
        verify_dependency();report['vendor_inputs_unchanged']=True
        require(all(sha(Path(f).read_bytes())==h for f,h in report.get('installed_input_sha256',{}).items()),'INSTALLED_INPUT_CHANGED')
    except Exception as exc:report['preservation_error']=repr(exc);failure=failure or repr(exc)
    report['within_global_budget']=time.monotonic()<deadline
    if gate.blocker:report['infrastructure_blocker']=gate.blocker
    ok=not failure and not gate.blocker and all(r['status']=='PASS' for r in report['suites']) and report.get('environment_inputs_unchanged') and report.get('environment_clean_after_execution') and report.get('vendor_inputs_unchanged') and report['within_global_budget'] and report.get('source_lock',{}).get('clean_after_execution')
    report.update(status='PASS' if ok else 'FAIL',aggregate_exit_code=0 if ok else 1,milestone_pass=bool(ok and not a.select and not a.raw_fault),acceptance='CANDIDATE_ONLY',finished_at=time.monotonic())
    report['counts']={s:sum(x['status']==s for x in report['suites']) for s in ['PASS','FAIL','NOT RUN']}
    json_write(out/'results.json',report)
    print(f"COHERENT_AGGREGATE_RESULT run={report['run_id']} required={len(entries)} passed={report['counts']['PASS']} exit={report['aggregate_exit_code']} milestone_pass={str(report['milestone_pass']).lower()}",flush=True)
    return report['aggregate_exit_code']

if __name__=='__main__':sys.exit(main())

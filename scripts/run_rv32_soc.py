"""Bounded deterministic CPU/AXI UVM regression using the qualified SoC executor.

Faults mutate disposable compilation inputs only. A parent qualification requires
the intended diagnostic, completed native ownership, and an actual child exit 1.
No coverage, randomization, full compliance or physical implementation claim.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / 'verification/rv32_uvm'
SPEC = json.loads((ENV / 'inventory.json').read_text())
SIM = Path('C:/MXR/Quartus/25.1/questa_fse/win64')
UVM = SIM.parent / 'uvm-1.2'
INC = SIM.parent / 'verilog_src/uvm-1.2/src'
BAD = (r'\*\*\s+(?:Error|Fatal):', r'^# UVM_(?:ERROR|FATAL).*?@', r'SOC_WATCHDOG')


def require(ok, why):
    if not ok: raise RuntimeError(why)


def hashes(base, directories):
    return {p.relative_to(base).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for d in directories for p in sorted((base/d).rglob('*')) if p.is_file()}


def mutation(soc, out, name):
    changes = {
        'data': ('rtl/cpu/alu.sv', 'ALU_ADD: alu_result = operand_a + operand_b;', 'ALU_ADD: alu_result = operand_a + operand_b + 32\'d1;'),
        'address': ('rtl/axi/axi_lite_master.sv', 'axi.araddr<=req_addr;', 'axi.araddr<=req_addr+32\'d4;'),
        'control': ('rtl/cpu/riscv_core.sv', 'assign debug_reg_write=debug_retire && reg_write && rd!=0;', 'assign debug_reg_write=debug_retire && reg_write && rd!=0 && 1\'b0;'),
        'duplicate_write': ('rtl/axi/axi_lite_master.sv', 'WRITE: if(axi.bvalid && axi.bready) begin response_error<=axi.bresp!=0; state<=DONE; end', 'WRITE: if(axi.bvalid && axi.bready) begin response_error<=axi.bresp!=0; state<=WRITE; axi.awvalid<=1; axi.wvalid<=1; end'),
        'duplicate_read': ('rtl/axi/axi_lite_master.sv', 'response_data<=axi.rdata; response_error<=axi.rresp!=0; state<=DONE;', 'response_data<=axi.rdata; response_error<=axi.rresp!=0; state<=READ; axi.arvalid<=1;'),
        'progress': ('verification/rv32_uvm/rv32_soc_uvm.sv', 'wire ro=count[4]>=delay_for(4);', "wire ro=1'b0;")}
    if name == 'fetch':
        original = soc/'programs/isa.hex'; data = original.read_text().splitlines()
        before = data[0]; data[0] = f'{int(before,16) ^ (1<<20):08x}'
        target = out/'mutated.hex'; target.write_text('\n'.join(data)+'\n', newline='\n')
        return {str(original): target}, {'path':str(original),'before':before,'after':data[0],
            'original_sha256':hashlib.sha256(original.read_bytes()).hexdigest(),
            'mutated_sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
    rel, before, after = changes[name]
    original = (ROOT if rel.startswith('verification/') else soc)/rel
    data = original.read_text(); require(data.count(before)==1, 'MUTATION_ANCHOR_NOT_UNIQUE')
    target = out/Path(rel).name; target.write_text(data.replace(before,after), newline='\n')
    return {str(original):target}, {'path':rel,'before':before,'after':after,
        'original_sha256':hashlib.sha256(original.read_bytes()).hexdigest(),
        'mutated_sha256':hashlib.sha256(target.read_bytes()).hexdigest()}


def compile_design(session, soc, out, replacements=None):
    replacements = replacements or {}
    build = out/'build'; build.mkdir()
    files = [soc/x for x in (soc/'scripts/cpu.f').read_text().split()]
    files = [soc/'tb/axi_lite_if.sv', *files, soc/'rtl/memory/sram.sv',
             soc/'rtl/axi/axi_lite_master.sv', soc/'rtl/axi/axi_lite_slave.sv',
             ENV/'rv32_soc_uvm.sv', ENV/'rv32_soc_assertions.sv']
    session.command('vlib', [str(SIM/'vlib.exe'),'work'], build, 30)
    session.command('compile', [str(SIM/'vlog.exe'),'-sv','-L',str(UVM),
        '+incdir+'+str(INC), '+incdir+'+str(ENV),
        *[str(replacements.get(str(f), f)) for f in files]], build, SPEC['compile_seconds'], forbidden=BAD)
    return build


def simulation(session, soc, out, build, row, replacements=None):
    replacements = replacements or {}
    assertions = row['kind']=='assertions'
    cmd=[str(SIM/'vsim.exe'),'-c','-onfinish','stop','-sv_seed',str(SPEC['seed']),'-L',str(UVM),
         'work.rv32_sva_controls' if assertions else 'work.rv32_soc_uvm']
    if not assertions:
        program = (soc/'programs' if row['program'] in ('isa','integration') else ENV/'programs')/(row['program']+'.hex')
        cmd += [f"-gSCENARIO={row['scenario']}",f"-gDEPTH={row['depth']}",
                '-gPROGRAM='+str(replacements.get(str(program),program)), '+GOLDEN='+str(program)]
        if not replacements: cmd += ['+WAVE='+str(out/(row['name']+'.vcd'))]
    cmd += ['-do','onerror {quit -force -code 1}; run -all; quit -force -code 0']
    marker = (r'^# SOC_ASSERT_QUALIFICATION_PASS legal=1 negative=11\s*$' if assertions else
              rf"^# SOC_UVM_PASS scenario={row['scenario']}\s*$")
    text=session.command(row['name'],cmd,build,SPEC['simulation_seconds'],required=(marker,),forbidden=BAD)
    if assertions:
        got=re.findall(r'^# SOC_ASSERT_CASE_PASS case=(\d+) detections=(\d+) code=(\w*)',text,re.M)
        codes=['','B_ELIGIBILITY','R_ELIGIBILITY','B_ELIGIBILITY','R_ELIGIBILITY','AW_HOLD','W_HOLD','AR_HOLD','B_HOLD','R_HOLD','CPU_HOLD','CPU_EARLY']
        require(got==[(str(i),str(int(i>0)),c) for i,c in enumerate(codes)],'ASSERTION_INVENTORY_MISMATCH')
        require(re.findall(r'^# SOC_ASSERT_DETECTED code=(\w+)',text,re.M)==codes[1:],'ASSERTION_DIAGNOSTIC_MISMATCH')
        return {'legal':1,'expected_negative':11,'cases':got}
    counts=re.findall(r'^# SOC_UVM_COUNTS (.*)$',text,re.M)
    accounting=re.findall(r'^# SOC_UVM_ACCOUNTING (.*)$',text,re.M)
    require(len(counts)==len(accounting)==1,'ACCOUNTING_MARKER_MISSING_OR_DUPLICATE')
    c={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',counts[0])}
    a={k:int(v,16 if k.endswith('mask') else 10) for k,v in re.findall(r'(\w+)=([0-9a-fA-F]+)',accounting[0])}
    require(c['scenario']==row['scenario'] and c['observations']>0 and c['comparisons']>0,'EMPTY_OR_WRONG_SCENARIO')
    require(c['accepted']==c['completed']+c['faulted']+c['cancelled'],'CPU_ACCOUNTING')
    require(c['completed']==a['good_w']+a['good_r'] and c['faulted']==a['bad_w']+a['bad_r'],'COMPLETION_ACCOUNTING')
    for channel in ('aw','w','b'):
        require(c[channel]==a['good_w']+a['bad_w']+a['cancelled_'+channel],'WRITE_ACCOUNTING')
    for channel in ('ar','r'):
        require(c[channel]==a['good_r']+a['bad_r']+a['cancelled_'+channel],'READ_ACCOUNTING')
    require(c['commits']==a['good_w']+c['cancelled_commits'],'COMMIT_ACCOUNTING')
    if 1<=row['scenario']<=10:require(a['instruction_mask']==0x7fffffff and a['branch_mask']==0xfff,'INSTRUCTION_INVENTORY')
    if 5<=row['scenario']<=10:require(c['cancelled']==a['resets']==1,'RESET_INVENTORY')
    return {'counts':c,'accounting':a}


def fault_child(args):
    from soc_exec import Session,save_json
    session=Session(args.output,315)
    rec={'status':'FAIL','expected_detection':False,'fault':args.fault_child,'commands':[]}
    try:
        replacements, rec['mutation']=mutation(args.soc_root,args.output,args.fault_child)
        build=compile_design(session,args.soc_root,args.output,replacements)
        row={'name':'fault_simulation','kind':'functional','scenario':4,'depth':1024,'program':'isa'}
        try:
            simulation(session,args.soc_root,args.output,build,row,replacements)
            rec['error']='FAULT_NOT_DETECTED'
        except Exception as exc:
            last=session.commands[-1]
            from soc_exec import read_log
            text=read_log(args.output/'fault_simulation.log').decode(errors='replace')
            expected=next(x['diagnostic'] for x in SPEC['cases'] if x.get('fault')==args.fault_child)
            lines=[s for s in text.splitlines() if re.search(r'\*\*\s+(?:Error|Fatal):|^# UVM_(?:ERROR|FATAL).*?@',s)]
            rec.update(error=str(exc),native_exit=last.get('exit_code'),diagnostics=lines)
            rec['expected_detection']=(last.get('process_complete') is True and not last.get('unresolved_owned')
                and last.get('exit_code') in (0,1) and len(lines)==1 and expected in lines[0]
                and 'SOC_UVM_PASS' not in text and str(exc) in ('UNEXPECTED_DIAGNOSTIC','MISSING_REQUIRED_MARKER','UNEXPECTED_EXIT'))
    except Exception as exc: rec['error']=str(exc)
    rec['commands']=session.commands
    save_json(args.output/'fault-results.json',rec)
    print('FAULT_CHILD_FAILED intended_detection='+str(rec['expected_detection']),flush=True)
    return 1  # This child describes a deliberately failed DUT run, never PASS.


def worker(args):
    from soc_exec import Session,save_json,run_owned,bounded_io
    from execution_evidence import provenance,accept_qualification,BundleError,load_bundle
    selected=[r for r in SPEC['cases'] if not args.select or r['name'] in args.select]
    record={'status':'FAIL','acceptance':'CANDIDATE_ONLY','source_lock':SPEC['soc_revision'],
        'seed':SPEC['seed'],'suites':[dict(r,status='NOT RUN') for r in selected],
        'inventory':[r['name'] for r in SPEC['cases']], 'complete_inventory':not bool(args.select),
        'coverage':'NOT RUN','randomization':'NOT RUN','original_advanced_ALU_APB':'NOT RUN','error':None}
    session=Session(args.output,SPEC['advanced_seconds'])
    try:
        expected=provenance(session,args.soc_root)
        require(expected['revision']==SPEC['soc_revision'],'SOC_SOURCE_LOCK_MISMATCH')
        record['execution_provenance']=expected
        record['qualification']=accept_qualification(args.qualification_json.parent,expected)
        record['amba_revision']=session.command('amba-head',['git','--no-optional-locks','-C',str(ROOT),'rev-parse','HEAD'],args.output,15).strip()
        require(not session.command('amba-clean',['git','--no-optional-locks','-C',str(ROOT),'status','--porcelain'],args.output,15).strip(),'AMBA_SOURCE_NOT_CLEAN')
        record['soc_inputs_before']=hashes(args.soc_root,('rtl','tb','programs','scripts'))
        record['amba_inputs_before']=hashes(ROOT,('verification/rv32_uvm',))
        record['amba_inputs_before']['scripts/run_rv32_soc.py']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        record['simulator_version']=session.command('version',[str(SIM/'vsim.exe'),'-version'],args.output,15).strip()
        build=None
        for row in record['suites']:
            row['status']='FAIL'
            if row['kind'] in ('functional','assertions'):
                if build is None:build=compile_design(session,args.soc_root,args.output)
                row['result']=simulation(session,args.soc_root,args.output,build,row)
            elif row['kind']=='fault':
                out=args.output/row['name'];out.mkdir()
                cmd=[sys.executable,'-B',__file__,'--soc-root',str(args.soc_root),'--output',str(out),
                     '--qualification-json',str(args.qualification_json),'--fault-child',row['fault']]
                receipt=run_owned(cmd,ROOT,out/'child.log',330,session.deadline-10)
                row['child']=receipt
                child=bounded_io(lambda:json.loads((out/'fault-results.json').read_text()))
                require(receipt['status']=='COMPLETE' and receipt['process_complete'] and receipt['exit_code']==1 and
                    not receipt['unresolved_owned'] and child.get('expected_detection') is True,'FAULT_QUALIFICATION_FAILED')
                row['result']=child
            else:
                out=args.output/'portable';portable=Session(args.output,SPEC['portable_seconds'])
                cmd=[sys.executable,'-B',str(args.soc_root/'scripts/observe_execution.py'),'--output',str(out),
                     '--cwd',str(args.soc_root),'--budget',str(SPEC['portable_seconds']),'--',sys.executable,'-B',
                     str(args.soc_root/'scripts/soc_runner.py'),'regression','--output-dir',str(out),'--existing-output']
                os.environ['MODELSIM_BIN']='C:/intelFPGA/20.1/modelsim_ase/win32aloem'
                portable.command('portable-enclosing',cmd,args.output,SPEC['portable_seconds']-10,required=('OBSERVED_EXECUTION_PASS',))
                data,_,_=load_bundle(out)
                require(data['status']=='PASS' and data['passed_runs']==data['expected_runs']==24 and
                        data['checker_qualification']['positive']==1 and data['checker_qualification']['expected_negative']==8,'PORTABLE_INVENTORY')
                row['result']={'runs':24,'checker':data['checker_qualification'],'commands':portable.commands}
            row['status']='PASS'
            print('SOC_REQUIRED_PASS '+row['name'],flush=True)
        require(record['soc_inputs_before']==hashes(args.soc_root,('rtl','tb','programs','scripts')),'SOC_INPUT_CHANGED')
        after=hashes(ROOT,('verification/rv32_uvm',));after['scripts/run_rv32_soc.py']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        require(record['amba_inputs_before']==after,'AMBA_INPUT_CHANGED')
        record['input_hashes_unchanged']=True;record['status']='PASS'
    except Exception as exc:
        record['error']=str(exc)
        if isinstance(exc,BundleError):record['error_detail']=exc.details
    record['commands']=session.commands
    record['counts']={s:sum(r['status']==s for r in record['suites']) for s in ('PASS','FAIL','NOT RUN')}
    save_json(args.output/'results.json',record)
    print(json.dumps({k:record[k] for k in ('status','counts','error')}),flush=True)
    return 0 if record['status']=='PASS' else 1


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--soc-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--qualification-json',type=Path,required=True)
    p.add_argument('--select',nargs='+',choices=[r['name'] for r in SPEC['cases']])
    p.add_argument('--worker',action='store_true');p.add_argument('--existing-output',action='store_true')
    p.add_argument('--fault-child',choices=[r['fault'] for r in SPEC['cases'] if r['kind']=='fault'])
    args=p.parse_args();args.soc_root=args.soc_root.resolve();args.output=args.output.resolve()
    sys.path.insert(0,str(args.soc_root/'scripts'))
    from soc_exec import run_owned,bounded_io
    from execution_evidence import finalize_controller
    if args.fault_child:return fault_child(args)
    if args.worker:return worker(args)
    report={'status':'FAIL','outer_exit':1,'worker_exit':None,'error':None}
    try:
        if not args.existing_output:bounded_io(lambda:args.output.mkdir(parents=True,exist_ok=False))
        budget=SPEC['enclosing_seconds'] if not args.select or 'portable_baseline' in args.select else SPEC['advanced_seconds']
        receipt=run_owned([sys.executable,'-B',__file__,*sys.argv[1:],'--worker'],ROOT,args.output/'worker.log',budget-15)
        report.update(worker=receipt,worker_exit=receipt['exit_code'])
        data=bounded_io(lambda:json.loads((args.output/'results.json').read_text()))
        require(receipt['status']=='COMPLETE' and receipt['process_complete'] and receipt['exit_code']==0 and data['status']=='PASS','SOC_REQUIRED_FAILED')
        report.update(status='PASS',outer_exit=0)
    except Exception as exc:report['error']=str(exc)
    try:finalize_controller(args.output,report,args.output/'results.json')
    except Exception as exc:report.update(status='FAIL',outer_exit=1,error=str(exc))
    print(json.dumps({k:v for k,v in report.items() if k!='worker'}),flush=True)
    return report['outer_exit']


if __name__=='__main__':
    try:sys.exit(main())
    except Exception as exc:print('FAIL '+repr(exc),flush=True);sys.exit(1)

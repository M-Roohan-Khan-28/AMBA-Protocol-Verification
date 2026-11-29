#!/usr/bin/env python3
"""Synthetic records exercising the actual ALU pass/fault predicates; no HDL."""
import argparse
import copy
import json
from pathlib import Path
import sys
from run_alu_uvm import (DO, digest, json_write, mutation_receipt, validate_functional,
                         validate_fault, validate_sva)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    args.output.mkdir(parents=True)
    repo=Path(__file__).resolve().parents[1]
    inventory=json.loads((repo/'verification/alu_uvm/inventory.json').read_bytes())
    entries={x['name']:x for x in inventory['required_substeps']}
    nonce='fixture-run-identity'
    command={'exit_code':0,'timed_out':False,'command':['vsim.exe'],'cwd':'fixture'}
    smoke=entries['smoke'];e=smoke['expected_counts'];n=e['vectors']
    row={'run_id':nonce,'case':'smoke',**{k:n for k in ['generated','applied','observed','checked']},
         'comparisons':3*n,**{k:v for k,v in e.items() if k!='vectors'},'sva_count':0,
         'sva':{'domain':n,'result':n,'zero':n,'known':n,'add':e['opcode_counts'][0],
                'nonadd':n-e['opcode_counts'][0],'opcode_bitmap':255}}
    passlog=(f'# ALU_RUN_ID {nonce}\n# [Questa UVM] QUESTA_UVM-1.2.3\n'
             f'# ALU_UVM_PASS case=smoke run={nonce} generated={n} applied={n} observed={n} checked={n} comparisons={3*n}\n')
    cases=[]
    def fixture(name, fn, expected):
        try:fn();accepted=True;diagnostic='accepted'
        except (ValueError,KeyError,TypeError,IndexError) as error:accepted=False;diagnostic=str(error)
        cases.append({'name':name,'expected_accept':expected,'actual_accept':accepted,'passed':accepted==expected,'diagnostic':diagnostic})
    fixture('functional-valid',lambda:validate_functional(command,passlog,row,smoke,nonce),True)
    for field,value in [('exit_code',1),('exit_code',127),('timed_out',True)]:
        c=copy.deepcopy(command);c[field]=value
        fixture('functional-tool-'+field+'-'+str(value),lambda c=c:validate_functional(c,passlog,row,smoke,nonce),False)
    for name,text in [('missing-pass',passlog.split('# ALU_UVM_PASS')[0]),('duplicate-pass',passlog+passlog.splitlines()[-1]+'\n'),
                      ('extra-wrong-run-pass',passlog+passlog.splitlines()[-1].replace(nonce,'stale')+'\n'),
                      ('missing-identity',passlog.replace('# ALU_RUN_ID '+nonce+'\n','')),
                      ('duplicate-identity',passlog+'# ALU_RUN_ID '+nonce+'\n'),
                      ('simulator-error',passlog+'# ** Error: bad\n'),('unrelated-fatal',passlog+'# UVM_FATAL file @ 1: [WRONG] bad\n'),
                      ('unexecuted-assertion',passlog+'# ALU_SVA_DETECTED RESULT time=1\n'),('wrong-runtime',passlog.replace('1.2.3','9.9'))]:
        fixture('functional-'+name,lambda text=text:validate_functional(command,text,row,smoke,nonce),False)
    for field,value in [('run_id','stale'),('case','wrong'),('generated',17),('applied',17),('observed',19),('checked',17),
                        ('comparisons',53),('exhaustive_tuples',1),('intentional_repeats',0),('hand_vectors',0),('sva_count',1),('opcode_counts',[0]*8)]:
        r=copy.deepcopy(row);r[field]=value
        fixture('functional-row-'+field,lambda r=r:validate_functional(command,passlog,r,smoke,nonce),False)
    for field in ('domain','result','add','nonadd','zero','known','opcode_bitmap'):
        r=copy.deepcopy(row);r['sva'][field]=0
        fixture('functional-antecedent-'+field,lambda r=r:validate_functional(command,passlog,r,smoke,nonce),False)
    fixture('production-missing-marker-label',lambda:validate_functional(command,passlog,row,smoke,nonce,marker_label='ALU_INTENTIONALLY_MISSING_REQUIRED_COMPLETION'),False)
    for entry in [x for x in entries.values() if x['kind']=='sva']:
        counts=entry['expected_counts'];d=entry['expected_detection']
        log=f'# ALU_RUN_ID {nonce}\n'+(f'# ALU_SVA_DETECTED {d} time=1\n' if d else '')
        log+='# ALU_SVA_COUNTS '+' '.join(f'{x}={counts[x]}' for x in ('domain','result','add','nonadd','zero','known'))+f' opmask=ff run={nonce}\n'
        log+=f'# ALU_SVA_CONTROL_PASS name={entry["scenario"]} detections={int(bool(d))} run={nonce}\n'
        fixture('valid-'+entry['name'],lambda entry=entry,log=log:validate_sva(command,log,entry,nonce),True)
        fixture('missing-domain-'+entry['name'],lambda entry=entry,log=log:validate_sva(command,log.replace('domain=17','domain=0'),entry,nonce),False)
    entry=entries['fault-result']
    inputs={'path':'digest'}
    lock={'observed_revision':'a'*40,'execution_files_sha256':{'rtl/design.sv':'b'*64},'clean_after_execution':True}
    build={'receipt_sha256':'c'*64,'modelsim_ini_sha256':'e'*64}
    parent={'source_revision':'d'*40,'input_sha256':inputs,'source_lock':lock}
    argv=['vsim.exe','-ini','fixture/modelsim.ini','work.alu_uvm_top','+RUN_ID='+nonce,'+CASE=smoke','+FAULT=result','-do',DO]
    fault_command={'exit_code':0,'timed_out':False,'command':argv}
    faultlog=f'# ALU_RUN_ID {nonce}\n# UVM_FATAL file @ 1: [ALU_RESULT_MISMATCH] wrong\n# UVM_FATAL : 1\n'
    result={'name':entry['name'],'status':'FAIL','reason':'UVM_FATAL','commands':[fault_command],'expected_command':argv,
            'mutation':mutation_receipt(entry,inputs,lock,build),'library_before_sha256':{'file':'h'},'library_after_sha256':{'file':'h'},'modelsim_ini_sha256':'e'*64}
    child={'aggregate_exit_code':1,'raw_fault':True,'milestone_pass':False,'source_revision':parent['source_revision'],'input_sha256':inputs,
           'run_id':nonce,'required_selected':[entry['name']],'environment_inputs_unchanged':True,'source_lock':lock,
           'builds':{'uvm':build},'suites':[result]}
    outer={'exit_code':1,'timed_out':False,'child_run_id':nonce,'expected_library_sha256':{'file':'h'}}
    fixture('fault-valid',lambda:validate_fault(entry,outer,child,faultlog,parent,build),True)
    for field,value in [('exit_code',0),('exit_code',127),('timed_out',True),('child_run_id','stale'),('expected_library_sha256',{'wrong':'bytes'})]:
        o=copy.deepcopy(outer);o[field]=value
        fixture('fault-parent-'+field+'-'+str(value),lambda o=o:validate_fault(entry,o,child,faultlog,parent,build),False)
    for field,value in [('aggregate_exit_code',0),('raw_fault',False),('milestone_pass',True),('source_revision','0'*40),
                        ('input_sha256',{}),('run_id','stale'),('required_selected',[]),('environment_inputs_unchanged',False)]:
        c=copy.deepcopy(child);c[field]=value
        fixture('fault-child-'+field,lambda c=c:validate_fault(entry,outer,c,faultlog,parent,build),False)
    for name,mutate in [('tool-exit',lambda c:c['suites'][0]['commands'][0].update(exit_code=1)),
                        ('tool-timeout',lambda c:c['suites'][0]['commands'][0].update(timed_out=True)),
                        ('wrong-mutation',lambda c:c['suites'][0]['mutation'].update(mutation_sha256='wrong')),
                        ('wrong-build',lambda c:c['builds']['uvm'].update(receipt_sha256='wrong')),
                        ('wrong-command',lambda c:c['suites'][0]['commands'][0]['command'].append('wrong')),
                        ('dirty-dut',lambda c:c['source_lock'].update(clean_after_execution=False))]:
        c=copy.deepcopy(child);mutate(c)
        fixture('fault-'+name,lambda c=c:validate_fault(entry,outer,c,faultlog,parent,build),False)
    for name,text in [('wrong-diagnostic',faultlog.replace('ALU_RESULT_MISMATCH','WRONG')),('duplicate-fatal',faultlog+faultlog),
                      ('simulator-error',faultlog+'# ** Error: invocation broken\n'),('timeout-diagnostic',faultlog+'ALU_PROGRESS_TIMEOUT\n'),
                      ('early-pass',faultlog+'# ALU_UVM_PASS bad\n'),('extra-sva',faultlog+'# ALU_SVA_DETECTED RESULT time=1\n')]:
        fixture('fault-log-'+name,lambda text=text:validate_fault(entry,outer,child,text,parent,build),False)
    passed=all(x['passed'] for x in cases)
    report={'scope':'synthetic fixtures only; not HDL simulation','status':'PASS' if passed else 'FAIL','exit_code':int(not passed),
            'checks':len(cases),'cases':cases,'production_sha256':digest(repo/'scripts/run_alu_uvm.py'),'qualification_sha256':digest(Path(__file__))}
    json_write(args.output/'results.json',report)
    print('ALU_RUNNER_QUALIFICATION_'+report['status']+' checks='+str(len(cases))+' failures='+str(sum(not x['passed'] for x in cases)))
    return report['exit_code']


if __name__=='__main__':raise SystemExit(main())

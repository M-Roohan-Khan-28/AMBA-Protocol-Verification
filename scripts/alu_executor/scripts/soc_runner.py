"""Bounded SoC entry points. The outer process contains the entire worker tree."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time
from soc_exec import Session, bounded_io, run_owned, save_json

ROOT = Path(__file__).resolve().parents[1]
TOPS = ['unit_test','register_file_test','decode_test','control_test','cpu_test','sram_test',
        'axi_slave_test','axi_master_test','axi_reset_test','soc_integration_test','cpu_isa_test',
        'delayed_core_test','fault_test','tb_top']
INVENTORY = [(t, t, ['-sv_seed','1'] if t == 'tb_top' else []) for t in TOPS]
INVENTORY += [('cpu_' + p, 'cpu_isa_test', ['-gPROGRAM=programs/' + p + '.hex'])
              for p in ('arithmetic','branch','load_store')]
INVENTORY += [('master_address_first','axi_master_test',['-gAD=0','-gWD=7']),
              ('master_together','axi_master_test',['-gAD=0','-gWD=0'])]
INVENTORY += [('oop_seed_' + str(s),'tb_top',['-sv_seed',str(s)]) for s in (17,2026)]
INVENTORY += [('varying_latency_' + str(s),'varying_latency_core_test',['-gSEED=' + str(s)]) for s in (1,17,2026)]
BUDGETS = {'stage': 330, 'checker': 900, 'regression': 3900, 'qualification': 180}
BAD = (r'\*\*\s+(?:Error|Fatal):', r'^#?\s*FAIL ')


def tool(name):
    directory = os.environ.get('MODELSIM_BIN')
    candidate = str(Path(directory) / (name + '.exe')) if directory else name + '.exe'
    found = shutil.which(candidate)
    if not found: raise RuntimeError('MISSING_TOOL: ' + candidate)
    return found


def sources(args, base=ROOT):
    result = []; it = iter(args)
    for item in it:
        if item == '-f':
            f = base / next(it)
            result += sources(f.read_text().split(), base)
        elif item.startswith('+incdir+'):
            result.append('+incdir+' + str(base / item[len('+incdir+'):]))
        elif item.startswith('+'):
            result.append(item)
        else:
            result.append(str(base / item))
    return result


def prepare_build(out):
    build = out / 'build'
    build.mkdir()
    # Preserve relative $readmemh default arguments without writing into source.
    shutil.copytree(ROOT / 'programs', build / 'programs')
    return build


def stage(session, out, build, top, label, args, compile_sources=None, full_sv=False):
    if compile_sources is not None:
        session.command(label + '-vlib', [tool('vlib'), 'work'], build, 30)
        argv = [tool('vlog'), '-sv', '+incdir+' + str(ROOT / 'tb')]
        if full_sv: argv += ['+define+FULL_SV']
        session.command(label + '-compile', argv + sources(compile_sources), build, 120, forbidden=BAD)
    if top == 'soc_integration_test' and not any(x.startswith('+WAVE_FILE=') for x in args):
        args = args + ['+WAVE_FILE=' + str(out / 'integration.vcd')]
    command = [tool('vsim'), '-c', '-onfinish', 'exit', top] + args + ['-do', str(ROOT / 'scripts/batch.do')]
    session.command(label, command, build, 120,
                    required=(r'^# .*PASS', r'^# Errors: 0, Warnings: 0'), forbidden=BAD)
    print('STAGE_PASS top=' + top + ' log=' + label, flush=True)


def worker(args):
    out = args.output_dir.resolve()
    names = [x[0] for x in INVENTORY] if args.mode == 'regression' else [args.log_name or args.top]
    record = {'status':'FAIL', 'source_revision':None, 'source_dirty':None,
              'expected_runs':len(names), 'passed_runs':0,
              'runs':[{'name':n,'status':'NOT RUN'} for n in names],
              'checker_qualification':{'status':'NOT RUN','positive':0,'expected_negative':0,'exit_code':None},
              'started_at':time.monotonic(), 'budgets':BUDGETS, 'commands':[], 'error':None}
    session = Session(out, BUDGETS[args.mode] - 15)
    try:
        record['source_revision'] = session.command('git-head', ['git','--no-optional-locks','-C',str(ROOT),'rev-parse','HEAD'], out,15).strip()
        record['source_dirty'] = bool(session.command('git-status',['git','--no-optional-locks','-C',str(ROOT),'status','--porcelain'],out,15).strip())
        record['input_hashes'] = {str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest()
                                  for d in ('rtl','tb','programs','scripts') for p in (ROOT/d).rglob('*') if p.is_file()}
        record['simulator_version'] = session.command('vsim-version',[tool('vsim'),'-version'],out,15).strip()
        build = prepare_build(out)
        if args.mode == 'stage':
            if args.skip_compile: raise RuntimeError('Standalone SkipCompile requires aggregate-owned build; use run_regression.ps1')
            row = record['runs'][0]; row['status']='FAIL'
            stage(session,out,build,args.top,row['name'],args.sim_arg,args.source or ['rtl/cpu/rv32_pkg.sv','rtl/cpu/alu.sv','tb/tests/unit_test.sv'],args.full_sv)
            row['status']='PASS'; record['passed_runs']=1
        else:
            for index, (name, top, simargs) in enumerate(INVENTORY):
                record['runs'][index]['status']='FAIL'
                stage(session,out,build,top,name,simargs,['-f','scripts/filelist.f'] if index == 0 else None,args.full_sv)
                record['runs'][index]['status']='PASS'; record['passed_runs'] += 1
            from run_checker_response_order import main as checker
            checker_out = out / 'checker-response-order'
            code = checker(['--repo-root',str(ROOT),'--output-dir',str(checker_out)], enclosing_deadline=session.deadline)
            q = json.loads((checker_out / 'RESULTS.json').read_text())
            cases = q['cases']; positive = sum(x['case'] == 0 and x['result']=='LEGAL_TRAFFIC_ACCEPTED' for x in cases)
            negative = sum(x['case'] in range(1,9) and x['result']=='EXPECTED_VIOLATION_DETECTED' for x in cases)
            record['checker_qualification']={'status':'FAIL','positive':positive,'expected_negative':negative,'exit_code':code}
            if code or q['overall'] != 'QUALIFICATION_PASS' or q['baseline_probe'] or sorted(x['case'] for x in cases)!=list(range(9)) or positive!=1 or negative!=8:
                raise RuntimeError('CHECKER_INVENTORY_FAILURE')
            record['checker_qualification']['status']='PASS'
        if time.monotonic() >= session.deadline: raise RuntimeError('AGGREGATE_DEADLINE')
        record['status']='PASS'
    except Exception as exc:
        record['error']=str(exc)
    record['commands']=session.commands; record['finished_at']=time.monotonic()
    record['suppressed']=[x['name'] for x in record['runs'] if x['status']=='NOT RUN']
    try: save_json(out / 'results.json',record)
    except Exception as exc:
        print('FAIL FINALIZATION: ' + str(exc),flush=True); return 1
    print(record['status'] + ' REGRESSION ' + str(record['passed_runs']) + '/' + str(record['expected_runs']),flush=True)
    if record['error']: print(record['error'],flush=True)
    return 0 if record['status']=='PASS' else 1


def launch(mode, output_dir, extra, existing=False):
    """Public boundary. Worker owns detailed accounting; outer owns its whole tree."""
    out = Path(output_dir).resolve()
    summary={'status':'FAIL','mode':mode,'worker_exit':None,'outer_exit':1,'error':None}
    try:
        if not existing: bounded_io(lambda: out.mkdir(parents=True, exist_ok=False))
        command=[sys.executable,'-B',str(Path(__file__).resolve()),mode,'--worker','--output-dir',str(out)] + extra
        rec=run_owned(command,ROOT,out/'worker.log',BUDGETS[mode])
        summary['worker']=rec; summary['worker_exit']=rec['exit_code']
        expected='RESULTS.json' if mode=='checker' else 'results.json'
        result=bounded_io(lambda: json.loads((out/expected).read_text()))
        successful = result.get('status')=='PASS' or result.get('overall') in ('QUALIFICATION_PASS','BASELINE_BLIND_SPOTS_DEMONSTRATED')
        if rec['status']!='COMPLETE' or not rec['process_complete'] or rec['exit_code']!=0 or not successful:
            raise RuntimeError('WORKER_OR_REQUIRED_RESULT_FAILED')
        summary['status']='PASS';summary['outer_exit']=0
    except Exception as exc:
        summary['error']=str(exc)
    try:
        from execution_evidence import finalize_controller
        expected='RESULTS.json' if mode=='checker' else 'results.json'
        finalize_controller(out,summary,out/expected)
    except Exception as exc:
        summary['outer_exit']=1; summary['status']='FAIL'; print('FAIL OUTER_FINALIZATION: '+str(exc),flush=True)
    print(json.dumps(summary),flush=True)
    return summary['outer_exit']


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=BUDGETS)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--worker',action='store_true')
    parser.add_argument('--existing-output',action='store_true')
    parser.add_argument('--qualification-case', choices=__import__('qualify_soc_exec').NAMES + ['acceptance'])
    parser.add_argument('--top',default='unit_test');parser.add_argument('--log-name',default='')
    parser.add_argument('--source',action='append');parser.add_argument('--sim-arg',action='append',default=[])
    parser.add_argument('--full-sv',action='store_true');parser.add_argument('--skip-compile',action='store_true')
    args,unknown=parser.parse_known_args()
    if not args.worker:
        extra=sys.argv[2:]; idx=extra.index('--output-dir'); del extra[idx:idx+2]
        if '--existing-output' in extra: extra.remove('--existing-output')
        return launch(args.mode,args.output_dir,extra,args.existing_output)
    if args.mode=='qualification':
        from qualify_soc_exec import qualify
        return qualify(args.output_dir, args.qualification_case)
    if args.mode=='checker':
        from run_checker_response_order import main as checker
        return checker(['--output-dir',str(args.output_dir),'--existing-output']+unknown)
    if unknown: raise RuntimeError('Unknown arguments: '+repr(unknown))
    return worker(args)


if __name__=='__main__':
    try: sys.exit(main())
    except Exception as exc:
        print('FAIL STARTUP: '+repr(exc),flush=True);sys.exit(1)

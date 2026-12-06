"""Run the unchanged locked ALU portable benches through qualified ownership.

Same tops, vectors, commands and acceptance counts as run_exhaustive.py.
The launcher is adapted explicitly; the historical launcher is not overwritten.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time
from alu_execution import run, json_write, require_runtime_command, sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(); source=a.source.resolve(); out=a.output_dir.resolve(); out.mkdir(parents=True,exist_ok=False)
    report={'repository':'ALU-RTL-Verification','simulations':[],'commands':[], 'overall':'FAIL',
            'seed':'none; deterministic two-state enumeration','timeout_seconds_per_command':120,
            'launcher':'ALU-specific owned adapter; unchanged portable/exhaustive benches'}
    def invoke(argv,label,limit=120):
        c,t=run(argv,out,limit,out/(label+'.log'));report['commands'].append(c)
        require_runtime_command(c)
        if c['exit_code']!=0:raise RuntimeError('PORTABLE_TOOL_EXIT:'+label)
        return t
    started=time.monotonic()
    try:
        report['source_revision']=invoke(['git','--no-optional-locks','-C',str(source),'rev-parse','HEAD'],'git-head',30).strip()
        report['source_dirty']=bool(invoke(['git','--no-optional-locks','-C',str(source),'status','--porcelain'],'git-clean',30).strip())
        files=[source/'rtl/design.sv',source/'tb/tb_portable.sv',source/'tb/tb_exhaustive.sv']
        report['sources']=[{'path':str(x),'sha256':sha(x.read_bytes())} for x in files]
        def tool(n):
            q=Path(os.environ['MODELSIM_BIN'])/(n+'.exe')
            if not q.is_file():raise RuntimeError('Missing required simulator: '+n)
            return str(q)
        report['simulator_version']=invoke([tool('vsim'),'-version'],'version').strip()
        invoke([tool('vlib'),'work'],'library')
        text=invoke([tool('vlog'),'-sv',*map(str,files)],'compile')
        if 'Errors: 0, Warnings: 0' not in text:raise RuntimeError('vlog diagnostics')
        for name,top,marker in [('portable','tb_alu_portable','PORTABLE_TEST_PASS ALU checks=1380'),
                                ('exhaustive','tb_alu_exhaustive','ALU_EXHAUSTIVE_PASS tuples=524288 directed=254 identities=1792 comparisons=1579002')]:
            argv=[tool('vsim'),'-c','-onfinish','exit',top,'-do','run -all; quit -code 0']
            text=invoke(argv,name)
            row={'name':name,'top':top,'argv':argv,'simulator_exit_code':report['commands'][-1]['exit_code'],'status':'FAIL'}
            report['simulations'].append(row)
            if (re.search(r'\*\*\s+(?:Fatal|Error):',text) or '# Errors: 0, Warnings: 0' not in text
                    or '$finish' not in text or len(re.findall(re.escape(marker),text))!=1):
                raise RuntimeError('Portable marker/diagnostic: '+name)
            row.update(status='PASS',marker=marker);print('PASS '+name+' '+marker,flush=True)
        report['overall']='PASS'
    except Exception as exc:
        report['error']=repr(exc);print('FAIL '+repr(exc),flush=True)
    report['elapsed_seconds']=time.monotonic()-started
    json_write(out/'results.json',report)
    return int(report['overall']!='PASS')


if __name__=='__main__':sys.exit(main())

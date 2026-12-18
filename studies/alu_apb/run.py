"""Constrained stimulus with independent checking of exported user coverage. Linux."""
import hashlib
import json
from pathlib import Path
import re
import resource
import subprocess
import sys
from collections import Counter

here = Path(__file__).resolve().parent
out = Path(sys.argv[1]).resolve()
out.mkdir()
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
locks = {
    'alu': ('8fd70ec675ff91707d707e19340fd98dd2928243',
            '326336abda3260fbe79991f3e851ef2eb492f0d449704906b3fba56496c49c4f'),
    'ram': ('f74d1f6796f782319e984b9dc956c1d0fe28e256',
            '7990d218af15cf5573dd7e2e71e3a9a5f6b2fb1061f42828dee13affeb5c56ec')
}
summary = dict(status='INCOMPLETE', inputs={}, commands=[], seed=2812, locks=locks)


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(name, cmd, negative=None):
    try:
        p = subprocess.run(cmd, cwd=out, capture_output=True, timeout=120)
    except subprocess.TimeoutExpired as exc:
        (out/(name+'.log')).write_bytes((exc.stdout or b'')+(exc.stderr or b''))
        raise
    raw = p.stdout + p.stderr
    (out/(name+'.log')).write_bytes(raw)
    summary['commands'].append(dict(name=name,command=cmd,exit=p.returncode))
    text = raw.decode(errors='replace')
    if negative:
        require(p.returncode == 1 and text.count(negative)==1 and 'CHECKED' not in text and
                text.count('%Fatal:') == text.count('%Error:') == 1 and 'Aborting' in text, name+' wrong failure')
    else:
        require(p.returncode == 0 and '%Error' not in text and '%Warning' not in text,
                name+' failed')
    return text


def verify(log):
    draws = re.findall(r'^DRAW (\d+) (\d+) (\d+) (\d+) (\d+) ([a-f0-9]{8})$',log,re.M)
    require(len(draws)==256 and log.count('CHECKED draws=256 alu=264 transfers=900 resets=2')==1
            and log.count('DIRECTED words=64 byte_addresses=256')==1
            and 'Verilog $finish' in log,'inventory')
    vectors = [(255,1,0),(0,1,1)]+[(129,7,op) for op in range(2,8)]
    addresses = [0,3,252,253]
    random_ops = Counter()
    for i, (seq,x,y,op,addr,payload) in enumerate(draws):
        x,y,op,addr = map(int,(x,y,op,addr))
        require(int(seq)==i and x!=y and 0<=x<256 and 0<=y<256 and 0<=op<8 and
                (op not in (5,6) or y<8) and 0<=addr<=252 and addr%4==0 and
                (int(payload,16)&255)==x^y,'independent constraint check')
        vectors.append((x,y,op))
        random_ops[op]+=1
        addresses.extend([addr,addr+i%4])
    require(len(random_ops)==8, 'random op inventory')
    addresses.extend(range(0,256,4))
    addresses.extend(range(256))
    addresses.extend(range(0,256,4))
    expected = Counter()
    for a,b,op in vectors:
        value = (a+b,a-b,a&b,a|b,a^b,a<<(b%8),a>>(b%8),~(a^b))[op]
        expected['alu_'+('add','sub','and','or','xor','lsl','lsr','xnor')[op]]+=1
        expected['alu_overflow'] += op==0 and value>255
        expected['alu_zero'] += (value & 255)==0
        expected['alu_sub_wrap'] += op==1 and a<b
        expected['alu_shift_max'] += op in (5,6) and b==7
    # Each random write is nonzero because the low byte is a ^ b with a != b.
    expected.update(ram_write=322, ram_read=578, ram_read_zero=64, ram_read_nonzero=514,
                    ram_alias=sum(bool(a%4) for a in addresses),
                    ram_first=sum(a<4 for a in addresses),ram_last=sum(a>=252 for a in addresses))
    lines = (out/'exercise.sv').read_text().splitlines()
    labels = {i:m[1] for i,line in enumerate(lines,1) if (m:=re.match(r'\s*(\w+): cover ',line))}
    info = (out/'exercise.info').read_text()
    require(re.findall(r'^SF:(.+)$',info,re.M)==['exercise.sv'],'coverage source')
    counts = re.findall(r'^DA:(\d+),(\d+)$',info,re.M)
    actual = {labels[int(i)]:int(n) for i,n in counts}
    require(len(actual)==len(counts)==len(labels)==19 and actual==dict(expected) and min(actual.values())>0,
            'missing or mismatched functional bins')
    return dict(hits=actual, random_operations=dict(random_ops), random_words=len(set(addresses[4:516:2])),
                random_draws=256, alu_checks=264, ram_transfers=900, resets=2,
                directed_words=64, directed_byte_addresses=256)


try:
    require(len(sys.argv)==4,'usage: run.py NEW_OUTPUT ALU_GIT APB_GIT')
    for (name,(rev,sha)),repo in zip(locks.items(),sys.argv[2:]):
        path = out/(name+'.sv')
        path.write_bytes(subprocess.check_output(['git','--no-lazy-fetch','-C',repo,'show',
                                                   rev+':rtl/design.sv'],timeout=30))
        require(digest(path)==sha,'source drift')
    for f in ['run.py','exercise.sv']:
        src=here/f
        summary['inputs'][f]=digest(src)
        if f.endswith('.sv'):
            (out/f).write_bytes(src.read_bytes())
    summary['tools']={t:run(t,[t,'--version' if t!='z3' else '-version']).splitlines()[0]
                      for t in ['verilator','z3','g++']}
    run('build',['verilator','--binary','-j','2','--coverage-user','--assert','--timing',
                 '--top-module','exercise','alu.sv','ram.sv','exercise.sv'])
    args=['./obj_dir/Vexercise','+verilator+seed+2812']
    log=run('positive',args)
    run('export',['verilator_coverage','--write-info','exercise.info','coverage.dat'])
    summary['measurements']=verify(log)
    for f in ['exercise.info','coverage.dat']:
        summary[f]=digest(out/f)
    for flag,reason in [('flip_alu','ALU_ORACLE_FAIL vector=0'),('flip_read','RAM_READ_FAIL transfer=1')]:
        run(flag,args+['+'+flag,'+verilator+coverage+file+'+flag+'.dat'],negative=reason)
    require(summary['coverage.dat']==digest(out/'coverage.dat'),'positive evidence changed')
    summary['status']='PASS'
    print(summary['measurements'])
finally:
    (out/'results.json').write_text(json.dumps(summary,indent=2)+'\n')

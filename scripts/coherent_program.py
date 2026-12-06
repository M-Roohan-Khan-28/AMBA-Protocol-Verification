"""Finite deterministic external-request plans; no simulator or DUT reads."""
import json
SEED=0x28A6BEEF
FUNCTIONAL=['smoke','ram_matrix','strobes','coherence','errors_doorbell','reset_edges','fixed_seed','core_stores','core_read_write']
def plans():
    out={n:[] for n in FUNCTIONAL}
    def one(case,lane,wr,addr,data=0,mask=15,action=0):
        item=[lane,wr,addr,data&0xffffffff,mask]
        out[case].append(dict(requests=[item],action=action))
    def pair(case,w0,w1,a0,a1,d0,d1,m0=15,m1=15):
        out[case].append(dict(requests=[[0,w0,a0,d0&0xffffffff,m0],[1,w1,a1,d1&0xffffffff,m1]],action=0))
    for lane in range(2):
        for idx in range(4):
            one('smoke',lane,1,idx*4,0x10203040+lane*0x11111111+idx)
            one('smoke',1-lane,0,idx*4)
    for lane in range(2):
        for idx in range(4):
            for tag in [0,1,63,255]:
                a=tag*16+idx*4
                one('ram_matrix',lane,1,a,0x9e3779b9^(a*0x10001)^(lane*0x55555555))
                one('ram_matrix',1-lane,0,a)
    for word in range(1024):one('ram_matrix',word%2,0,word*4)
    for lane in range(2):
        for mask in range(16):
            a=(mask%4)*4
            one('strobes',lane,1,a,0x12345678)
            one('strobes',1-lane,0,a)
            one('strobes',lane,1,a,0xdeadbeef,mask)
            one('strobes',1-lane,0,a)
    for idx in range(4):
        a=idx*4
        one('coherence',0,1,a,17+idx);one('coherence',1,0,a)
        for w0,w1 in [(0,0),(0,1),(1,0),(1,1)]:
            pair('coherence',w0,w1,a,a,0xa001+idx,0xb002+idx)
        pair('coherence',1,1,a,a+16,0xc003+idx,0xd004+idx)
        pair('coherence',0,0,a,a+16,0,0)
    for lane in range(2):
        one('errors_doorbell',lane,1,0,0x18273645)
        for mask in range(16):
            one('errors_doorbell',lane,1,0x10000000,0x98765432^mask,mask)
            one('errors_doorbell',1-lane,0,0x10000000)
        for addr in [1,2,3,4096,0x10000001,0xfffffffc]:
            for wr in [0,1]:one('errors_doorbell',lane,wr,addr,0xfbadbeef,15,6)
    for word in range(1024):one('errors_doorbell',word%2,0,word*4)
    one('errors_doorbell',0,0,0x10000000)
    one('reset_edges',0,1,0,0x11223344)
    one('reset_edges',1,0,0)
    one('reset_edges',0,1,0,0x55667788,15,5) # reset before invalidation ack
    one('reset_edges',1,0,0)
    one('reset_edges',0,1,0,0x99aabbcc,15,7) # reset after ack, before commit
    one('reset_edges',1,0,0)
    one('reset_edges',0,1,4,0xabcdef12,15,2) # accepted, memory stalled
    one('reset_edges',1,0,4)
    one('reset_edges',0,1,4,0x01234567,15,3) # committed, response held
    one('reset_edges',1,0,4)
    one('reset_edges',0,1,8,0x76543210,15,1) # before acceptance
    one('reset_edges',1,0,8)
    one('reset_edges',0,1,12,0xffeeddcc,5,4) # completed, reset after
    one('reset_edges',1,0,12)
    one('reset_edges',0,1,0x10000000,0x12345678)
    out['reset_edges'].append(dict(requests=[],action=8)) # repeated shared reset
    one('reset_edges',1,0,0x10000000)
    one('reset_edges',0,0,0);one('reset_edges',1,0,4)
    value=SEED
    def next_value():
        nonlocal value
        value^=(value<<13)&0xffffffff;value^=value>>17;value^=(value<<5)&0xffffffff
        return value&0xffffffff
    for _ in range(64):
        a,b,c,d=next_value(),next_value(),next_value(),next_value()
        pair('fixed_seed',a&1,b&1,(a%32)*4,(b%32)*4,c,d,(a>>8)&15,(b>>8)&15)
    return out
def expectations(name,rows):
    if name.startswith('core_'):return dict(issued=8,accepted=8,completed=8,aborted=0,preaccept_cancelled=0,resets=1,core_pulses=8,
        committed=8,writes=4,available=8,errors=0,aborted_before=0,aborted_response=0)
    issued=sum(len(r['requests']) for r in rows)
    pre=sum(len(r['requests']) for r in rows if r['action']==1)
    abort=sum(len(r['requests']) for r in rows if r['action'] in [2,3,5,7])
    resets=1+sum((2 if r['action']==8 else 1) for r in rows if r['action'] in [1,2,3,4,5,7,8])
    errors=sum(1 for row in rows for _,wr,addr,data,mask in row['requests'] if row['action']!=1 and (addr%4 or (addr>=4096 and addr!=0x10000000)))
    before=sum(len(r['requests']) for r in rows if r['action'] in [2,5,7])
    after=sum(len(r['requests']) for r in rows if r['action']==3)
    commits=issued-pre-errors-before
    writes=sum(1 for row in rows for _,wr,addr,data,mask in row['requests'] if wr and row['action'] not in [1,2,5,7] and not (addr%4 or (addr>=4096 and addr!=0x10000000)))
    return dict(issued=issued,accepted=issued-pre,completed=issued-pre-abort,aborted=abort,preaccept_cancelled=pre,resets=resets,core_pulses=0,
        committed=commits,writes=writes,available=commits+errors,errors=errors,aborted_before=before,aborted_response=after)
def encode(rows):
    lines=[]
    for row in rows:
        rs={r[0]:r for r in row['requests']};fields=[sum(1<<k for k in rs)]
        for lane in range(2):fields+=rs.get(lane,[lane,0,0,0,0])[1:]
        fields += [row['action']]
        lines.append(' '.join(f'{v:x}' for v in fields))
    return '\n'.join(lines)+'\n'
if __name__=='__main__':
    print(json.dumps({k:expectations(k,v) for k,v in plans().items()},indent=2))

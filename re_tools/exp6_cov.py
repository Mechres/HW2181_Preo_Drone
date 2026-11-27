import sys; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
def cover(**kw):
    e = Emu(trace_periph=False); e.load(ROOT + '/re_tools/data/snap_state2.pkl')
    for _ in range(30): e.send_packet(**kw); e.one_iteration()      # settle
    pcs=set()
    h = e.uc.hook_add(UC_HOOK_CODE, lambda uc,a,s,_: pcs.add(a), begin=0xe0a, end=0x1830)
    e.send_packet(**kw); e.one_iteration(); return pcs
base = cover(thr=0x80,yaw=0x80,pit=0x80,rol=0x80)
for name,kw in (("b3=255",dict(pit=255)),("b3=0",dict(pit=0)),("b1=0",dict(thr=0)),("b4=0",dict(rol=0)),("b2=0",dict(yaw=0))):
    p = cover(**{**dict(thr=0x80,yaw=0x80,pit=0x80,rol=0x80), **kw})
    only = sorted(p-base); lost = sorted(base-p)
    def ranges(xs):
        out=[]; 
        for a in xs:
            if out and a-out[-1][1] <= 4: out[-1][1]=a
            else: out.append([a,a])
        return " ".join(f"{a:#x}-{b:#x}" for a,b in out)
    print(f"{name}: new blocks: {ranges(only)}\n        not executed: {ranges(lost)}")

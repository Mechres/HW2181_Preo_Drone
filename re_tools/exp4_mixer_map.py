import sys; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
s32 = lambda x: x-(1<<32) if x>=1<<31 else x
e = Emu(trace_periph=False)
def point(label, ticks=100, **kw):
    e.load(ROOT + '/re_tools/data/snap_state2.pkl')
    acc=[]; 
    for t in range(ticks):
        e.send_packet(**kw); assert e.one_iteration()=="ok"
        n=[c for c in e.upd if c[0]==0x178a]
        if t >= ticks-8 and n: acc.append([s32(x) for x in n[-1][1]])
    m=[round(sum(c[i] for c in acc)/len(acc)) for i in range(4)] if acc else None
    print(f"{label:26s} state={e.r8(0x20000686)} upd args (r0..r3 -> yaw,thr,roll,pitch order?)={m}", flush=True)
for t in (0, 30, 60, 90, 128, 160, 200, 255): point(f"throttle raw {t}", thr=t)
for name in ('pit','rol','yaw'):
    for v in (0, 64, 128, 192, 255): point(f"thr128 {name} {v}", thr=128, **{name: v})

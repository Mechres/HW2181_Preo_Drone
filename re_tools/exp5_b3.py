import sys; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
s32 = lambda x: x-(1<<32) if x>=1<<31 else x
e = Emu(trace_periph=False)
for v in (0, 128, 255):
    e.load(ROOT + '/re_tools/data/snap_state2.pkl'); trace=[]
    for t in range(500):
        e.send_packet(thr=0x80, yaw=0x80, pit=v, rol=0x80); assert e.one_iteration()=="ok"
        n=[c for c in e.upd if c[0]==0x178a]
        if t in (10, 50, 100, 200, 300, 499) and n: trace.append((t,[s32(x) for x in n[-1][1]]))
    print(f"byte3={v:3d}: state={e.r8(0x20000686)}  " + "  ".join(f"t{t}:{a}" for t,a in trace), flush=True)

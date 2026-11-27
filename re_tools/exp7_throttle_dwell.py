import sys; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
s32 = lambda x: x-(1<<32) if x>=1<<31 else x
e = Emu(trace_periph=False)
def run(label, b3, ticks=1600, marks=(0,50,100,200,300,400,500,600,800,1000,1200,1400,1599)):
    e.load(ROOT + '/re_tools/data/snap_state2.pkl'); out=[]
    for t in range(ticks):
        e.send_packet(thr=0x80,yaw=0x80,pit=b3,rol=0x80)
        if e.one_iteration() != "ok": print("stuck", t); break
        n=[c for c in e.upd if c[0]==0x178a]
        if t in marks and n:
            a=[s32(x) for x in n[-1][1]]; out.append(f"t{t}:{round(sum(a)/4)}({e.r8(0x20000686)})")
    print(f"b3={b3:3d}  mean output (state): " + " ".join(out), flush=True)
for b3 in (128, 255, 200, 160, 100, 0): run("", b3)

import sys, time; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
e = Emu(trace_periph=False)
s32 = lambda x: x-(1<<32) if x>=1<<31 else x
def show(tag):
    print(f"{tag:14s} state={e.r8(0x20000686)} g64={e.r16(0x20000064)} "
          f"upd={[(hex(a),[s32(x) for x in args]) for a,args in e.upd][-1:]}")
t0=time.time()
e.one_iteration(first=True)
e.w16(0x20000064, 520); e.w16(0x20000066, 520)          # boot value: start calibration
for t in range(560):
    e.send_packet(thr=0); r = e.one_iteration()
    if r != "ok": print("iter", t, r); break
print(f"calibration phase: 560 ticks in {time.time()-t0:.1f}s"); show("calibrated")
for t in range(400):
    e.send_packet(thr=0, btn=1 if t < 60 else 0) if t < 200 else e.send_packet(thr=60)
    r = e.one_iteration()
    if r != "ok": print("iter", t, r); break
    if t in (0, 10, 30, 59, 60, 100, 199, 200, 210, 250, 399): show(f"arm tick {t}")

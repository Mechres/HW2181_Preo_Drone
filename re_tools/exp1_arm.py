import sys; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
e = Emu(trace_periph=False)
S = 0x20000644            # control struct
def show(tag):
    print(f"{tag:22s} state={e.r8(0x20000686)} sig={e.r16(0x20000674)} g64={e.r16(0x20000064)} "
          f"upd={[(hex(a),[x-(1<<32) if x>=1<<31 else x for x in args]) for a,args in e.upd][-2:]} "
          f"outs={[e.r16(0x20000676+2*i, True) for i in range(4)]}")
e.one_iteration(first=True); show("start")
for t in range(300):
    if t < 5: e.send_packet(thr=0, btn=0)
    elif t < 150: e.send_packet(thr=0, btn=1 if t < 60 else 0)   # takeoff bit for 55 ticks
    else: e.send_packet(thr=60)
    r = e.one_iteration()
    if r != "ok": print("iteration", t, r); break
    if t in (0, 5, 30, 60, 100, 149, 150, 155, 200, 299): show(f"tick {t}")

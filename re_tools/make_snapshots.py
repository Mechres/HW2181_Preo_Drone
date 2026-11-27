"""Build emulator snapshots: calibrated (state 0) and flying (state 2)."""
import sys, time; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
e = Emu(trace_periph=False); t0 = time.time()
e.one_iteration(first=True)
e.w16(0x20000064, 520); e.w16(0x20000066, 520)
for t in range(560): e.send_packet(); assert e.one_iteration() == "ok"
e.save(ROOT + '/re_tools/data/snap_calibrated.pkl'); print(f"calibrated snapshot in {time.time()-t0:.1f}s, state={e.r8(0x20000686)}")
for t in range(700):
    e.send_packet(btn=1 if t < 20 else 0); assert e.one_iteration() == "ok"
    if e.r8(0x20000686) == 2 and t > 20: break
print(f"reached state {e.r8(0x20000686)} after {t} ticks (takeoff bit for 20 ticks), {time.time()-t0:.1f}s total")
e.save(ROOT + '/re_tools/data/snap_state2.pkl')

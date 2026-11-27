import sys; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
e = Emu(trace_periph=False); e.load(ROOT + '/re_tools/data/snap_state2.pkl')
f0 = e.rf(0x200006a4)
print(f"takeoff reference f204 = {f0:.3f}; f200-f204 = {e.rf(0x200006a0)-f0:.3f}")
prev=None
for t in range(1, 4001):
    e.send_packet(pit=0xff); e.one_iteration()
    if t in (250, 500, 1000, 1500, 2000, 3000, 4000):
        print(f"t={t:4d} ({t*0.004:5.1f} s): state={e.r8(0x20000686)} f200-f204={e.rf(0x200006a0)-f0:8.3f} m  (expected +{1.27*t*0.004:.1f} if unclamped)  cnt6={e.r16(0x20000006)}", flush=True)

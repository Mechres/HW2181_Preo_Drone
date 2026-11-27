import sys, time; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
e = Emu(trace_periph=False)
e.one_iteration(first=True)
e.w16(0x20000064, 520); e.w16(0x20000066, 520)
for t in range(560): e.send_packet(); assert e.one_iteration() == "ok"
print("floats before arming: [sp+0x1fc]=%g [sp+0x200]=%g [sp+0x204]=%g" % (e.rf(0x2000069c), e.rf(0x200006a0), e.rf(0x200006a4)))
for t in range(120):
    e.send_packet(thr=0, btn=1 if t < 40 else 0) if t < 80 else e.send_packet(thr=60)
    assert e.one_iteration() == "ok"
    if t in (0, 1, 2, 5, 20, 39, 40, 79, 80, 81, 90, 119):
        print(f"t={t:3d} state={e.r8(0x20000686)} f1fc={e.rf(0x2000069c):.4g} f200={e.rf(0x200006a0):.6g} f204={e.rf(0x200006a4):.6g} "
              f"thr_global={e.r16(0x2000003e,True)} slot14={e.r16(0x20000674)}")

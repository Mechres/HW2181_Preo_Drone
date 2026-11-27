import sys; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
e = Emu(trace_periph=False)
def cells(): return dict(S48=e.r16(0x20000674, True), A=e.r16(0x200000a8, True), B=e.r16(0x200000aa, True), sp2f8=e.r16(0x20000798, True),
                          f200=round(e.rf(0x200006a0),3), f204=round(e.rf(0x200006a4),3), thr_glob=e.r16(0x2000003a, True),
                          cnt6=e.r16(0x20000006, True), cnt8=e.r16(0x20000008, True), cnt12=e.r16(0x2000000c, True), cnt14=e.r16(0x2000000e, True))
for b3 in (0x80, 0xff, 0x60, 0x00):
    e.load(ROOT + '/re_tools/data/snap_state2.pkl'); print(f"--- byte3 = {b3:#04x}")
    for t in range(0, 700):
        e.send_packet(pit=b3); e.one_iteration()
        if t in (0, 50, 150, 300, 349, 350, 400, 499, 600):
            n=[c for c in e.upd if c[0]==0x178a]
            print(f"t={t:3d} state={e.r8(0x20000686)} {cells()} out_mean={round(sum(n[-1][1])/4) if n else None}")

import sys, collections; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
import xref
e = Emu(trace_periph=False); e.load(ROOT + '/re_tools/data/snap_calibrated.pkl')
cells = {"B 0x200000aa": 0x200000aa, "A 0x200000a8": 0x200000a8, "thrust_in 0x20000798": 0x20000798, "S48 0x20000674": 0x20000674}
W = {k: collections.defaultdict(list) for k in cells}
tick = [0]
for k, a in cells.items():
    def mk(k):
        def h(uc, access, addr, size, value, _):
            W[k][uc.reg_read(UC_ARM_REG_PC)].append((tick[0], value & 0xffff))
        return h
    e.uc.hook_add(UC_HOOK_MEM_WRITE, mk(k), begin=a, end=a + 1)
for t in range(800):
    tick[0] = t; e.send_packet(btn=1 if t < 20 else 0); e.one_iteration()
for k in cells:
    print("==", k)
    for pc, v in W[k].items():
        print(f"   pc {pc:#x} (f_{xref.func_of(pc):04x}) x{len(v)}: first (tick,value) {v[:3]} ... last {v[-1]}")
print("state now", e.r8(0x20000686), "A", e.r16(0x200000a8, True), "B", e.r16(0x200000aa, True))

import sys, collections; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
import xref
e = Emu(trace_periph=False); e.load(ROOT + '/re_tools/data/snap_state2.pkl')
cells = {"A 0x200000a8": (0x200000a8, 0x200000a9), "B 0x200000aa": (0x200000aa, 0x200000ab), "thrust_in [sp+0x2f8] 0x20000798": (0x20000798, 0x2000079b),
         "S+68 0x20000688": (0x20000688, 0x2000068b), "f200 setpoint 0x200006a0": (0x200006a0, 0x200006a3), "S+80..88 0x20000694-9c": (0x20000694, 0x2000069f)}
acc = {k: collections.defaultdict(collections.Counter) for k in cells}
hs = []
for k, (lo, hi) in cells.items():
    def mk(k):
        def h(uc, access, addr, size, value, _): acc[k][('W' if access == UC_MEM_WRITE else 'R')][uc.reg_read(UC_ARM_REG_PC)] += 1
        return h
    hs += [e.uc.hook_add(UC_HOOK_MEM_READ, mk(k), begin=lo, end=hi), e.uc.hook_add(UC_HOOK_MEM_WRITE, mk(k), begin=lo, end=hi)]
for t in range(20): e.send_packet(pit=0xff); e.one_iteration()
for k in cells:
    print(f"== {k}")
    for rw in ('W', 'R'):
        c = acc[k][rw]
        if c: print(f"   {rw}: " + ", ".join(f"{pc:#x}(f_{xref.func_of(pc):04x})x{n}" for pc, n in c.most_common(8)))

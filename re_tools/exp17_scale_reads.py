import sys, collections; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
import xref
e = Emu(trace_periph=False); e.load(ROOT + '/re_tools/data/snap_state2.pkl'); e.adc = 1900
for t in range(800): e.send_packet(); e.one_iteration()      # let battery filter settle to scale 180
print("scale cell", e.r32(0x2000073c))
# find every place that reads any word equal to the scale value (180) from the stack copy region, over one tick
vals = collections.defaultdict(collections.Counter)
def h(uc, access, addr, size, value, _):
    if size == 4 and uc.reg_read(UC_ARM_REG_PC):
        v = struct.unpack('<I', uc.mem_read(addr, 4))[0]
        if v == 180: vals[addr][uc.reg_read(UC_ARM_REG_PC)] += 1
hk = e.uc.hook_add(UC_HOOK_MEM_READ, h, begin=0x20000000, end=0x20003fff)
e.send_packet(); e.one_iteration()
for a, c in sorted(vals.items()):
    print(f"read of a word==180 at {a:#x}: " + ", ".join(f"pc {pc:#x} (f_{xref.func_of(pc):04x}) x{n}" for pc, n in c.most_common(5)))

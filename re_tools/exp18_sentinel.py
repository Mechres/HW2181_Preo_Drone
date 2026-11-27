import sys, collections; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
import xref
e = Emu(trace_periph=False); e.load(ROOT + '/re_tools/data/snap_state2.pkl')
for t in range(15): e.send_packet(); e.one_iteration()
SENT = 0x1234
e.w32(0x2000073c, SENT)            # sentinel in the scale cell (f_21c8 rewrites it only every 10th tick)
hits = collections.defaultdict(collections.Counter)
def h(uc, access, addr, size, value, _):
    data = bytes(uc.mem_read(addr, size)); v = int.from_bytes(data, 'little')
    if (size == 4 and v == SENT) or (size == 2 and v == SENT) or (size == 1 and v in (0x34, 0x12)):
        hits[(addr, size)][uc.reg_read(UC_ARM_REG_PC)] += 1
hk = e.uc.hook_add(UC_HOOK_MEM_READ, h, begin=0x20000000, end=0x20003fff)
e.w8(0x20000060, 1); e.send_packet()
# run exactly one iteration; f_21c8 might overwrite, so re-poke right before start (its counter is not at 10)
e.one_iteration()
for (a, sz), c in sorted(hits.items()):
    print(f"read size {sz} of sentinel bytes at {a:#x}: " + ", ".join(f"pc {pc:#x} (f_{xref.func_of(pc):04x}) x{n}" for pc, n in c.most_common(6)))
if not hits: print("no reads found")

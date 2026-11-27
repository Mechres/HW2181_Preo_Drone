import sys, collections; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
import xref
e = Emu(trace_periph=False); e.load(ROOT + '/re_tools/data/snap_state2.pkl')
def watch(lo, hi, label):
    acc = collections.defaultdict(collections.Counter)
    def h(uc, access, addr, size, value, _):
        acc[('W' if access == UC_MEM_WRITE else 'R', addr)][uc.reg_read(UC_ARM_REG_PC)] += 1
    hs = [e.uc.hook_add(UC_HOOK_MEM_READ, h, begin=lo, end=hi), e.uc.hook_add(UC_HOOK_MEM_WRITE, h, begin=lo, end=hi)]
    for t in range(3): e.send_packet(); e.one_iteration()
    for x in hs: e.uc.hook_del(x)
    print(f"== {label} [{lo:#x}..{hi:#x}]")
    for (rw, a), c in sorted(acc.items()):
        print(f"  {rw} {a:#x}: " + ", ".join(f"{pc:#x}(f_{xref.func_of(pc):04x})x{n}" for pc, n in c.most_common(6)))
watch(0x2000073c, 0x2000073f, "battery scale [r5+0x74] = 0x2000073c")
watch(0x20000688, 0x2000068b, "S+68 (altitude PID measurement?)")
watch(0x200006a0, 0x200006a7, "S+92/S+96 = f200/f204")

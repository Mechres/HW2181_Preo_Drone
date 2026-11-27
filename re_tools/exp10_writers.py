import sys, collections; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
import xref
e = Emu(trace_periph=False); e.load(ROOT + '/re_tools/data/snap_state2.pkl')
W = collections.defaultdict(lambda: collections.Counter())
def hook(uc, access, addr, size, value, _):
    W[addr][uc.reg_read(UC_ARM_REG_PC)] += 1
e.uc.hook_add(UC_HOOK_MEM_WRITE, hook, begin=0x20000674, end=0x2000067f)
for t in range(30): e.send_packet(); e.one_iteration()
names={0x20000674:"sig",0x20000676:"out0(slot22)",0x20000678:"out1(24)",0x2000067a:"out2(26)",0x2000067c:"out3(28)"}
for a in sorted(W):
    print(f"{a:#x} {names.get(a,'')}: writers " + ", ".join(f"pc {pc:#x} (f_{xref.func_of(pc):04x}) x{n}" for pc,n in W[a].most_common()))

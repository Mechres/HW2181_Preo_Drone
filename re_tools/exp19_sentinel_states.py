import sys, collections; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
import xref
e = Emu(trace_periph=False)
SENT = 0x1234
def probe(label, setup):
    e.load(ROOT + '/re_tools/data/snap_calibrated.pkl')
    setup()
    e.w32(0x2000073c, SENT)
    hits = collections.Counter()
    def h(uc, access, addr, size, value, _):
        v = int.from_bytes(bytes(uc.mem_read(addr, size)), 'little')
        if (size in (2, 4) and v == SENT) or (size == 1 and v in (0x34, 0x12)):
            hits[(addr, size, uc.reg_read(UC_ARM_REG_PC))] += 1
    hk = e.uc.hook_add(UC_HOOK_MEM_READ, h, begin=0x20000000, end=0x20003fff)
    e.send_packet(); e.one_iteration()
    e.uc.hook_del(hk)
    print(f"{label:22s} state={e.r8(0x20000686)}: " + (", ".join(f"pc {pc:#x} f_{xref.func_of(pc):04x} size{sz}" for (a,sz,pc),n in hits.items()) or "no reads"))
def to_state3():
    for t in range(10): e.send_packet(btn=1 if t < 8 else 0); e.one_iteration()
def to_state4():
    for t in range(700): e.send_packet(btn=1 if t < 5 else 0); e.one_iteration(); 
    for t in range(3): e.send_packet(btn=2 if t < 2 else 0); e.one_iteration()
probe("state 0 (idle)", lambda: None)
probe("state 3 (takeoff)", to_state3)
probe("state 4 (landing)", to_state4)

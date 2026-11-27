import sys; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
e = Emu(trace_periph=False)
def run(label, porta):
    e.load(ROOT + '/re_tools/data/snap_state2.pkl'); e.periph_reads[0x40000400] = porta
    disarm=None
    for t in range(600):
        e.send_packet(); e.one_iteration()
        if e.r8(0x20000686) != 2 and disarm is None: disarm = t; break
    print(f"{label:38s} PAPORT read=0x{porta:08x}: state after run = {e.r8(0x20000686)}"
          + (f", DISARMED at tick {disarm} ({disarm*0.004:.2f} s)" if disarm is not None else ", stayed armed for 600 ticks (2.4 s)"))
    return disarm
run("pins low (grounded/pulled down)", 0x00000000)
for name, bits in (("PA2 only", 1<<2), ("PA3 only", 1<<3), ("PA29 only", 1<<29), ("PA28 only", 1<<28), ("all four high (floating)", (1<<2)|(1<<3)|(1<<28)|(1<<29))):
    run(name, bits)

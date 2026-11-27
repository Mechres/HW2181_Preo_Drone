import sys; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
e = Emu(trace_periph=True); e.load(ROOT + '/re_tools/data/snap_state2.pkl')
names = {0x40009000: "CON", 0x40009004: "MOD", 0x40009008: "IE", 0x4000900c: "IF", 0x40009010: "TBW", 0x40009014: "RBR"}
for t in range(4):
    e.send_packet(); e.one_iteration()
    w = [(k[2], k[4]) for k in e.log if k[0]=='W' and 0x40009000 <= k[2] <= 0x40009014 and k[2] in (0x40009010, 0x40009000, 0x40009008)]
    print(f"tick {t}: " + " ".join(f"{names[a]}={v:#x}" for a, v in w[:40]))

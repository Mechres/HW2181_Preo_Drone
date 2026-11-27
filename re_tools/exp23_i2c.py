import sys, collections; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
import xref
e = Emu(trace_periph=True); e.load(ROOT + '/re_tools/data/snap_state2.pkl')
seq = []
for t in range(12):
    e.send_packet(); e.one_iteration()
    seq.append([(k[1], k[4]) for k in e.log if k[0]=='W' and k[2]==0x40009010])   # writes to I2C_TBW
for t, s in enumerate(seq[:12]):
    print(f"tick {t}: " + " ".join(f"{v:02x}@{pc:#x}(f_{xref.func_of(pc):04x})" for pc, v in s))

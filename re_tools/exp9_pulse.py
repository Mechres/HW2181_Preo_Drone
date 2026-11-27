import sys; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
e = Emu(trace_periph=False); e.load(ROOT + '/re_tools/data/snap_state2.pkl')
fails=[]; norm=0
for t in range(400):
    e.send_packet(); assert e.one_iteration()=="ok"
    for a,args in e.upd:
        if a==0x168a: fails.append(t)
        else: norm+=1
print("failsafe-zero calls at ticks:", fails[:10], "... total", len(fails), "in 400 ticks; period:", sorted(set(b-a for a,b in zip(fails,fails[1:]))))

import sys; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *; import mathtrace
def run(intercept):
    e = Emu(trace_periph=False); e.load(ROOT + '/re_tools/data/snap_state2.pkl')
    log = mathtrace.attach(e) if intercept else None
    res=[]
    for t in range(40):
        e.send_packet(); e.one_iteration()
        n=[c for c in e.upd if c[0]==0x178a]; res.append(tuple(n[-1][1]) if n else None)
    return res, log
a,_ = run(False); b,log = run(True)
print("identical outputs over 40 ticks with intercepted helpers:", a==b, "|", a[-1], b[-1])

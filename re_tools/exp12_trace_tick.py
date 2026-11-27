import sys; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *; import mathtrace
lo, hi = (int(sys.argv[1],0), int(sys.argv[2],0)) if len(sys.argv) > 2 else (0x40ac, 0x46ae)
e = Emu(trace_periph=False); e.load(ROOT + '/re_tools/data/snap_state2.pkl'); log = mathtrace.attach(e)
kw = eval(sys.argv[3]) if len(sys.argv) > 3 else {}
for t in range(30): e.send_packet(**kw); e.one_iteration()
log.clear(); e.send_packet(**kw); e.one_iteration()
fmt = lambda v: f"{v:.6g}" if isinstance(v, float) else str(v)
for pc, op, args, res in log:
    if lo <= pc < hi: print(f"{pc:#06x} {op:8s}({', '.join(fmt(a) for a in args)}) = {fmt(res)}")

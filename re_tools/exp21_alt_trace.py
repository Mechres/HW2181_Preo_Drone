import sys; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *; import mathtrace
e = Emu(trace_periph=False); e.load(ROOT + '/re_tools/data/snap_state2.pkl'); log = mathtrace.attach(e)
hit = []
e.uc.hook_add(UC_HOOK_CODE, lambda uc,a,s,_: hit.append(a), begin=0x46a8, end=0x46a8)
for t in range(30):
    hit.clear(); log.clear(); e.send_packet(pit=int(sys.argv[1],0) if len(sys.argv)>1 else 0x80); e.one_iteration()
    if hit and t > 10: break
fmt = lambda v: f"{v:.6g}" if isinstance(v, float) else str(v)
print("tick with altitude PID update:", t)
for pc, op, args, res in log:
    if 0x4126 <= pc < 0x41c0 or 0x4650 <= pc < 0x46b0: print(f"{pc:#06x} {op:8s}({', '.join(fmt(a) for a in args)}) = {fmt(res)}")
print("S+68=%g  f200=%g  f204=%g  A=%d" % (e.rf(0x20000688), e.rf(0x200006a0), e.rf(0x200006a4), e.r16(0x200000a8,True)))

import sys, struct; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
e = Emu(trace_periph=False); e.load(ROOT + '/re_tools/data/snap_state2.pkl')
seen = {}
def hook(uc, addr, size, _):
    r0 = uc.reg_read(UC_ARM_REG_R0); lr = uc.reg_read(UC_ARM_REG_LR) & ~1
    if r0 not in seen: seen[r0] = lr
uc = e.uc; uc.hook_add(UC_HOOK_CODE, hook, begin=0x2ee2, end=0x2ee2)
for t in range(5): e.send_packet(); e.one_iteration()
names = {0x4426: "call@4422", 0x443a: "call@4436", 0x4450: "call@444c"}
f = lambda a: e.rf(a)
for p, lr in sorted(seen.items(), key=lambda kv: kv[1]):
    print(f"PID struct @ {p:#x} (called from ~{lr-4:#x}): meas={f(p):.4g} err={f(p+4):.4g} prev_err={f(p+8):.4g} I={f(p+12):.4g} D={f(p+16):.4g}")
    print(f"     Kp={f(p+20):.5g} Ki={f(p+24):.5g} Kd={f(p+28):.5g}  Ilim=[{f(p+44):.4g},{f(p+48):.4g}] dt={f(p+52):.5g}")

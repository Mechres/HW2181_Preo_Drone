"""Math tracer: intercepts the soft-float helpers of fw_full.bin in the Unicorn
emulator, computes them in Python, and logs readable operations.
  from mathtrace import attach; log = attach(e)   # then run e.one_iteration()
Each log entry: (caller_pc, op, args, result)."""
import struct, math
from unicorn import *
from unicorn.arm_const import *
f32 = lambda x: struct.unpack('<f', struct.pack('<f', x))[0]
def b2f(b): return struct.unpack('<f', struct.pack('<I', b & 0xffffffff))[0]
def f2b(x):
    try: return struct.unpack('<I', struct.pack('<f', x))[0]
    except OverflowError: return 0x7f800000 if x > 0 else 0xff800000
def w2d(lo, hi): return struct.unpack('<d', struct.pack('<Q', ((hi & 0xffffffff) << 32) | (lo & 0xffffffff)))[0]
def d2w(x): b = struct.unpack('<Q', struct.pack('<d', x))[0]; return b & 0xffffffff, b >> 32
def s32(x): x &= 0xffffffff; return x - (1 << 32) if x >= 1 << 31 else x
def fdiv(a, b):
    try: return a / b
    except ZeroDivisionError: return math.copysign(math.inf, a) if a else math.nan
def trunc(x):
    return 0 if x != x else max(-2**31, min(2**31 - 1, int(x))) if abs(x) != math.inf else (2**31 - 1 if x > 0 else -2**31)

# name: (arg kind, fn)   kinds: ff, dd, f, d, i, u
OPS = {
 0x6ed0: ('fadd', 'ff', lambda a, b: f32(a + b), 'f'),   0x70d0: ('fsub', 'ff', lambda a, b: f32(a - b), 'f'),
 0x6fb0: ('fmul', 'ff', lambda a, b: f32(a * b), 'f'),   0x5cec: ('fdiv', 'ff', lambda a, b: f32(fdiv(a, b)), 'f'),
 0x5c94: ('f2d', 'f', lambda a: a, 'd'),                 0x5108: ('d2f', 'd', lambda a: f32(a), 'f'),
 0x59ca: ('i2d', 'i', lambda a: float(a), 'd'),          0x59da: ('u2d', 'u', lambda a: float(a), 'd'),
 0x5ee0: ('i2f', 'i', lambda a: f32(float(a)), 'f'),     0x5ef0: ('u2f', 'u', lambda a: f32(float(a)), 'f'),
 0x5476: ('dadd', 'dd', lambda a, b: a + b, 'd'),        0x548c: ('dsub', 'dd', lambda a, b: a - b, 'd'),
 0x54a2: ('drsub', 'dd', lambda a, b: b - a, 'd'),       0x59e0: ('dmul', 'dd', lambda a, b: a * b, 'd'),
 0x54d0: ('ddiv', 'dd', lambda a, b: fdiv(a, b), 'd'),   0x591c: ('d2i', 'd', lambda a: trunc(a), 'i'),
 0x5e4c: ('f2i', 'f', lambda a: trunc(a), 'i'),
}
def attach(e, pc_range=(0, 0x10000)):
    uc = e.uc; log = []
    def hook(uc, addr, size, _):
        name, kind, fn, rk = OPS[addr]; r = [uc.reg_read(x) for x in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)]
        lr = uc.reg_read(UC_ARM_REG_LR)
        if kind == 'ff': args = (b2f(r[0]), b2f(r[1]))
        elif kind == 'dd': args = (w2d(r[0], r[1]), w2d(r[2], r[3]))
        elif kind == 'f': args = (b2f(r[0]),)
        elif kind == 'd': args = (w2d(r[0], r[1]),)
        elif kind == 'i': args = (s32(r[0]),)
        else: args = (r[0],)
        res = fn(*args)
        if rk == 'f': uc.reg_write(UC_ARM_REG_R0, f2b(res))
        elif rk == 'd': lo, hi = d2w(res); uc.reg_write(UC_ARM_REG_R0, lo); uc.reg_write(UC_ARM_REG_R1, hi)
        else: uc.reg_write(UC_ARM_REG_R0, res & 0xffffffff)
        log.append(((lr & ~1) - 4, name, args, res))
        uc.reg_write(UC_ARM_REG_PC, lr)             # return to caller
    for a in OPS: uc.hook_add(UC_HOOK_CODE, hook, begin=a, end=a)
    # compare helper: cdrcmple, flags = compare(r2:r3, r0:r1) as `cmp b, a`
    def cmphook(uc, addr, size, _):
        r = [uc.reg_read(x) for x in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)]
        a, b = w2d(r[0], r[1]), w2d(r[2], r[3]); lr = uc.reg_read(UC_ARM_REG_LR)
        if a != a or b != b: n, z, c, v = 0, 0, 1, 1
        else: n, z, c, v = int(b < a), int(b == a), int(b >= a), 0
        x = uc.reg_read(UC_ARM_REG_XPSR) & 0x0fffffff | (n << 31) | (z << 30) | (c << 29) | (v << 28)
        uc.reg_write(UC_ARM_REG_XPSR, x)
        log.append(((lr & ~1) - 4, 'cdrcmple', (a, b), f"cmp(b,a) N={n} Z={z} C={c}"))
        uc.reg_write(UC_ARM_REG_PC, lr)
    uc.hook_add(UC_HOOK_CODE, cmphook, begin=0x6e68, end=0x6e68)
    return log

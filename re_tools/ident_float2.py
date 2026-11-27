import sys, struct; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
e = Emu(trace_periph=False)
f2b = lambda x: struct.unpack('<I', struct.pack('<f', x))[0]
b2f = lambda b: struct.unpack('<f', struct.pack('<I', b & 0xffffffff))[0]
def d2w(x): b = struct.unpack('<Q', struct.pack('<d', x))[0]; return b & 0xffffffff, b >> 32
def w2d(lo, hi): return struct.unpack('<d', struct.pack('<Q', (hi << 32) | lo))[0]
s32 = lambda x: x-(1<<32) if x>=1<<31 else x
for a in (0x54a2, 0x591c, 0x5e4c, 0x3070, 0x5ee0, 0x5ef0, 0x59ca, 0x59da, 0x5c94, 0x4fbc, 0x5cec, 0x5108):
    o=[]
    lo,hi=d2w(2.75); lo2,hi2=d2w(0.5); lo3,hi3=d2w(-2.75)
    try:
        r=e.call(a, lo, hi, lo2, hi2);   o.append(f"d(2.75,0.5): dbl={w2d(r[0],r[1]):g} int={s32(r[0])}")
        r=e.call(a, lo2, hi2, lo, hi);   o.append(f"d(0.5,2.75): dbl={w2d(r[0],r[1]):g}")
        r=e.call(a, lo3, hi3);           o.append(f"d(-2.75): int={s32(r[0])}")
        r=e.call(a, f2b(2.75));          o.append(f"f(2.75): f={b2f(r[0]):g} dbl={w2d(r[0],r[1]):g}")
        r=e.call(a, 0xfffffff6);         o.append(f"i(-10): f={b2f(r[0]):g} dbl={w2d(r[0],r[1]):g}")
        r=e.call(a, 1234, 10);           o.append(f"i(1234,10): {s32(r[0])} {s32(r[1])}")
    except Exception as ex: o.append(f"err {ex}")
    print(f"{a:#06x}: " + " | ".join(o))

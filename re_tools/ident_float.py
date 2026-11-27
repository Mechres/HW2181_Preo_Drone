import sys, struct; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
e = Emu(trace_periph=False)
f2b = lambda x: struct.unpack('<I', struct.pack('<f', x))[0]
b2f = lambda b: struct.unpack('<f', struct.pack('<I', b & 0xffffffff))[0]
def d2w(x): b = struct.unpack('<Q', struct.pack('<d', x))[0]; return b & 0xffffffff, b >> 32
def w2d(lo, hi): return struct.unpack('<d', struct.pack('<Q', (hi << 32) | lo))[0]
for a in (0x59ca,0x59da,0x59e0,0x5c94,0x5cec,0x5ee0,0x5ef0,0x5108,0x5476,0x548c,0x54d0,0x6e68,0x6ed0,0x6fb0,0x70d0,0x4fbc):
    out = []
    try:
        r = e.call(a, f2b(3.0), f2b(2.0)); out.append(f"floats(3.0,2.0): r0={b2f(r[0]):g} flags={r[4]:04b}")
        r = e.call(a, 7, 3);               out.append(f"ints(7,3): r0={r[0]}")
        lo, hi = d2w(3.0); lo2, hi2 = d2w(2.0)
        r = e.call(a, lo, hi, lo2, hi2);   out.append(f"dbl(3,2): d={w2d(r[0], r[1]):g} r0={r[0]:#x} flags={r[4]:04b}")
        r = e.call(a, lo2, hi2, lo, hi);   out.append(f"dbl(2,3): d={w2d(r[0], r[1]):g} flags={r[4]:04b}")
    except Exception as ex: out.append(f"err {ex}")
    print(f"{a:#06x}:  " + " | ".join(out))

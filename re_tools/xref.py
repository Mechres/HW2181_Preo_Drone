#!/usr/bin/env python3
"""Static xref helper for fw_full.bin (Thumb, base 0).
  xref.py const 0x200000e8     -> every ldr-literal of that word, with function
  xref.py calls 0x1f30         -> every bl/b.w to that function
  xref.py funcs                -> function list (push {..lr}) with sizes
  xref.py dis 0x1f30 [n]       -> disassemble n bytes (default whole function)"""
import re, struct, subprocess, sys, functools
FW = __file__.rsplit('/re_tools/', 1)[0] + '/fw_full.bin'
d = open(FW, 'rb').read()

@functools.lru_cache(None)
def lines():
    out = subprocess.run(['arm-none-eabi-objdump', '-D', '-b', 'binary', '-marm', '-Mforce-thumb', FW],
                         capture_output=True, text=True).stdout.splitlines()
    res = []
    for l in out:
        m = re.match(r'\s*([0-9a-f]+):\s+((?:[0-9a-f]{4} ?)+)\s+(.*)', l)
        if m: res.append((int(m.group(1), 16), m.group(3).strip()))
    return res

@functools.lru_cache(None)
def funcs():
    f = sorted({a for a, t in lines() if t.startswith('push') and 'lr' in t})
    return f

def func_of(addr):
    r = None
    for f in funcs():
        if f <= addr: r = f
        else: break
    return r

def cmd_const(v):
    for a, t in lines():
        m = re.search(r'ldr\s+r\d, \[pc, #\d+\]\s+@ \(0x([0-9a-f]+)\)', t)
        if m:
            p = int(m.group(1), 16)
            if p + 4 <= len(d) and struct.unpack_from('<I', d, p)[0] == v:
                print(f"{a:#06x} in f_{func_of(a):04x}: {t}")

def cmd_calls(t):
    for a, x in lines():
        m = re.match(r'(bl|b\.w)\s+0x([0-9a-f]+)', x)
        if m and int(m.group(2), 16) == t: print(f"{a:#06x} in f_{func_of(a):04x}: {x}")

def cmd_dis(a, n=None):
    if n is None:
        fs = funcs(); n = (next((f for f in fs if f > a), len(d)) - a)
    for ad, t in lines():
        if a <= ad < a + n: print(f"{ad:04x}: {t}")

if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'const': cmd_const(int(sys.argv[2], 0))
    elif c == 'calls': cmd_calls(int(sys.argv[2], 0))
    elif c == 'funcs':
        fs = funcs()
        for i, f in enumerate(fs): print(f"f_{f:04x} size {(fs[i+1] if i+1 < len(fs) else len(d)) - f}")
    elif c == 'dis': cmd_dis(int(sys.argv[2], 0), int(sys.argv[3], 0) if len(sys.argv) > 3 else None)

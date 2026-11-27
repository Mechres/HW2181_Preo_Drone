#!/usr/bin/env python3
"""Hold flight-loop gate cells: sp+0x1d4 (0x20000674, halfword) = SIG and state
byte 0x20000686 = STATE, for N seconds. Prints g64/g66 (must be 0 for full flow).
Also holds g64 (0x20000064) at 0. No stick/throttle writes. Usage: gate_poke_test.py [sig] [state] [seconds]"""
import socket, time, re, sys
class Rpc:
    def __init__(s): s.k = socket.create_connection(('127.0.0.1', 6666), timeout=10)
    def cmd(s, c):
        s.k.sendall(c.encode() + b'\x1a'); d = b''
        while b'\x1a' not in d: d += s.k.recv(4096)
        return d.split(b'\x1a')[0].decode(errors='replace').strip()
SIG, STATE, T = (int(sys.argv[1]) if len(sys.argv)>1 else 200,
                 int(sys.argv[2]) if len(sys.argv)>2 else 2,
                 float(sys.argv[3]) if len(sys.argv)>3 else 5)
r = Rpc()
def rh(a): return int(re.search(r":\s+([0-9a-fA-F]+)", r.cmd(f"mdh 0x{a:x}")).group(1), 16)
print("g64,g66:", rh(0x20000064), rh(0x20000066), " sig:", rh(0x20000674), " state:", rh(0x20000686) & 0xff)
t0 = time.time(); n = 0
try:
    while time.time() - t0 < T:
        r.cmd(f"mwh 0x20000674 {SIG}"); r.cmd(f"mwb 0x20000686 {STATE}"); r.cmd("mwh 0x20000064 0"); n += 1
finally:
    print(f"{n} cycles; after: sig={rh(0x20000674)} state={rh(0x20000686)&0xff} globals3A..40={[rh(0x2000003a+2*i) for i in range(4)]}")

#!/usr/bin/env python3
"""Force flight-loop state byte (0x20000686 = sp 0x200004a0 + 0x1e6) to 2 and
watch whether it holds, then trace UpdateMotors slots at 0x178a.
Usage: state_poke_test.py [state] [seconds]   (no stick writes; state only)
"""
import socket, time, re, sys
class Rpc:
    def __init__(s): s.k = socket.create_connection(('127.0.0.1', 6666), timeout=10)
    def cmd(s, c):
        s.k.sendall(c.encode() + b'\x1a'); d = b''
        while b'\x1a' not in d: d += s.k.recv(4096)
        return d.split(b'\x1a')[0].decode(errors='replace').strip()
ST = 0x20000686
val = int(sys.argv[1]) if len(sys.argv) > 1 else 2
T = float(sys.argv[2]) if len(sys.argv) > 2 else 3
r = Rpc()
def rb(a): return int(re.search(r":\s+([0-9a-fA-F]+)", r.cmd(f"mdb 0x{a:x}")).group(1), 16)
print("before:", rb(ST))
t0 = time.time(); seen = []
r.cmd(f"mwb 0x{ST:x} {val}")
while time.time() - t0 < T:
    seen.append(rb(ST)); time.sleep(0.05)
print(f"wrote {val}; readbacks over {T}s: first10={seen[:10]} last10={seen[-10:]} "
      f"distinct={sorted(set(seen))}")

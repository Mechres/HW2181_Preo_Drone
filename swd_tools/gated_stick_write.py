#!/usr/bin/env python3
"""Holds the three flight-loop gate cells (see SESSION4_GATE_FINDINGS.md) AND
writes the four stick globals in one loop. CAN SPIN MOTORS: no props, someone
watching. On exit/Ctrl-C: throttle -> scale(0) (-400), state byte -> 0, sig -> 0.
Usage: gated_stick_write.py <throttle_raw 0-255> <duration_s> [state=2]"""
import socket, time, sys
class Rpc:
    def __init__(s): s.k = socket.create_connection(('127.0.0.1', 6666), timeout=10)
    def cmd(s, c):
        s.k.sendall(c.encode() + b'\x1a'); d = b''
        while b'\x1a' not in d: d += s.k.recv(4096)
        return d.split(b'\x1a')[0].decode(errors='replace').strip()
    def mwh(s, a, v): s.cmd(f"mwh 0x{a:x} 0x{v & 0xFFFF:x}")
P, R, T, Y = 0x2000003A, 0x2000003C, 0x2000003E, 0x20000040
sc = lambda raw: raw * 4 - 400
if len(sys.argv) < 3: print(__doc__); sys.exit(1)
thr, dur = int(sys.argv[1]), float(sys.argv[2])
state = int(sys.argv[3]) if len(sys.argv) > 3 else 2
r = Rpc(); t0 = time.time(); n = 0
print(f"gates held, throttle raw{thr} ({sc(thr)}), state={state}, {dur}s. WATCH THE MOTORS.")
try:
    while time.time() - t0 < dur:
        r.mwh(0x20000064, 0); r.mwh(0x20000674, 200); r.cmd(f"mwb 0x20000686 {state}")
        r.mwh(P, sc(100)); r.mwh(R, sc(100)); r.mwh(T, sc(thr)); r.mwh(Y, sc(100)); n += 1
except KeyboardInterrupt: print("\nstopped by user")
finally:
    r.mwh(T, sc(0)); r.cmd("mwb 0x20000686 0"); r.mwh(0x20000674, 0)
    print(f"released (throttle {sc(0)}, state 0, sig 0). {n} cycles, {n/max(time.time()-t0,.01):.0f} Hz")

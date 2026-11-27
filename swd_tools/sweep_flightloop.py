#!/usr/bin/env python3
"""Read-only sweep of the flight-loop function (frame around 0x1414-0x178a).
Sets hw breakpoints at a few branch points, counts hits over N seconds, and
at each 0x178a hit dumps SP-relative state: stick slots sp+0x1c0+22..28,
state byte sp+0x1e6, flag sp+0x20d, sp+0x218. No RAM writes. Auto-resumes.
Usage: sweep_flightloop.py [seconds]
"""
import socket, time, re, sys, collections

class Rpc:
    def __init__(s):
        s.k = socket.create_connection(('127.0.0.1', 6666), timeout=10)
    def cmd(s, c):
        s.k.sendall(c.encode() + b'\x1a'); d = b''
        while b'\x1a' not in d: d += s.k.recv(4096)
        return d.split(b'\x1a')[0].decode(errors='replace').strip()

def reg(r, n):
    m = re.search(r"0x([0-9a-fA-F]+)", r.cmd(f"reg {n}")); return int(m.group(1), 16)
def rd(r, cmd, a):
    m = re.search(r":\s+([0-9a-fA-F]+)", r.cmd(f"{cmd} 0x{a:x}")); return int(m.group(1), 16)
def sh(v): return v - 65536 if v & 0x8000 else v

BPS = {0x1414: "copy-block(0x1414)", 0x1662: "zero-sticks(0x1662)",
       0x168a: "FAILSAFE UpdateMotors(0)@168a", 0x178a: "UpdateMotors@178a"}
T = float(sys.argv[1]) if len(sys.argv) > 1 else 8
r = Rpc()
for a in BPS: r.cmd(f"rbp 0x{a:x}")
r.cmd("halt"); time.sleep(0.1)
for a in BPS: r.cmd(f"bp 0x{a:x} 2 hw")
r.cmd("resume")
cnt = collections.Counter(); t0 = time.time(); shown = 0
while time.time() - t0 < T:
    r.cmd("wait_halt 300")
    if "halted" not in r.cmd("targets"): continue
    pc = reg(r, "pc") & ~1; cnt[pc] += 1
    if pc == 0x178a and shown < 4:
        sp = reg(r, "sp"); shown += 1
        sl = [sh(rd(r, "mdh", sp + 0x1c0 + o)) for o in (20, 22, 24, 26, 28)]
        print(f"@178a sp=0x{sp:x} slots[+20,22,24,26,28]={sl} "
              f"state[sp+0x1e6]={rd(r,'mdb',sp+0x1e6)} flag[sp+0x20d]={rd(r,'mdb',sp+0x20d)} "
              f"[sp+0x218]={rd(r,'mdb',sp+0x218)} glob3A/3C/3E/40="
              f"{[sh(rd(r,'mdh',0x2000003a+2*i)) for i in range(4)]}")
    r.cmd("resume")
for a in BPS: r.cmd(f"rbp 0x{a:x}")
r.cmd("resume")
for a, n in BPS.items(): print(f"{n}: {cnt[a]} hits")

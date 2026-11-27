#!/usr/bin/env python3
"""Read-only: bp on the three gate compares (0xfde: [+20], 0xfe6: g66, 0xfee: g64)
and histogram the register value the firmware sees. Usage: gate_probe.py [seconds]"""
import socket, re, sys, time, collections
k = socket.create_connection(('127.0.0.1', 6666), timeout=10)
def c(x):
    k.sendall(x.encode() + b'\x1a'); d = b''
    while b'\x1a' not in d: d += k.recv(4096)
    return d.split(b'\x1a')[0].decode(errors='replace').strip()
def reg(n): return int(re.search(r"0x([0-9a-fA-F]+)", c(f"reg {n}")).group(1), 16)
B = {0xfde: "[+20]", 0xfe6: "g66", 0xfee: "g64"}
for a in B: c(f"rbp 0x{a:x}")
c("halt"); time.sleep(0.1)
for a in B: c(f"bp 0x{a:x} 2 hw")
c("resume"); h = {a: collections.Counter() for a in B}; t0 = time.time()
while time.time() - t0 < float(sys.argv[1] if len(sys.argv) > 1 else 5):
    c("wait_halt 300")
    if "halted" not in c("targets"): continue
    pc = reg("pc") & ~1
    if pc in B: h[pc][reg("r0")] += 1
    c("resume")
for a in B: c(f"rbp 0x{a:x}")
c("resume")
for a, n in B.items():
    t = sum(h[a].values()); z = h[a][0]
    print(f"{n}@0x{a:x}: {t} hits, r0==0 in {z}; min={min(h[a]) if h[a] else None} max={max(h[a]) if h[a] else None} first_seq={list(h[a])[:12]}")

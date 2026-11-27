#!/usr/bin/env python3
"""Read-only: battery value (0xfff - avg ADC12) and flags. Usage: battery_read.py [samples]"""
import socket, re, sys, time
k = socket.create_connection(('127.0.0.1', 6666), timeout=10)
def c(x):
    k.sendall(x.encode() + b'\x1a'); d = b''
    while b'\x1a' not in d: d += k.recv(4096)
    return d.split(b'\x1a')[0].decode(errors='replace').strip()
def rh(a): return int(re.search(r":\s+([0-9a-fA-F]+)", c(f"mdh 0x{a:x}")).group(1), 16)
def rb(a): return int(re.search(r":\s+([0-9a-fA-F]+)", c(f"mdb 0x{a:x}")).group(1), 16)
n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
vals = []
for _ in range(n):
    vals.append(rh(0x200006ba)); time.sleep(0.5)
print(f"bat value samples={vals} mean={sum(vals)/len(vals):.1f} lowflag[1e]={rb(0x2000001e)} latch[1d]={rb(0x2000001d)} state={rb(0x20000686)}")

#!/usr/bin/env python3
"""Live level check (read-only). Ctrl-C to stop. Goal: Y (and X) near 0, Z ~ 4000,
and 'calibrated' once g64 stays 0. Usage: level_check.py"""
import socket, re, time
k = socket.create_connection(('127.0.0.1', 6666), timeout=10)
def c(x):
    k.sendall(x.encode() + b'\x1a'); d = b''
    while b'\x1a' not in d: d += k.recv(4096)
    return d.split(b'\x1a')[0].decode(errors='replace').strip()
def rh(a):
    v = int(re.search(r":\s+([0-9a-fA-F]+)", c(f"mdh 0x{a:x}")).group(1), 16); return v - 65536 if v & 0x8000 else v
while True:
    g, x, y, z = rh(0x20000064), rh(0x20000068), rh(0x2000006a), rh(0x2000006c)
    print(f"\rX={x:6d}  Y={y:6d}  Z={z:6d}  g64={g:3d}  {'CALIBRATED' if g == 0 else 'not calibrated'}   ", end='', flush=True)
    time.sleep(0.3)

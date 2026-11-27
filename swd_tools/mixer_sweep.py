#!/usr/bin/env python3
"""Empirical mixer map: arm over UART (needs level drone, props off), then step
throttle / pitch / roll / yaw and read the 4 motor-output cells (S+50..56 =
0x20000676..7c, the UpdateMotors args) from RAM. Motors may spin. Ends with x +
SWD force state 0. Usage: mixer_sweep.py"""
import socket, re, time, serial
k = socket.create_connection(('127.0.0.1', 6666), timeout=10)
def c(x):
    k.sendall(x.encode() + b'\x1a'); d = b''
    while b'\x1a' not in d: d += k.recv(4096)
    return d.split(b'\x1a')[0].decode(errors='replace').strip()
def rh(a):
    m = re.search(r":\s+([0-9a-fA-F]+)", c(f"mdh 0x{a:x}")); return int(m.group(1), 16) if m else 0
def rb(a): return int(re.search(r":\s+([0-9a-f]+)", c(f"mdb 0x{a:x}")).group(1), 16)
sh = lambda v: v - 65536 if v & 0x8000 else v
s = serial.Serial('/dev/ttyACM1', 115200, timeout=0.2)
tx = lambda x: s.write((x + '\n').encode())
def outs(n=6):
    acc = [0]*4
    for _ in range(n):
        for i in range(4): acc[i] += sh(rh(0x20000676 + 2*i))
    return [round(a/n) for a in acc]
def force0():
    for _ in range(10): c("mwb 0x20000686 0"); c("mwh 0x20000674 0"); time.sleep(0.03)
def row(label): print(f"{label:28s} state={rb(0x20000686)} outs(S+50..56)={outs()}", flush=True)
try:
    tx('x'); time.sleep(0.4); force0(); tx('m 255'); tx('c'); time.sleep(0.3)
    tx('k'); time.sleep(2.2); row("state 3 (takeoff bit, thr 0)")
    tx('t 30'); time.sleep(1.0); row("t=30")
    if rb(0x20000686) != 2: print("not in state 2, abort"); raise SystemExit
    for t in (0, 20, 40, 60, 90, 120, 128, 160, 200, 255):
        tx(f't {t}'); time.sleep(0.9); row(f"throttle raw {t:3d}")
    tx('t 128'); time.sleep(0.8)
    for name, cmdc in (("pitch", 'p'), ("roll", 'r'), ("yaw", 'y')):
        for v in (0, 64, 128, 192, 255):
            tx(f'{cmdc} {v}'); time.sleep(0.8); row(f"thr128 {name} {v:3d}")
        tx(f'{cmdc} 128'); time.sleep(0.5)
finally:
    tx('x'); tx('m 100'); time.sleep(0.5); force0(); print("stopped, state", rb(0x20000686))

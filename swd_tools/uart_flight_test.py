#!/usr/bin/env python3
"""UART flight test: ESP32 (serial port) sends packets; SWD holds ONLY the
calibration counter 0x20000064 at 0 (bench workaround for a tilted drone).
CAN SPIN MOTORS: props off, someone watching. Always sends 'x' at exit.
Usage: uart_flight_test.py [thr_byte=60] [/dev/ttyACM1]"""
import socket, re, sys, time, serial
thr = int(sys.argv[1]) if len(sys.argv) > 1 else 60
port = sys.argv[2] if len(sys.argv) > 2 else '/dev/ttyACM1'
k = socket.create_connection(('127.0.0.1', 6666), timeout=10)
def c(x):
    k.sendall(x.encode() + b'\x1a'); d = b''
    while b'\x1a' not in d: d += k.recv(4096)
    return d.split(b'\x1a')[0].decode(errors='replace').strip()
def rd(cmd, a): return int(re.search(r":\s+([0-9a-fA-F]+)", c(f"{cmd} 0x{a:x}")).group(1), 16)
sh = lambda v: v - 65536 if v & 0x8000 else v
s = serial.Serial(port, 115200, timeout=0.1)
plan = [(1.0, 'b 1'), (2.5, 'b 0'), (3.5, 'm 255'), (3.6, f't {thr}'), (6.6, 't 0'), (8.0, 'x')]
t0 = time.time(); last = 0
try:
    while time.time() - t0 < 9.5:
        c("mwh 0x20000064 0")
        now = time.time() - t0
        while plan and now >= plan[0][0]:
            s.write((plan.pop(0)[1] + '\n').encode())
        if now - last >= 0.4:
            last = now
            print(f"t={now:4.1f} state={rd('mdb',0x20000686)} sig={rd('mdh',0x20000674)} g64={rd('mdh',0x20000064)} "
                  f"sticks={[sh(rd('mdh',0x2000003a+2*i)) for i in range(4)]}", flush=True)
finally:
    s.write(b'x\n'); s.write(b'm 100\n'); time.sleep(0.2); c("mwh 0x20000674 0"); print("stopped (x sent)")

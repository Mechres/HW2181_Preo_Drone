#!/usr/bin/env python3
"""Read-only: poll link/gate/state cells while UART packets are sent from the ESP32.
Usage: uart_watch.py [seconds] [interval_s]"""
import socket, re, sys, time
k = socket.create_connection(('127.0.0.1', 6666), timeout=10)
def c(x):
    k.sendall(x.encode() + b'\x1a'); d = b''
    while b'\x1a' not in d: d += k.recv(4096)
    return d.split(b'\x1a')[0].decode(errors='replace').strip()
def rd(cmd, a): return int(re.search(r":\s+([0-9a-fA-F]+)", c(f"{cmd} 0x{a:x}")).group(1), 16)
sh = lambda v: v - 65536 if v & 0x8000 else v
print(c("targets").splitlines()[-1])
T = float(sys.argv[1]) if len(sys.argv) > 1 else 5; dt = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
t0 = time.time()
while time.time() - t0 < T:
    buf = [rd("mdb", 0x2000009c + i) for i in range(8)]
    print(f"t={time.time()-t0:4.1f} link[eb]={rd('mdb',0x200000eb)} newpkt[94]={rd('mdb',0x20000094)} "
          f"state[686]={rd('mdb',0x20000686)} sig[674]={rd('mdh',0x20000674)} g64={rd('mdh',0x20000064)} "
          f"g66={rd('mdh',0x20000066)} sticks={[sh(rd('mdh',0x2000003a+2*i)) for i in range(4)]} "
          f"rxbuf={' '.join(f'{b:02x}' for b in buf)}")
    time.sleep(dt)

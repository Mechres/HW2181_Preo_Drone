#!/usr/bin/env python3
"""I2C bus recovery over SWD. If a debug halt/reset interrupts an MPU6050/SPL06 transaction, the slave can
hold SDA (PA19) low and the drone hangs in its boot sensor-init retry loop (blinking the LED 12x forever:
PC sits in f_201c/0x1e3c). This halts the CPU, switches PA18 (SCL) to GPIO, clocks it until SDA releases,
restores PA18 = I2C function, and resumes. Requires OpenOCD running. Usage: i2c_recover.py"""
import socket, re, time
k = socket.create_connection(('127.0.0.1', 6666), timeout=30)
def c(x):
    k.sendall(x.encode() + b'\x1a'); d = b''
    while b'\x1a' not in d: d += k.recv(4096)
    return d.split(b'\x1a')[0].decode(errors='replace').strip()
def rw(a): return int(re.search(r":\s+([0-9a-fA-F]+)", c(f"mdw 0x{a:x}")).group(1), 16)
G, SCL = 0x40000400, 1 << 18
sda = lambda: (rw(G) >> 19) & 1
if sda(): print("SDA is already high: nothing to recover"); raise SystemExit
c("halt"); time.sleep(0.1)
func2 = rw(G + 0x2c)
try:
    c(f"mww {G+0x2c:#x} {func2 & ~(0xF << 8):#x}")       # PA18 -> GPIO
    c(f"mww {G+0x1c:#x} {SCL:#x}"); c(f"mww {G+0x08:#x} {SCL:#x}")   # output, high
    n = 0
    for n in range(1, 19):
        c(f"mww {G+0x0c:#x} {SCL:#x}"); time.sleep(0.002)
        c(f"mww {G+0x08:#x} {SCL:#x}"); time.sleep(0.002)
        if sda(): break
    print("SDA released after", n, "pulses" if sda() else "pulses: NOT released (power-cycle the drone)")
finally:
    c(f"mww {G+0x2c:#x} {func2:#x}"); c("resume")

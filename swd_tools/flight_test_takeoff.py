#!/usr/bin/env python3
"""Flight test 1: takeoff with neutral sticks, hover, land. ONE motor, NO props. Logs RAM at ~10 Hz.
Aborts (sends x) on reset (SCU_PWRC change), unexpected state 0 during flight, or Ctrl-C.
Usage: flight_test_takeoff.py [hover_seconds=6]"""
import socket, re, sys, time, serial
hover = float(sys.argv[1]) if len(sys.argv) > 1 else 6
k = socket.create_connection(('127.0.0.1', 6666), timeout=10)
def c(x):
    k.sendall(x.encode() + b'\x1a'); d = b''
    while b'\x1a' not in d: d += k.recv(4096)
    return d.split(b'\x1a')[0].decode(errors='replace').strip()
def rd(cmd, a):
    m = re.search(r":\s+([0-9a-fA-F]+)", c(f"{cmd} 0x{a:x}")); return int(m.group(1), 16) if m else None
sh = lambda v: v - 65536 if v is not None and v & 0x8000 else v
def rf(a):
    import struct; lo, hi = rd('mdh', a), rd('mdh', a + 2); return struct.unpack('<f', struct.pack('<I', hi << 16 | lo))[0]
s = serial.Serial('/dev/ttyACM1', 115200, timeout=0.1)
tx = lambda x: s.write((x + '\n').encode())
def snap(t):
    o = [sh(rd('mdh', 0x20000676 + 2*i)) for i in range(4)]
    print(f"t={t:5.2f} state={rd('mdb',0x20000686)} link={rd('mdb',0x200000eb)} g64={rd('mdh',0x20000064):3d} "
          f"f200-f204={rf(0x200006a0)-rf(0x200006a4):6.3f} A={sh(rd('mdh',0x200000a8)):5d} outs={o} pwrc={rd('mdw',0x40000008):#x}", flush=True)
    return rd('mdb', 0x20000686), rd('mdw', 0x40000008)
def force_off():
    for _ in range(6): c("mwb 0x20000686 0"); c("mwh 0x20000674 0"); time.sleep(0.03)
ok = True
try:
    tx('x'); tx('c'); time.sleep(0.5)
    c("mww 0x40000000 0x55aa6996"); c("mww 0x40000008 0"); c("mww 0x40000000 0"); pw0 = rd('mdw', 0x40000008)
    print(f"start: g64={rd('mdh',0x20000064)} (must be 0) state={rd('mdb',0x20000686)} pwrc={pw0:#x}")
    if rd('mdh', 0x20000064) != 0 or rd('mdb', 0x20000686) != 0: print("NOT READY (uncalibrated or armed): abort"); raise SystemExit
    t0 = time.time(); tx('k'); phase = 'takeoff'; landed = False; reached2 = None
    while True:
        t = time.time() - t0; st, pw = snap(t)
        if pw != pw0: print("!! RESET detected (pwrc changed): abort"); ok = False; break
        if st == 2 and reached2 is None: reached2 = t
        if phase == 'takeoff' and reached2 is not None and t - reached2 >= hover: tx('l'); phase = 'landing'; print(">>> landing command sent", flush=True)
        if phase == 'takeoff' and t > 4 and st == 0: print("!! state fell to 0 before landing: abort"); ok = False; break
        if phase == 'landing' and st == 0: print(">>> landed (state 0)"); break
        if t > 40: print("!! timeout"); ok = False; break
        time.sleep(0.05)
except KeyboardInterrupt:
    print("interrupted"); ok = False
finally:
    tx('x'); tx('c'); time.sleep(0.4); force_off()
    print("finished; state", rd('mdb', 0x20000686), "| reached state 2 at", reached2, "| clean:", ok)

#!/usr/bin/env python3
"""Flight tests at hover. ONE motor, NO props. Scenarios: estop | sigloss | throttle | pitch | roll | yaw.
Takes off (neutral sticks), waits for state 2 + 3 s, runs the scenario, waits for state 0, always ends with x.
Usage: flight_test_scenarios.py <scenario>"""
import socket, re, sys, time, struct, serial
scn = sys.argv[1]
k = socket.create_connection(('127.0.0.1', 6666), timeout=10)
def c(x):
    k.sendall(x.encode() + b'\x1a'); d = b''
    while b'\x1a' not in d: d += k.recv(4096)
    return d.split(b'\x1a')[0].decode(errors='replace').strip()
def rd(cmd, a):
    m = re.search(r":\s+([0-9a-fA-F]+)", c(f"{cmd} 0x{a:x}")); return int(m.group(1), 16) if m else None
sh = lambda v: v - 65536 if v is not None and v & 0x8000 else v
def rf(a): return struct.unpack('<f', struct.pack('<I', rd('mdh', a + 2) << 16 | rd('mdh', a)))[0]
s = serial.Serial('/dev/ttyACM1', 115200, timeout=0.1)
tx = lambda x: s.write((x + '\n').encode())
T0 = [0]
def snap(tag=''):
    o = [sh(rd('mdh', 0x20000676 + 2*i)) for i in range(4)]; st = rd('mdb', 0x20000686)
    print(f"t={time.time()-T0[0]:5.2f} {tag:14s} state={st} link={rd('mdb',0x200000eb)} f200-f204={rf(0x200006a0)-rf(0x200006a4):6.3f} A={sh(rd('mdh',0x200000a8)):5d} outs={o} mean={sum(o)//4}", flush=True)
    return st, rd('mdw', 0x40000008)
def wait(sec, tag='', stop_on0=False):
    t = time.time()
    while time.time() - t < sec:
        st, pw = snap(tag)
        if pw != PW0: raise RuntimeError("RESET detected")
        if stop_on0 and st == 0: return True
        time.sleep(0.2)
    return False
clean = True
try:
    tx('x'); tx('c'); time.sleep(0.5)
    c("mww 0x40000000 0x55aa6996"); c("mww 0x40000008 0"); c("mww 0x40000000 0"); PW0 = rd('mdw', 0x40000008)
    assert rd('mdh', 0x20000064) == 0 and rd('mdb', 0x20000686) == 0, "not calibrated/idle"
    print(f"=== scenario {scn}: takeoff"); T0[0] = time.time(); tx('k')
    while rd('mdb', 0x20000686) != 2:
        if time.time() - T0[0] > 6: raise RuntimeError("never reached state 2")
        time.sleep(0.1)
    wait(3, 'hover')
    print(f"=== {scn}: begin"); T0[0] = time.time()
    if scn == 'estop': tx('x'); wait(1.5, 'after e-stop', stop_on0=False)
    elif scn == 'sigloss': tx('z'); wait(9, 'TX paused', stop_on0=True); tx('g')
    elif scn == 'throttle':
        tx('t 255'); wait(2, 'throttle UP'); tx('t 128'); wait(1.5, 'centre')
        tx('t 0'); wait(1.2, 'throttle DOWN'); tx('t 128'); wait(1.5, 'centre')
    elif scn in ('pitch', 'roll', 'yaw'):
        cm = {'pitch': 'p', 'roll': 'r', 'yaw': 'y'}[scn]
        for v in (255, 128, 0, 128): tx(f'{cm} {v}'); wait(1.2, f'{scn} {v}')
    else: raise SystemExit("unknown scenario")
    print(f"=== {scn}: end; landing"); tx('c'); tx('l'); T0[0] = time.time()
    wait(9, 'landing', stop_on0=True)
except (RuntimeError, AssertionError, KeyboardInterrupt) as e:
    print("!! abort:", e); clean = False
finally:
    tx('g'); tx('x'); tx('c'); time.sleep(0.4)
    for _ in range(6): c("mwb 0x20000686 0"); c("mwh 0x20000674 0"); time.sleep(0.03)
    print("finished; state", rd('mdb', 0x20000686), "clean:", clean)

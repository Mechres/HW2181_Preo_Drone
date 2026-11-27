import sys, math; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *; import mathtrace
e = Emu(trace_periph=False); log = mathtrace.attach(e)
def angles():
    """angle args of the first two angle-loop PID calls this tick: fsub(setpoint, angle) at 0x2eee"""
    a = [args for pc, op, args, res in log if pc == 0x2eee and op == 'fsub']
    g = [args[1] for args in a[2:5]]                     # rate-loop calls: fsub(rate_sp, gyro_rate) for pitch, roll, yaw
    return (a[0][1], a[1][1]) + tuple(g) if len(a) >= 5 else None
def run(label, imu, ticks):
    e.load(ROOT + '/re_tools/data/snap_state2.pkl'); e.imu = list(imu); out=[]
    for t in range(1, max(ticks)+1):
        log.clear(); e.send_packet(); e.one_iteration()
        if t in ticks:
            v = angles(); out.append(f"t{t}: ang(p,r)=({v[0]:.2f},{v[1]:.2f}) rate(p,r,y)=({v[2]:.1f},{v[3]:.1f},{v[4]:.1f})" if v else f"t{t}: -")
    print(f"{label:22s} " + "  ".join(out), flush=True)
g=4096
print("--- accel tilt (gyro 0): angle estimate vs time")
for d in (10,):
    x=int(math.sin(math.radians(d))*g); z=int(math.cos(math.radians(d))*g)
    run("level", (0,0,g,0,0,0,0), (1, 100))
    run(f"accel X tilt {d} deg", (x,0,z,0,0,0,0), (1, 5, 25, 100, 250, 500)); run(f"accel Y tilt {d} deg", (0,x,z,0,0,0,0), (1, 5, 25, 100, 250, 500))
print("--- gyro raw 1000 on one axis (accel level): rate reading and angle")
for name, imu in (("gyro X", (0,0,g,0,1000,0,0)), ("gyro Y", (0,0,g,0,0,1000,0)), ("gyro Z", (0,0,g,0,0,0,1000))):
    run(name, imu, (1, 10, 50))

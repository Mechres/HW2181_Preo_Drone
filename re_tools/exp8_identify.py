import sys, math; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
s32 = lambda x: x-(1<<32) if x>=1<<31 else x
e = Emu(trace_periph=False)
def run(label, adc=2468, imu=(0,0,4096,0,0,0,0), ticks=250, pkt={}):
    e.load(ROOT + '/re_tools/data/snap_state2.pkl'); e.adc = adc; e.imu = list(imu)
    acc=[]
    for t in range(ticks):
        e.send_packet(**pkt); e.one_iteration()
        n=[c for c in e.upd if c[0]==0x178a]
        if t >= ticks-6 and n: acc.append([s32(x) for x in n[-1][1]])
    m=[round(sum(c[i] for c in acc)/len(acc)) for i in range(4)] if acc else None
    bat = 4095-adc
    print(f"{label:32s} adc={adc} bat={bat} scale?  state={e.r8(0x20000686)} outs={m}", flush=True)
print("-- battery (value = 4095-adc); hover output vs voltage")
for adc in (2468, 2200, 2100, 2050, 2000, 1950, 1900, 1850, 1800): run(f"battery adc {adc}", adc=adc)
print("-- tilt: accel x = sin(a)*4096 (pitch/roll axis?)")
for deg in (-10,-5,5,10):
    x=int(math.sin(math.radians(deg))*4096); z=int(math.cos(math.radians(deg))*4096)
    run(f"accel x tilt {deg:+d} deg", imu=(x,0,z,0,0,0,0)); run(f"accel y tilt {deg:+d} deg", imu=(0,x,z,0,0,0,0))
print("-- gyro rate (raw)")
for g in (100, 500):
    run(f"gyro x {g}", imu=(0,0,4096,0,g,0,0)); run(f"gyro y {g}", imu=(0,0,4096,0,0,g,0)); run(f"gyro z {g}", imu=(0,0,4096,0,0,0,g))

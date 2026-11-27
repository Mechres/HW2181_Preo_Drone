import sys; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
s32 = lambda x: x-(1<<32) if x>=1<<31 else x
e = Emu(trace_periph=False)
for adc in (2468, 2200, 2080, 1990, 1900):
    e.load(ROOT + '/re_tools/data/snap_state2.pkl'); e.adc = adc
    for t in range(700): e.send_packet(thr=0x00); e.one_iteration()      # byte1=0: full pitch stick
    n=[c for c in e.upd if c[0]==0x178a]; a=[s32(x) for x in n[-1][1]] if n else None
    print(f"adc={adc} bat={4095-adc} scale_cell={e.r32(0x2000073c)} bat_value_cell={e.r16(0x200006ba)} outs={a} spread={(max(a)-min(a)) if a else None}", flush=True)

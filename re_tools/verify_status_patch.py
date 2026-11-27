import sys, struct; sys.path.insert(0, __file__.rsplit('/',1)[0])
from emu import *
BASE = ROOT + '/fw_patched_crcbypass.bin'; PATCHED = ROOT + '/' + (sys.argv[1] if len(sys.argv) > 1 else 'fw_patched_status_tx.bin')
s32 = lambda x: x-(1<<32) if x>=1<<31 else x
def outputs(fw, ticks, snap='snap_state2.pkl', pkt=lambda t: {}):
    e = Emu(trace_periph=True, fw_path=fw); e.load(ROOT + '/re_tools/data/' + snap)
    outs=[]; tbw=[]; writes=[]
    for t in range(ticks):
        e.send_packet(**pkt(t)); r = e.one_iteration(); assert r == "ok", r
        outs.append(tuple(tuple(s32(x) for x in a) for c, a in [(c[0], c[1]) for c in e.upd]))
        for k in e.log:
            if k[0]=='W' and k[2]==0x40006420: tbw.append((t, k[4] & 0xffffffff))
            if k[0]=='W' and 0x40006400 <= k[2] <= 0x4000641f: writes.append((k[2], k[4]))
    return e, outs, tbw, writes
eb, ob, _, _ = outputs(BASE, 300)
ep, op, tbw, uw = outputs(PATCHED, 300)
print("baseline vs patched UpdateMotors args over 300 state-2 ticks identical:", ob == op)
print("UART1 config writes seen (offset,value):", sorted(set((hex(a & 0xff), hex(v)) for a, v in uw)))
print("PAFUNC1 after patch =", hex(ep.r32(0x40000428)), "(PA9 nibble bits 7:4 should be 1)")
pk = [(t, w) for t, w in tbw]
print(f"TBW word writes: {len(pk)} in 300 ticks -> packets every {[pk[i+2][0]-pk[i][0] for i in range(0, min(len(pk)-2, 6), 2)]} ticks")
for i in range(0, min(6, len(pk)), 2):
    b = struct.pack('<II', pk[i][1], pk[i+1][1]); x = 0
    for v in b[1:6]: x ^= v
    print(f"  tick {pk[i][0]:3d}: bytes {b.hex(' ')}  header={b[0]:#x} state={b[1]} bat={b[2]|b[3]<<8} link={b[4]} flags={b[5]:03b} xor_ok={b[6]==x} footer={b[7]:#x}")
print("expected: state", ep.r8(0x20000686), " bat", ep.r16(0x200006ba), " link", ep.r8(0x200000eb), " g64", ep.r16(0x20000064))

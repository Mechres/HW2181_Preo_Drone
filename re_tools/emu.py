#!/usr/bin/env python3
"""Unicorn emulation harness for the HW2181 firmware (Cortex-M0, Thumb).

Runs one main-loop iteration (tick flag at 0x20000060, loop head 0xf82, returns
at the tail `bl 0xf82` at 0x182e) from a RAM snapshot, logs peripheral accesses,
and captures the args of UpdateMotors (0x178a normal, 0x168a failsafe).
Use ~/.local/share/re_venv/bin/python (has unicorn).
"""
import struct, sys, collections
from unicorn import *
from unicorn.arm_const import *

ROOT = __file__.rsplit('/re_tools/', 1)[0]
FLASH, RAM, RAMSZ = 0x0, 0x20000000, 0x2000     # real RAM is 8 KB (verified by probing the drone)
LOOP_HEAD, LOOP_END = 0xf82, 0x182e
UPD_NORMAL, UPD_FAIL = 0x178a, 0x168a
SP_MAIN = 0x200004a0

class Emu:
    def __init__(self, ram_file=ROOT + '/re_tools/data/ram_idle.bin', trace_periph=True, fw_path=None):
        self.uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        fw = open(fw_path or (ROOT + '/fw_full.bin'), 'rb').read()
        self.uc.mem_map(FLASH, 0x10000); self.uc.mem_write(FLASH, fw)
        self.uc.mem_map(RAM, RAMSZ); self.uc.mem_write(RAM, open(ram_file, 'rb').read()[:RAMSZ])
        self.uc.mem_map(0x40000000, 0x100000)      # peripherals (plain memory + hooks)
        self.uc.mem_map(0xE0000000, 0x100000)      # core peripherals
        self.periph_reads = {}                     # addr -> callable or int, overrides
        self.log = []; self.trace_periph = trace_periph
        self.upd = []                              # captured UpdateMotors calls
        self.uc.hook_add(UC_HOOK_MEM_READ, self._pread, begin=0x40000000, end=0xE00FFFFF)
        self.uc.hook_add(UC_HOOK_MEM_WRITE, self._pwrite, begin=0x40000000, end=0xE00FFFFF)
        for a in (UPD_NORMAL, UPD_FAIL): self.uc.hook_add(UC_HOOK_CODE, self._code, begin=a, end=a)   # only fire at the two UpdateMotors call sites

    def _pread(self, uc, access, addr, size, value, _):
        v = self.periph_reads.get(addr)
        if callable(v): v = v(self)
        if v is not None: uc.mem_write(addr, struct.pack('<I', v & 0xffffffff)[:size] if size <= 4 else b'')
        if self.trace_periph: self.log.append(('R', uc.reg_read(UC_ARM_REG_PC), addr, size))
    def _pwrite(self, uc, access, addr, size, value, _):
        if self.trace_periph: self.log.append(('W', uc.reg_read(UC_ARM_REG_PC), addr, size, value))
    def _code(self, uc, addr, size, _):
        if addr in (UPD_NORMAL, UPD_FAIL):
            self.upd.append((addr, [uc.reg_read(r) & 0xffffffff for r in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)]))

    # convenient RAM access
    def r8(self, a): return self.uc.mem_read(a, 1)[0]
    def w8(self, a, v): self.uc.mem_write(a, bytes([v & 0xff]))
    def r16(self, a, signed=False):
        v = struct.unpack('<H', self.uc.mem_read(a, 2))[0]
        return v - 65536 if signed and v & 0x8000 else v
    def w16(self, a, v): self.uc.mem_write(a, struct.pack('<H', v & 0xffff))
    def r32(self, a): return struct.unpack('<I', self.uc.mem_read(a, 4))[0]
    def w32(self, a, v): self.uc.mem_write(a, struct.pack('<I', v & 0xffffffff))
    def rf(self, a): return struct.unpack('<f', self.uc.mem_read(a, 4))[0]

    REGS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7)
    imu = [0, 0, 4096, 0, 0, 0, 0, 0]              # ax ay az temp gx gy gz (signed 16, big-endian on the wire)
    def _imu_next(self, _):
        i = self._imu_i; self._imu_i += 1
        words = list(self.imu[:3]) + [0] + list(self.imu[4:7]) if len(self.imu) >= 7 else [0]*7
        w = words[(i // 2) % 7] & 0xffff
        return (w >> 8) & 0xff if i % 2 == 0 else w & 0xff
    _imu_i = 0
    adc = 2468                                     # ~4.35 V (value = 4095 - adc)
    def send_packet(self, thr=0x80, yaw=0x80, pit=0x80, rol=0x80, btn=0):   # NOTE arg names are BYTE positions: thr=byte1 (PITCH), yaw=byte2 (ROLL), pit=byte3 (THROTTLE), rol=byte4 (YAW)
        b = [0x66, thr, yaw, pit, rol, btn]; b.append(b[1] ^ b[2] ^ b[3] ^ b[4] ^ b[5]); b.append(0x99)
        self.uc.mem_write(0x2000009c, bytes(b)); self.w8(0x20000094, 1)       # rx buffer + new-packet flag
        self.w8(0x200000eb, 2); self.w32(0x20000130, 0)                       # link mode UART, silence counter
    def call(self, addr, r0=0, r1=0, r2=0, r3=0, max_insn=20000):
        """Call a leaf/library function; returns (r0,r1,r2,r3, nzcv)."""
        u = self.uc; RET = 0x7ffc
        for r, v in zip(self.REGS[:4], (r0, r1, r2, r3)): u.reg_write(r, v & 0xffffffff)
        u.reg_write(UC_ARM_REG_SP, 0x20003800); u.reg_write(UC_ARM_REG_LR, RET | 1)
        u.emu_start(addr | 1, RET, count=max_insn)
        xpsr = u.reg_read(UC_ARM_REG_XPSR)
        return tuple(u.reg_read(r) for r in self.REGS[:4]) + ((xpsr >> 28) & 0xf,)
    def save(self, path):
        import pickle
        pickle.dump((bytes(self.uc.mem_read(RAM, RAMSZ)), [self.uc.reg_read(r) for r in self.REGS],
                     self.uc.reg_read(UC_ARM_REG_SP), self.uc.reg_read(UC_ARM_REG_LR)), open(path, 'wb'))
    def load(self, path):
        import pickle
        ram, regs, sp, lr = pickle.load(open(path, 'rb'))
        self.uc.mem_write(RAM, ram[:RAMSZ])
        for r, v in zip(self.REGS, regs): self.uc.reg_write(r, v)
        self.uc.reg_write(UC_ARM_REG_SP, sp); self.uc.reg_write(UC_ARM_REG_LR, lr)
    def one_iteration(self, max_insn=3_000_000, first=False):
        u = self.uc
        self.w8(0x20000060, 1)                       # tick flag
        if first:
            for r in self.REGS: u.reg_write(r, 0)
            u.reg_write(UC_ARM_REG_SP, SP_MAIN); u.reg_write(UC_ARM_REG_LR, 0xdead0001)
        self.periph_reads[0x40009014] = self._imu_next; self._imu_i = 0
        self.periph_reads.setdefault(0x40001014, 1); self.periph_reads[0x40001000] = lambda emu: emu.adc   # ADC done flag / data
        self.upd.clear(); self.log.clear()
        try:
            u.emu_start(LOOP_HEAD | 1, LOOP_END, count=max_insn)
            done = u.reg_read(UC_ARM_REG_PC) & ~1 == LOOP_END
        except UcError as e:
            return f"UcError {e} at pc={u.reg_read(UC_ARM_REG_PC):#x}"
        return "ok" if done else f"stopped (insn limit) at pc={u.reg_read(UC_ARM_REG_PC):#x}"

if __name__ == '__main__':
    e = Emu()
    print("result:", e.one_iteration(first=True))
    print("UpdateMotors captures:", [(hex(a), args) for a, args in e.upd])
    cnt = collections.Counter((k[0], k[1], k[2]) for k in e.log)
    print("peripheral accesses (R/W, pc, addr) x count, top 25:")
    for (rw, pc, addr), n in cnt.most_common(25): print(f"  {rw} pc={pc:#06x} addr={addr:#010x} x{n}")

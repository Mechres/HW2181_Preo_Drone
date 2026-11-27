#!/usr/bin/env python3
"""Usage: build_status_patch.py [--invert | --direct]      (default --invert)
Builds the status-packet patch and splices it onto fw_patched_crcbypass.bin (the image that was flashed
before any status patch). Does NOT flash. Output: fw_patched_status_tx_inv.bin (--invert: UART1 TX polarity
inverted via CON0.TXP, for the stock board's inverting LED-pad driver) or fw_patched_status_tx.bin (--direct:
normal polarity, for a board with PA9 wired straight to the receiver).
Layout: code at 0x2076..0x2117 (nop at 0x2076, routine from 0x2078), literals at 0x211c.. (the old f_2076 pool);
the shared literal word at 0x2118 (0x40000400, used by the LED helpers) is never touched."""
import subprocess, sys, os
R = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(R)
inv = '--direct' not in sys.argv
defs = ['--defsym', 'TX_INVERT=1'] if inv else []
subprocess.check_call(['arm-none-eabi-as', '-mcpu=cortex-m0', '-mthumb'] + defs + [f'{R}/status_tx.S', '-o', f'{R}/status_tx.o'])
subprocess.check_call(['arm-none-eabi-ld', '-T', f'{R}/status_tx.ld', f'{R}/status_tx.o', '-o', f'{R}/status_tx.elf'])
subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', f'{R}/status_tx.elf', f'{R}/status_tx.bin'])
blob = open(f'{R}/status_tx.bin', 'rb').read()               # starts at 0x2078; literals at offset 0xA4 (= 0x211c)
assert len(blob) >= 0xA4 and blob[0xA0:0xA4] == b'\x00\x00\x00\x00', "gap over the shared word must be empty"
code, pool = blob[:0xA0], blob[0xA4:]
assert len(pool) <= 0x2140 - 0x211c, "pool too big"
base = bytearray(open(f'{ROOT}/fw_patched_crcbypass.bin', 'rb').read()); old = bytes(base)
code = code.rstrip(b'\x00') if False else code
base[0x2076:0x2078] = b'\x00\xbf'                                  # nop; callers enter at 0x2076
base[0x2078:0x2078 + len(code)] = code                            # includes trailing zero padding up to 0x2117
base[0x211c:0x211c + len(pool)] = pool
out = f"{ROOT}/fw_patched_status_tx{'_inv' if inv else ''}.bin"; open(out, 'wb').write(base)
diff = [i for i in range(len(base)) if base[i] != old[i]]
ok = all((0x2076 <= i < 0x2118) or (0x211c <= i < 0x2140) for i in diff)
print(f"wrote {out} [{'INVERTED TX (TXP=1)' if inv else 'normal polarity'}]: code {len(code)} B @0x2078, pool {len(pool)} B @0x211c, {len(diff)} bytes changed")
print("changes only inside 0x2076..0x2117 and 0x211c..0x213f:", ok, "| shared word 0x2118..0x211b untouched:", base[0x2118:0x211c] == old[0x2118:0x211c],
      "| everything from 0x2140 on untouched:", base[0x2140:] == old[0x2140:])
assert ok

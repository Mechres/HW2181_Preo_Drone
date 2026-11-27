# Status packet on PA9 (UART1 TX) — patch draft (NOT flashed)

Replaces the LED pattern function `f_2076` (called once per 4 ms tick at `0x179c`)
with a routine that sends a status packet from **PA9 (pin 48, the LED pin) = UART1 TXD1**.
Use only after the LED is removed from that pin.

## Files
- `patches/status_tx.S` — Thumb-1 source (160 bytes, fits exactly in `0x2078..0x2117`)
- `patches/build_status_patch.py` — assembles and splices onto `fw_patched_crcbypass.bin`
  (the currently flashed image); writes `fw_patched_status_tx.bin`. Asserts that only
  `0x2076..0x2117` changed and the shared literal pool at `0x2118` is intact.
- `re_tools/verify_status_patch.py` — emulator verification.

## Packet (8 bytes, 19200 8N1, every 25 ticks = 100 ms)
`A5 | state | batL | batH | link | flags | xor | 5A`
- `state` (`S+0x42`): 0 disarmed, 2 flying, 3 takeoff, 4 landing
- `bat` (`S+0x76`, 16-bit LE) = 4095 - avg ADC; **V = (4046.9 - bat) / 556.2** (larger = lower battery)
- `link`: 0 none, 1 RF, 2 UART
- `flags`: bit0 low-battery flag (<3.17 V), bit1 land latch (<3.07 V), bit2 IMU calibrated
- `xor` = state ^ batL ^ batH ^ link ^ flags

## Mechanism
- Tick counter in unused RAM byte `0x20001f00` (real RAM is 8 KB; a first draft used 0x20003f00, which is not RAM — found on hardware) (garbage at power-up is harmless: `>=25` resets it).
- On each send tick (idempotent init): `PAFUNC1 = (PAFUNC1 & ~0xF0) | 0x10` (PA9 -> TXD1,
  other pins preserved), `UART1_BRR = 2500`, `CON1 = 0x100`, `CON0 = 1`.
- UART1's clock is already enabled at reset (SCU PCLKEN0 `0x13131ff7`, bit 17), so no SCU
  unlock is needed. UART1 is unused by the stock firmware.
- Two word writes to `UART1_TBW` (`0x40006420`) with a ~8 us busy-wait between them (low byte
  is sent first; four bytes per write; the buffer holds 8 + shift register).
- Baud: `48 MHz / (16 * 156.25) = 19200`. PCLK ~ 48 MHz was inferred from the working
  EUART0 RX (19230 baud from the same clock) — not measured directly.

## Verified in the emulator (Unicorn, real firmware)
- UpdateMotors args identical to the unpatched image over 300 state-2 ticks.
- Packets every 25 ticks, fields and checksum correct, e.g. `a5 02 5b 06 02 04 59 5a`
  (state 2, bat 1627, link 2, calibrated).
- Only UART1 CON0/CON1/BRR and PAFUNC1 are written; nothing else outside the function changed.

## NOT verified (needs hardware)
- That the pin really toggles and the ESP32 sees clean 19200 8N1 (PCLK assumption).
- The ~8 us gap between the two word writes is enough (if TB7 were still full the second
  word would be dropped and the packet truncated: increase the loop count).
- Timing impact: the routine adds ~60 instructions once per 25 ticks (well under 1 % of a tick).
- Flashing risk: a bad page write is recoverable over SWD only while the debug pads stay accessible.

## Flash / rollback (one 1 KB page: `0x2000..0x23FF` = page 8; OpenOCD must be running)
```
python3 swd_tools/iap_program_page.py 8 fw_patched_status_tx.bin     # apply (verifies byte-for-byte)
python3 swd_tools/iap_program_page.py 8 fw_patched_crcbypass.bin     # roll back to the current image
python3 swd_tools/iap_program_page.py 8 fw_full.bin                  # or to the original (would re-enable the CRC check!)
```
Check the tool's usage note first; it erases and reprograms the whole page from the given image.

## Receiving on the ESP32
UART1 RX on a spare GPIO at 19200 8N1; sync on `A5`, check `5A` and the xor. Battery volts
`V = (4046.9 - bat) / 556.2`; treat `flags & 2` or `V < 3.5` as land-now.

---
# Status: FLASHED to the drone (page 8), hardware bring-up notes (2026-09-29)

- Live flash was byte-identical to `fw_patched_crcbypass.bin` before flashing (dump saved as
  `re_tools/data/flash_live_full.bin`); `iap_program_page.py 8 fw_patched_status_tx.bin` verified
  byte-for-byte. Roll back with `... 8 fw_patched_crcbypass.bin`.
- **Bug found on hardware:** the first draft kept its 25-tick counter at `0x20003f00`, which is not
  RAM (RAM is 8 KB, `0x20000000-0x20001fff`; the emulator had wrongly mapped 16 KB and hid it).
  Fixed: counter at `0x20001f00`; the emulator now maps 8 KB.
- **Verified on the chip:** the routine is called every tick (breakpoint at `0x2076`: r0 = link, r1 = S);
  `PAFUNC1` = `0x10330010` (PA9 = TXD1, PA12/13/15 preserved), UART1 `CON0/CON1/BRR` = `0x1/0x100/0x9c4`,
  `STA` = 0 between packets, `IF` = 3 (transmit-complete flags set). Pin-level/baud check: pending
  (needs the ESP32 RX wire on pin 48).
- **I2C hang hazard (not caused by the patch):** halting or resetting the drone with the debugger during
  an I2C transaction can leave the MPU6050/SPL06 holding **SDA (PA19) low**. Symptom: after `reset run`
  the drone never reaches its main loop; `g64 = 0`, `link 0`, PC sits at `0x1e3c` (delay) called from
  `f_201c`, the boot sensor-init retry loop (`0xf0c: bl 0x331c` -> `blink 12x` -> retry). Fix:
  `python3 swd_tools/i2c_recover.py` (clocks SCL over SWD until SDA releases; took 6 pulses) or
  power-cycle the drone. Prefer not to `reset run` in the middle of a test.

---
# First wire test (2026-09-29): the LED pad is INVERTED

With the ESP32 GPIO5 wired to the board's LED pad, the drone driving PA9 as a plain GPIO (CPU halted) gave
**GPIO5 = NOT PA9** (PA9 low -> GPIO5 high, PA9 high -> GPIO5 low). The stock board has an inverting
driver between PA9 and the LED (transistor/MOSFET), so the LED pad is not PA9 itself. Consequences:
- A UART TX (idle high) appears as a constantly-low line at the pad: the ESP32 receives framing-error
  garbage in 120-byte bursts (raw count rises, checksums fail). This is *not* a baud problem.
- Options: (a) wire to the PA9 pin/pad upstream of the driver (pin 48 or the transistor's base resistor);
  (b) for testing on this board, invert the UART output with **CON0.TXP (bit 12)** so the pad sees
  normal polarity (`CON0 = 0x1001`); the final tiny drone with PA9 wired directly needs `TXP = 0`.
- Voltage warning: the LED-pad node may be pulled toward the battery rail when the transistor is off;
  measure it before leaving an ESP32 GPIO (3.6 V max) connected, or add a series resistor.
- Also observed: after a few toggles the drone-side PA9 readback stuck at 1 while the pad still followed
  earlier writes — consistent with the transistor stage loading the pin; not investigated further.

---
# RESULT (2026-09-29): working on hardware with the inverted build

- Flashed `fw_patched_status_tx_inv.bin` (UART1 `CON0 = 0x1001`, TXP = 1) to page 8; the tool verified it
  byte for byte. LED pad measured 2.9 V (safe for the ESP32-C3, max 3.6 V), wired to ESP32 GPIO5.
- **ESP32 receives clean status packets at ~10 Hz**: `ok` climbs steadily, `age` 70-90 ms, `bad` frozen
  (all bad frames were from the earlier non-inverted test), pad idles high.
- Decoded live: state 0, link 2, battery 1919 = 3.83 V (`V = (4046.9 - bat) / 556.2`), flags 0 (not calibrated
  because the drone is tilted on the bench).
- Link field check: pausing the ESP32 control packets makes the reported `link` go 2 -> 0 after ~3.2 s
  and back to 2 on resume, matching the firmware's signal-loss timeout.
- The inverted build can stay on this board permanently. For a board with PA9 wired **directly** to the
  receiver (the tiny drone), rebuild with `python3 patches/build_status_patch.py --direct`
  (-> `fw_patched_status_tx.bin`, normal polarity) and flash page 8 with it.
- Build/verify: `build_status_patch.py [--invert|--direct]`, `re_tools/verify_status_patch.py <image>`.
  Code is 160 B at 0x2078 (nop at 0x2076), literals moved to 0x211c (the shared word at 0x2118 untouched).
- ESP32 diagnostics: `v` (counts + decoded), `w` (live print), `d` (raw capture), `q` (GPIO5 level).

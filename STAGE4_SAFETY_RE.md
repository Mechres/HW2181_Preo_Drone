# Stage 4 — Safety behaviour (static analysis + bench checks)

Firmware `fw_full.bin`, Thumb, base 0. Tools: `re_tools/xref.py` (const / calls /
funcs / dis). "Verified" = seen on the bench; "static" = from disassembly only.

## Timing
- Main loop is tick-driven (flag polled at `0xf82`). Filter timestep constant
  is 0.004 s and the calibration counter drops ~250 per second => **tick
  = 4 ms (250 Hz)**. (static + observed)

## 1. Signal loss (static; timing to be measured)
`f_245c` (called every tick at the end of the flight loop, `0x1794`):
- Link struct `0x200000e8`: `[+3]` link mode (0 none, 1 RF, 2 UART),
  `[+4]` RF channel index, `[+0x48]` = `0x20000130` silence counter.
- Any accepted packet clears the counter: UART parser `0x1d98`, RF `0x1d1a`,
  and paths in `0x24b4`, `0x2582`, `0x233a`, `0x3c6e`.
- If link mode != 0 the counter increments every tick. When it reaches
  **800 ticks (`25<<5`, ~3.2 s at 4 ms)**: link mode -> 0, counter -> 0,
  stick args cleared, RF re-init (`0x1b9a`), and
  **if flight state (`[args+0x42]`) == 2 it is set to 4 (landing), else to 0.**
- So losing the ESP32 while flying starts the firmware's auto-landing
  (state 4, which returns to 0 by itself); losing it while on the ground/armed
  disarms.
- **Verified on the bench (one motor, props off):** ESP32 `z` (pause TX) from
  state 2: link mode 2 -> 0 and state 2 -> 4 at **3.18 s** (matches 800 x 4 ms),
  then state 4 -> 0 at 4.79 s (landing took ~1.6 s here; the button-triggered
  landing earlier took ~5.7 s, so landing duration is not a fixed tick count).
  Resuming TX restores link mode 2 but the state stays 0 (must re-arm).

## 2. Battery (static; volt mapping to be calibrated)
`f_21c8`, called once per main loop (`0xfbc`), samples every 10th tick:
- value = `0xfff - avg(ADC channel 12, 40 samples)`; accepted raw window
  801..3999. **Larger value = lower battery.** Result at
  `0x200006ba` (`[sp+0x204+22]`, sp = `0x200004a0`).
- Thresholds on that value:
  | value | effect |
  |---|---|
  | > 2281 | low-voltage flag `[0x2000001e] = 1` |
  | > 2340 (`0x924`) | one-time latch `[0x2000001d] = 1`: state != 0/1 (flying) -> **4 (land)**, else -> 0 |
  | <=1989 / <=2047 / <=2106 / <=2164 / above | output scale `[r5+0x74]` = 100 / 120 / 140 / 160 / 180 |
- Scale factor rises as the battery sags (battery compensation); where it is
  applied is a stage 2 question. Note `[0x2000001d]` is the same byte the
  takeoff code (`0x3d10`) tests — after a low-battery latch, takeoff via
  button bit 0 is refused until reset.
- **Calibration (multimeter-measured supply volts, one board):**
  | supply (V) | value |
  |---|---|
  | 4.351 | 1627 |
  | 3.970 | 1839 |
  | 3.763 | 1954 |
  Perfectly linear: **value = 4046.9 - 556.2 x V** (residuals <= 0.1). So
  `V = (4046.9 - value) / 556.2`. A charged 1S LiPo (4.20 V) reads ~1711.
  (The bench supply's own display read ~0.15 V low; use the multimeter.)
- **Thresholds in volts** (measured at the ADC divider, no motor load —
  in flight the reading sags, so these trigger earlier under load):
  | value | volts | effect |
  |---|---|---|
  | > 1989 | < 3.70 | output scale 100 -> 120 |
  | > 2047 | < 3.60 | 140 |
  | > 2106 | < 3.49 | 160 |
  | > 2164 | < 3.39 | 180 |
  | > 2281 | < 3.17 | low-voltage flag `[0x2000001e]` (LED pattern in `f_2076` at `0x20a0`) |
  | > 2340 | < 3.07 | latch `[0x2000001d]`: land if flying, else disarm; also refuses takeoff (`0x3d10`) and gates the pitch>200 branch (`0x1428`, `0x1646`) |
  The landing latch at ~3.07 V is low for a 1S LiPo (damage below ~3.0 V);
  under load the sagging cell will trip it earlier, but plan to land by
  ~3.5 V yourself. The ESP32 has no way to read battery (no telemetry
  found yet).

## 3. Motor output limits (static)
`UpdateMotors` (`0x1f30`): four args, each clamped to **0..1000**, written to
PWM compare registers (offsets 0x30 / 0x38 of two timers at `0x1fe4` / `0x1fdc`
bases). 1000 = full duty, 0 = off, else compare = value - 1.

## 4. Commanded stops (verified, see SESSION4_GATE_FINDINGS.md)
UART buttons: 0x04 emergency stop (state 2->0 in <0.3 s), 0x02 landing
(2->4->0 in ~6 s), 0x01 takeoff.

## 5. Other exits from state 2 (static, not fully decoded)
- `0x1514-0x1522`: state -> 0 if a float `r6` (from `f_4988`, IMU related)
  is > +0.5 or < -0.5 — looks like a tilt/crash guard. Stage 2/3.
- `0x1524-0x1552`: all four processed output slots negative -> state 0.
- Falsified: all four *raw* sticks at minimum does NOT exit state 2.

## Power-supply behaviour (bench)
Four motors starting reset the MCU (POR flags) on a 4.2 V / 2 A bench supply
even with a capacitor; one motor is fine (0.3-0.4 A draw).

## Still open in stage 4
Measure signal-loss and landing timings; calibrate battery volts; check
what happens on low-battery/scale in flight; watchdog/reset behaviour
(no WDT use found).

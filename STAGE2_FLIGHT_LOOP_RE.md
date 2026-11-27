# Stage 2 — Flight loop and mixer (work in progress)

Firmware `fw_full.bin` (Thumb, base 0). Sources of evidence: static disassembly
(`re_tools/xref.py`, `re_tools/decomp.sh` = radare2 + r2dec), **CPU emulation**
(`re_tools/emu.py`, Unicorn, runs the real main loop from a RAM snapshot), and
bench tests over SWD/UART. Emulator-derived claims are marked *(emu)*.

## Big correction: UART packet byte order
Packet: `66 [pitch] [roll] [throttle] [yaw] [buttons] [xor] 99` (order corrected in Update 4; the table below has the fixed labels). Decoder `f_3c6e` copies
`b3 -> 0x2000003A`, `b4 -> 0x3C`, `b1 -> 0x3E`, `b2 -> 0x40` (raw*4-512). The
mixer shows these are:

| byte | global | meaning *(emu)* |
|---|---|---|
| b1 | `0x3E` | **pitch**: differential (r0,r1) vs (r2,r3) |
| b2 | `0x40` | **roll**: differential (r0,r3) vs (r1,r2) (**corrected**, see Update 4) |
| b3 | `0x3A` | **throttle**, rate/dwell style (below) |
| b4 | `0x3C` | **yaw** rate: differential (r0,r2) vs (r1,r3) (**corrected**, see Update 4) |
| b5 | -- | buttons (see SESSION4_GATE_FINDINGS.md) |

So all earlier hardware tests that sent "throttle" in b1 (value 0..255 with 0x80
elsewhere) were really driving **pitch**, and b1=0 meant full pitch. That is
why state-2 outputs were lopsided (e.g. `[1199, 955, 239, 490]`) and why the
"throttle 60" runs never behaved like throttle. The ESP32 firmware now sends
`[pitch][yaw][throttle][roll]`, neutral 0x80 for all, cap default 255.
(The old names in SESSION3/4 docs — "pitch=0x3A, throttle=0x3E" — were the
wrong way round.)

## Mixer (X-quad, emulated with a still, level, calibrated IMU)
`UpdateMotors(r0,r1,r2,r3)` args, state 2, sticks neutral: **~880 on all four**
(88 % duty). Each output is clamped to 0..1000 inside `UpdateMotors`; the
pre-clamp value can exceed that (seen 1199, negatives).
- Pitch (b1) 0 -> 255: (r0,r1) 580 -> 1173, (r2,r3) 1178 -> 585 (about
  +-300 for full deflection, ~2.3 counts per raw unit). Symmetric, linear.
- Yaw (b2): same magnitude, diagonal pairs.
- Roll (b4): differential pairs, ~7x larger gain than pitch/yaw
  (raw 64 -> [1199,-184,1199,-184]); likely angle-mode P on roll. TODO check.
- Throttle (b3): **no steady-state effect** on the outputs with a still IMU
  (880 for b3 = 100..255) — it changes dwell counters, not a direct collective.
  Holding b3 at 0 for ~400-500 ticks (1.6-2 s) **disarms** (state 0).
  Code paths (coverage diff): b3 > +200 decoded runs `0x1496-0x14ca`
  (dwell counter `[0x20000006]` up to 500 + float math), b3 < -199 runs
  `0x14cc-0x150c` (counter `[0x20000008]`), b3 near centre `0x1448-0x1478`.
  How throttle actually changes thrust in flight (vertical accel /
  altitude-hold estimate?) is still open.
- Tilt/gyro step tests saturate the outputs (PID gains are high). Constants
  seen: filter 0.95/0.05, dt 0.004, Kp 3.0, Ki 0.004(0x1350=0.02?), scale 100,
  literals near `0x1340-0x1364`.

## Flight states (byte `0x20000686`)
0 disarmed/zero, 1 constant 150 outputs, 2 flying (`0x1414` block), 3 takeoff
spin-up, 4 landing. **3 -> 2 is automatic**: in state 3 `f200`
(`0x200006a0`, float) gains 0.002 per tick; state becomes 2 when
`f200 > f204 + 1.2` (`0x200006a4`), i.e. after ~600 ticks = **2.4 s**
(hardware: takeoff bit at 1.0 s -> state 2 at 3.6 s). *(emu + hw)*

## State-2 motor check pulse (`0x1672-0x1738`)
Every **21 ticks (84 ms)** in state 2 the firmware calls `UpdateMotors(0,0,0,0)`
(`0x168a`), delays (`0xea4`), reconfigures the motor pin registers
(`0x3000000c`, `0x40000400`), delays (`0xe94`), reads `0x40000400` bit2/3/28/29
and, per motor, counts consecutive samples where the pin reads high while that
motor's output > 550 (`0x226`). More than 4 consecutive hits on any motor ->
counters cleared and **state -> 0 (disarm)**. Probably a stall/disconnect
(back-EMF) test. With one motor connected the drone stayed in state 2 on the
bench, so the pin polarity is not what "disconnected" naively suggests. TODO.

## Soft-float helpers (identified by calling them in the emulator)
`0x6ed0` fadd, `0x70d0` fsub, `0x6fb0` fmul, `0x5cec` fdiv, `0x5c94` float->double,
`0x5108` double->float, `0x59ca` int16->double, `0x59da` uint->double,
`0x5ee0`/`0x5ef0` int->float, `0x5476` dadd, `0x548c` dsub, `0x59e0` dmul,
`0x54d0` ddiv, `0x6e68` `__aeabi_cdrcmple`-style (flags = compare(r2:r3, r0:r1);
`bcs` = r2:r3 >= r0:r1), `0x62a6` switch8 helper.

## Emulator (`re_tools/`, run with `~/.local/share/re_venv/bin/python`)
- `emu.py`: Unicorn Cortex-M0, one loop iteration per `one_iteration()`
  (tick flag `0x20000060`, head `0xf82`, tail `0x182e`), UART packet injection
  (`send_packet`), IMU (`imu` list; I2C0 RBR `0x40009014` stub), ADC stubs
  (`0x40001000/14`), `call()` for helpers, snapshots (`save/load`).
- `make_snapshots.py` builds `data/snap_calibrated.pkl` and `snap_state2.pkl`
  (~20 s); `exp*.py` are the experiments behind this file.
- Validation: emulated state-3 outputs `[1199,969,265,522]` vs hardware
  `[1199,954,239,489]`; takeoff bit -> state 3, `sig=500`; 3 -> 2 after 600 ticks.
- Limits: peripherals are stubs; only the IMU and ADC are modelled.

## Open (stage 2)
1. Thrust/collective: what raises or lowers the common output (b3 dwell +
   vertical-accel logic, battery scale factor).
2. Where the 100..180 battery scale is applied.
3. PID structure and gains (0xd98, 0x40ac/0x4988 IMU functions), angle vs rate mode.
4. Motor-check pulse semantics; which pin is which motor.
5. Re-run hardware tests with the corrected packet order (neutral 0x80).

---
# Update 2 — controller structure (emulator math trace, `re_tools/mathtrace.py`)

`mathtrace.py` intercepts the soft-float helpers and logs readable operations
(validated: identical `UpdateMotors` args with/without interception).
`exp12_trace_tick.py <lo> <hi> "<packet kwargs>"` prints one tick's arithmetic
for callers in `[lo,hi)`. Note: the emulator's `send_packet(thr=,yaw=,pit=,rol=)`
argument names are **byte positions** (`thr`=byte1=pitch, `pit`=byte3=throttle).
Full-tick trace: `re_tools/data/trace_tick_full.txt`.

## Pipeline per 4 ms tick (state 2)
1. **Stick decode** (`f_3c6e`): decoded = raw*4 - 512.
2. **Stick -> angle setpoint** (`0x3e98-0x3f04`, in `f_3c6e`):
   pitch sp = decoded * 2600 / 100 / 512 -> **+-26 deg** max (byte1 = 0x60 -> 6.5);
   roll sp = (decoded/2) * 2600 / 100 / 512 with opposite sign -> **+-13 deg**
   (byte4 = 0xA0 -> -3.25); yaw rate sp = decoded * 0.3125 -> **+-160 deg/s**
   (byte2 = 0x90 -> 20).
3. **Attitude estimate** (`f_4988`, `f_470c`, `f_4e7c`): quaternion filter
   (gyro raw * 0.00106526 = 2000 dps/32768 in rad/s; accel vector normalised;
   0.5 factors). IMU is the MPU6050-style 14-byte burst on I2C0.
4. **Angle loop** `f_2ee2` PIDs @ `0x20000860` (pitch) and `0x20000898` (roll):
   err = setpoint - angle, **Kp = 5, Ki = 0, Kd = 0** -> rate setpoint (deg/s).
5. **Rate loop** PIDs @ `0x20000908` (pitch) and `0x20000940` (roll):
   err = rate setpoint - gyro rate, **Kp = 2.3, Ki = 0, Kd = 0.1**.
   **Yaw** rate PID @ `0x200007fc`: **Kp = 8, Ki = 25, Kd = 0** (I limit +-15).
   All: dt = 0.004, integral clamp [+44, +48] = +-15. Gyro scale
   `raw * 2000 / 32768`. Generic PID (`f_2ee2`): `I += e*dt` (clamped),
   `D = (e - e_prev)/dt`, `out = Kp*e + Ki*I + Kd*D` -> int16.
6. **Mixer** (`f_40ac`, `0x4426-0x4524`): `X_i = base +/- pitch +/- roll +/- yaw`,
   e.g. pitch stick full deflection: angle sp 26 -> rate sp 130 -> 2.3*130 = **+-299**.
   Pairs: pitch (r0,r1) vs (r2,r3); yaw (r0,r3) vs (r1,r2); roll (r0,r2) vs (r1,r3).
7. **Output filter** (`0x4568-0x463e`): `out_i = prev_i * 0.5 + 0.5 * X_i`
   (first-order low-pass on each motor, s = 0.5), stored to S+50..56 and
   passed to `UpdateMotors` (clamp 0..1000).

## Thrust (partial)
- `base = min(880, S[48] + A + B)`: `S[48]` (`0x20000674`) is re-set each tick
  in state 2 from `[sp+0x2f8]` (500 after takeoff); `B` (`0x200000aa`) decays
  by 1/tick (a boost that was 0 in these runs); `A` (`0x200000a8`) is the
  output of a vertical-speed/altitude-hold PID (`0x465a-0x46aa`, gains in a
  struct at `[sp+0x18c]`: Kp `+20`, Kd `+28`, integral term `[r4+84..88]`),
  fed by an accelerometer-integrated vertical velocity
  (`v += a * dt * 9.8`, `0x4104-0x4126`).
- Throttle byte (b3, decoded > +200 / < -199 / deadband) moves `A`:
  b3 = 0xFF: `A` climbs ~ +2.6 per tick; b3 = 0x00: `A` falls; after
  ~400+ ticks at 0 the state drops to 0 (disarm).
- **Emulator caveat**: my fake IMU has a constant vertical-accel bias, so `A`
  winds up (1417 and rising) and the base stays clamped at 880. On a real
  drone `A` should settle in the 0..380 range (500 + A <= 880).
- Neutral hover output 880 (88 % duty) is therefore the clamp, not a
  measured hover point.

## Open after update 2
1. Where the battery scale `[r5+0x74]` (100..180) is applied (not in `f_40ac`
   math trace so far: check the scale consumer).
2. What sets B; what `[sp+0x2f8]` is; the altitude PID's gains and target.
3. Unexplained: emulated roll stick at raw 64 gave +-1000 outputs (expected
   +-150): probably a flip/large-stick branch — check code near `0x1414-0x1440`
   and the roll path in `f_3c6e`.
4. Quaternion filter gains (Madgwick/Mahony) and whether pitch/roll axes map
   to the sensor axes as the mixer assumes.
5. Motor-check pulse semantics.

---
# Update 3 — battery scale, altitude hold and the thrust target

## Sensors (I2C0, captured in the emulator)
- **MPU6050 at 0x69**: 14-byte burst from register 0x3B every tick (accel, temp, gyro).
- **SPL06 barometer at 0x76**: every 5 ticks (20 ms) alternates: read 0x00.. (pressure),
  write MEAS_CFG 0x08 = 0x02 (start temperature), then read 0x03.. (temperature),
  write 0x08 = 0x01 (start pressure). Address bits are in the I2C_CON word
  (`CON = addr<<17 | ...`: 0xd2078d -> 0x69, 0xec078d -> 0x76).
- Altitude input `Z_raw` (`[sp+0x1b8]`, float) reads **1122.57 on your drone** (about
  what an absolute pressure altitude would be at your elevation) and ~1908 in the emulator snapshot.

## Battery scale (100..180): dead data
`f_21c8` computes the scale (100 <= 1989, 120, 140, 160, 180 > 2164; verified in
the emulator with a live ADC stub: value 1627->100, 2015->120, 2105->140, 2195->180) and stores it
at `0x2000073c` (`[r5+0x74]`). A sentinel test (write 0x1234 there, trace every
read in the whole RAM for one tick) shows it is read **only by the parameter-copy routine
`f_0d98`** and never used afterwards, in states 0, 2, 3 and 4. Pitch-stick response
was identical at scales 100 and 180. **Battery compensation does not change motor output.**
Only the low flag (`[0x2000001e]`, LED) and the land/refuse latch (`[0x2000001d]`) act.

## Altitude hold (state 2), every 5 ticks
```
m    = 0.95 * m + 0.05 * Z_raw                 # [S+68]  (S = 0x20000644), barometer LPF
vz   = (m_prev - m) / (5 * 0.004)              # [S+76]
e    = f200 - m                                # f200 = altitude setpoint [sp+0x200] = 0x200006a0
A    = 300 * e + 400 * I + D                   # PID at 0x4656-0x46a8, I = [S+84]+[S+88]-ish integral
base = min(880, 500 + A + B)                   # 500 = [sp+0x2f8]/S[48]; B = [0x200000aa] never written (dead, always 0)
```
- `A` is written at `0x46a8`; observed one full takeoff: `A` 133, 83, 43, ... then
  it winds up in the emulator because the emulated altitude never responds to thrust.
- **Kp = 300 per metre**: 1 m below the setpoint adds 300 (30 % duty); 1.2 m -> 360.
- Units are metres (takeoff ramps the setpoint 0.002/tick = 0.5 m/s for 600 ticks = 1.2 m).

## Setpoint (`f200`) dynamics
- **Takeoff (state 3):** `f200 += 0.002` per tick until `f200 > f204 + 1.2`
  (`f204` = altitude at takeoff), then state 2. So the drone climbs at 0.5 m/s
  and hovers **1.2 m above where it started**.
- **State 2, throttle byte (decoded = raw*4-512):**
  - decoded > +200: `f200 += (decoded / 400) * 0.004` per tick (up to **+1.27 m/s**);
    dwell counter `[0x20000006]` counts up (max 500).
  - decoded < -199: `f200 += (decoded / 500) * 0.004` (down to **-1.02 m/s**);
    counter `[0x20000008]` up; after ~400+ ticks at the bottom the state drops to 0.
  - deadband: a decaying "release momentum": `f200 += 0.002` per tick while the
    dwell counters `[0x20000006]`/`[0x2000000c]` (decrementing) are non-zero,
    i.e. the setpoint keeps drifting for a while after the stick returns to centre.
- No absolute altitude limits were found for the setpoint yet.

## What this means for testing
- Takeoff: with props on, the controller wants a **1.2 m climb** at 0.5 m/s: thrust
  ramps 500 -> 880 (88 %) as the altitude error builds, and the base is clamped at 880.
- The throttle output depends on the **barometer**: air pressure changes (doors, wind,
  hand over the sensor, prop wash) move `Z_raw` and therefore the thrust.
- On the bench, with one motor and no altitude change, the error only grows,
  so expect the output to ramp up to the 88 % clamp. That matches the earlier
  bench runs (motors spun hard right after takeoff).


---
# Update 4 — CORRECTION: packet order is [pitch][roll][throttle][yaw]

Mixer-term trace (`0x4426` term 1, `0x443a` term 2, `0x4450` term 3) with one byte at a
time offset shows: **byte1 -> term 1 (pitch PID @0x20000908)**, **byte2 -> term 2
(roll PID @0x20000940)**, **byte4 -> term 3 (yaw-rate PID @0x200007fc, Kp 8, Ki 25)**,
byte3 = throttle. Earlier tables in this file (and SESSION4 notes) that call byte2 "yaw"
and byte4 "roll" are wrong. Corrected facts:

- Stick -> setpoint (`f_3c6e` 0x3d00-0x3f04): pitch and **roll** both use
  `decoded * 2600 / 100 / 512` -> **+-26 deg** (roll sign negative); **yaw** rate
  setpoint = `decoded * 80 / 512` -> **+-80 deg/s** (byte4 = 0xA0, decoded +128 -> 20).
- Mixer pairs (X quad): pitch (r0,r1) vs (r2,r3); roll (r0,r3) vs (r1,r2);
  yaw (r0,r2) vs (r1,r3). Full pitch or roll deflection = +-299 (26 deg * 5 * 2.3).
- The "roll anomaly" (+-1000 at raw 64) was the **yaw-rate PID integral winding up**
  (Ki 25, I clamp +-15 -> up to +-375, plus Kp 8 * 40 dps) because the emulated gyro
  never responds; it is not a flip mode.
- Verified on hardware (read-only SWD): sending pitch=10, roll=20, throttle=30,
  yaw=40 in bytes 1..4 decodes to cells 0x3E=-472, 0x40=-432, 0x3A=-392, 0x3C=-352.
- ESP32 firmware now sends `[0x66][pitch][roll][throttle][yaw][buttons][xor][0x99]`;
  commands: `p` pitch, `r` roll, `t` throttle, `y` yaw.

---
# Update 5 — attitude filter observations, altitude ceiling

## IMU axis and rate mapping (emulator, `re_tools/exp26_attitude.py`)
Constant raw gyro of 1000 counts on one axis (MPU6050 16.4 LSB per deg/s -> 61 deg/s):
| sensor axis | rate fed to the rate PID |
|---|---|
| gyro X | **roll rate, +61** |
| gyro Y | **pitch rate, -61** |
| gyro Z | **yaw rate, -61** |
Rates are used directly (`raw * 2000/32768` in deg/s) — exact, no cross-coupling.

## Angle estimate (quaternion filter `f_4988` + Euler conversion)
- Accelerometer correction is **slow**: with a 10 deg static tilt the estimate moves
  about 2 deg/s at first and reaches only ~3 deg after 2 s, i.e. a time constant of
  the order of 5 s (gain ~0.2 per second). Gyro integration dominates short term.
- A constant gyro offset is partly learned as bias (integral feedback), so a step
  of raw rate integrates to less than `rate * t` after the first few ticks.
- Not understood: under a pure yaw-rate input the emulator's *pitch* angle output
  drifts (about 29 deg after 0.2 s at 61 deg/s) and pure gyro-Y shows roll coupling;
  this may be an emulation artefact (fixed level accel while the body "rotates"),
  a quaternion-to-Euler quirk, or an axis remap. Angles come from the PID call
  arguments (first two `fsub` at `0x2eee`).
- Gains of the correction terms were not extracted; Kp/Ki structure of the filter is open.

## Altitude ceiling: none
State-2 climb command (byte 3 = 0xFF) for 4000 ticks (16 s): `f200` rises linearly at
1.28 m/s (21.7 m above `f204`), no clamp, no state change (`exp27_altitude_limit.py`).
The only limit on real thrust is the base clamp of 880. Descent ends in disarm
after ~1.6 s at the bottom (see above).

## Status of the open list
1. Battery scale: dead data (done). 2. Thrust target: altitude setpoint (done).
3. Roll anomaly: was yaw-PID windup + wrong byte labels (done). 4. Motor-check pins:
PA2/PA3/PA28/PA29 (done, HARDWARE_PINS_VERIFIED.md). 5. Attitude filter internals:
partial. 6. Button bits 0x08/0x10/0x20/0x40: still unknown (no state effect).

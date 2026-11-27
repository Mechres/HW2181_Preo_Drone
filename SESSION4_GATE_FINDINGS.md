# Session 4 — flight-loop gate found (2026-09-29)

Supersedes the "sustained writes / hysteresis" hypothesis in
`SESSION3_FULLCHAIN_TEST.md`. That hypothesis is **wrong**: throttle was
never reaching `UpdateMotors` because of a hard-coded bypass, not because
of signal-acquisition timing.

All addresses are from `fw_full.bin` (thumb, base 0). Live frame: the
flight-loop function (starts `0xe0a`) runs with `sp = 0x200004a0`, stable
across ticks.

## Results of the earlier throttle test (Session 3 follow-up)

`trace_updatemotors.py 15 30` + `continuous_stick_write.py 120 8`: all 30
hits at `0x178a` read `r0..r3 = 0`. ~833 Hz sustained writes did nothing.

## Why: the no-input bypass

At `0x1242-0x1248` the code does `r3=0; r2=r3; r1=r3; r0=r3; b 0x178a`, so
`UpdateMotors` is called with **literal zeros**, not the stack buffer at
`sp+0x1c0+22..28`. This is the default path. The full flow
(`0x124a` onward -> state machine -> stick copy) is reached from `0x10ec`,
which is taken by the conditional at `0xfee` only when all of:

| Check | Address | Needed | Natural value |
|---|---|---|---|
| halfword `sp+0x1d4` = `0x20000674` | `0xfda` | nonzero | 0 |
| halfword `0x20000066` | `0xfe2` | 0 | 0 |
| halfword `0x20000064` | `0xfea` | 0 | countdown 300 -> 1, never 0 (min seen = 1) |

`0x20000064` is a fast countdown (about 1 tick per loop tick; 300 ticks
per cycle, reloads at 1). Presumably the real radio path clears it on
packet reception. Nothing else was needed to make SWD clear it: just
hold it at 0.

## Flight-loop state machine

Byte `0x20000686` (`sp+0x1e6`), switch via helper `0x62a6`, jump table at
`0x13a6` (count 5, default = `0x166a`):

| State | Target | Behaviour |
|---|---|---|
| 0 | `0x13ae` | zero the four stick slots |
| 1 | `0x13d8` | set slots to 150 |
| 2 | `0x1414` | copy globals `0x2000003A/3C/3E/40` into the slots (see Session 3 note on `0x1422`) |
| 3 | `0x1598` | float threshold check; sets state 2 at `0x15d8` if it passes |
| 4 | `0x15e0` | not read yet |

The switch itself is only entered when slot `[+20]` > 150 (`0x1398`).
State 2 also hits `0x166a`: every 20 ticks (counter byte at
`0x20000068`) it calls `UpdateMotors(0,0,0,0)` at `0x168a`, then re-runs
init helpers. **That is a failsafe/re-init path that will interrupt a held
throttle roughly every 20 ticks** — see "open" below.

## Live verification (read-only, then neutral-stick pokes)

- State byte can be poked over SWD (`mwb 0x20000686 2`) and holds.
- Holding `0x20000674 = 200` and state = 2 alone: 0 hits on the copy block
  (g64 still non-zero).
- `gate_probe.py`: breakpoints on the three compares show
  `[+20]` = 200 when held, g66 = 0 always, g64 min = 1 over 266 hits.
- Holding all three (`0x20000674 = 200`, `0x20000064 = 0`, state = 2),
  sticks neutral, 10 s sweep: **copy block `0x1414` hit 312 times,
  failsafe `0x168a` 14 times**. User confirmed it "works" (observed
  behaviour not recorded here).

## Throttle test with gates held (`gated_stick_write.py 120 5`, props off)

Sticks written: pitch/roll/yaw = 0 (raw 100), throttle = 80 (raw 120).
Trace of `UpdateMotors` args (`r0..r3`, 180 hits over ~8 s):

- Args are no longer all zero: 111 of 180 hits nonzero, max 1019, min
  nonzero 100.
- They are **not** the values written. They **ramp up together** from
  ~0x64 (100) to ~0x3e7 (~1000) over about 1-2 s, with per-channel spread
  (PID/mixer-like noise), then drop back to 0 (failsafe at `0x168a` /
  script release). Ramp looks like the firmware's own slew/launch logic
  driven by state 2, not proportional to the throttle written.
- **Safety implication:** with the gates held and state 2, output heads
  toward ~1000 (probably near full scale) even with a low throttle
  written. Do not assume the throttle global controls output level until
  the scale of `UpdateMotors` args and the ramp source are understood.
  User was watching; what the motors did is not recorded here.
- Script exit value for throttle is `scale(0)` = -400; that explains the
  -400 seen at `0x2000003E` after earlier runs (it is not a firmware idle
  value).

## Other things noticed
- `sweep_flightloop.py` breakpoints add latency; expect fewer poke cycles
  than a pure write loop (~150/s vs ~830/s).

## Tools added (`swd_tools/`)

- `sweep_flightloop.py [s]` — read-only bp sweep, counts hits at
  `0x1414 / 0x1662 / 0x168a / 0x178a`, dumps stack slots and state.
- `state_poke_test.py [state] [s]` — write state byte, read back.
- `gate_poke_test.py [sig] [state] [s]` — hold the three gate cells; no
  stick writes.
- `gate_probe.py [s]` — read-only histogram of the three gate compares.
- `gated_stick_write.py <throttle_raw> <s> [state]` — holds the gates and
  writes the sticks; releases (throttle -400, state 0, sig 0) on exit.

## Open

1. Does a throttle value written to `0x2000003E` reach `UpdateMotors`
   `r1`, and for how long between failsafe calls at `0x168a`?
2. Defeat or avoid the 20-tick state-2 failsafe (hold state at 3? state 1?
   patch `0x167e`? re-write state each tick?).
3. Rate/latency budget for an ESP32 SWD master to hold all cells.
4. Still no motor-spin verified in this file; update after the throttle test.

## Result: motors work (user report, same day)

With the three gate cells held + state 2 + sticks written via SWD
(`gated_stick_write.py`), **all four motors spin, and stop when the script
releases.** SWD stick injection is proven.

## Outside-analysis cross-check (Gemini report, verified against firmware)

Verified in `fw_full.bin`:
- `0x1d46` is a real 8-byte serial parser: byte0 == `0x66`, byte6 ==
  XOR(byte1..byte5), byte7 == `0x99`. Data buffer `0x2000009c`.
  On success: `[0x20000094] = 1` (new-packet flag) and
  `[0x200000eb] = 2` (link mode "UART"). It returns early if
  `[0x200000eb] == 1` (RF-paired).
- Bytes are read from EUART0 (`0x40007020`, base `0x40007000`).

**Wrong / unverified in that report:**
- Pins. Datasheet: EUART0 is on **PB4 (pin 28, E0RX0/E0IO0)** and PB5
  (pin 29, E0TX0). PB0/PB1 (pins 24/25) are UART1 / T16N3, not EUART0.
  Older repo notes calling PB0/PB1 "UART debug" are also unverified.
- Baud 19200 for EUART0 and the axis order/center (0x80) inside the
  packet were not checked; the EUART0 init (near `0x3fe4`) still needs
  reading.
- `0x20000130` watchdog and `0x2582` decoder gate not verified.
- Our gate (`0x20000064` countdown, `0x20000674`) is not in that report.

**Open:** trace which MCU pad the camera connector's signal pin reaches
(expect PB4, pin 28); read EUART0 init for baud; test UART packets from
an ESP32 with no SWD writes.

## EUART0 verified (2026-09-29)

- **Wiring confirmed by user:** MCU pin 28 (PB4 = E0RX0) -> 1k resistor ->
  camera connector signal pin. Connector has 3 pins (presumably VCC, GND,
  signal); no TX pin is used.
- **Init** (`0x3bf4`): sets PB4 function to EUART0 RX (`0x40000480+0x24`
  bits 19:16 <- 1), `EUART_CON0=0x00060006`, `EUART_CON1=0x300`
  (BCS=011), `EUART_BRR` low bits = 0x26 (38). Teardown at `0x3c44`.
- **Baud (datasheet formula, BCS=011):** Fpclk / ((BRR+1)*64)
  = Fpclk / 2496. With Fpclk = 48 MHz this is 19230 baud (0.16% from
  19200). Fpclk was not measured; parity/stop bits (CON0) not decoded
  beyond "matches 8N1 assumption".
- **Receive path:** RX byte parser `0x1d46` (see above) -> packet decoder
  `0x3c6e`, which consumes `[0x20000094]` (new-packet flag) and works on
  buffer `0x2000009c` (byte 5 = buttons). It loads `0x20000064/66` with
  520 when button bit 7 is set (meaning of that button not determined);
  the gate cell `0x20000064` is therefore driven by this decoder.
- **Not yet tested:** whether real packets over this wire clear the gate,
  set state, and what arm sequence is needed.

## UART link tested on the bench (2026-09-29, later)

Setup: ESP32-C3 (`esp32_uart_ctrl/`, /dev/ttyACM1) GPIO4 -> drone pin 28 path
(camera connector signal), common GND, camera module unplugged. Props off.
`swd_tools/uart_watch.py` (read-only) and `uart_flight_test.py` used.

**Verified:**
- Packets are received: `[0xeb]=2` (UART link mode), RX buffer
  `0x2000009c` holds exactly the bytes sent, checksum accepted.
- Byte order (decoder `0x3c6e`): b1 throttle -> `0x2000003E`,
  b2 yaw -> `0x20000040`, b3 pitch -> `0x2000003A`, b4 roll -> `0x2000003C`,
  b5 buttons.
- **Scaling is raw*4 - 512** (0x80 -> 0, throttle 0 -> -512, 200 -> 288),
  not raw*4 - 400. (The -400 seen earlier was the SWD script's exit value.)
- Buttons bit 0 (`b5 & 1`) = one-key takeoff: sets flight state
  `0x20000686` = 3 and `0x20000674` = 500 (and idle PWM 151, `[r4+0x30]`).
  Bit 7 loads `0x20000064/66` with 520. Bit 2 handled separately (unknown).
- The Gemini "throttle low / high / low" stick gesture did NOT change the
  state on this board (state stayed 0).

**`0x20000064` is the gyro/accel calibration counter, not a link timer.**
Function `0x38f2`: counts 300 samples down, reloads to 300 when the sample
check fails (motion or the derived value fails a limit), only stays at 0
when calibration succeeds. Live accel sums (cells `0x68/6a/6c`): X=254,
Y=-3631, Z=1965 (|g| ~ 4143, so IMU works) => drone on the bench is tilted
~60 deg, so calibration never completes and the flight loop stays on the
zero-args path (`0x1242`). This is why no motors moved with UART alone.

**With SWD holding only `0x20000064 = 0`:** takeoff bit -> state 3 (held
while the button was set), then state fell back to 0 and `0x20000674` to 0
within ~0.3 s of releasing the button; throttle 60 (-272) never reached the
motors. State 3 -> 2 (`0x1598`) uses a float compare (`[sp+0x200]`
accumulating +0.002 per tick vs `[sp+0x204]` +/- 1.2, live values both
~1122.57) whose meaning is not decoded; sites at `0x1520-0x1552` and
`0x15d8-0x1660` also write state 0 from stick/IMU conditions (probably
low-throttle disarm and tilt checks — unconfirmed).

**Conclusion so far:** the UART route is real and works up to state 3.
Full stand-alone control needs (a) calibration to pass (drone level/still)
and (b) the state 3 -> 2 conditions understood. With the drone tilted on
the bench, SWD state-forcing (gated_stick_write.py) remains the only
proven way to spin motors.

Tools added: `uart_watch.py` (read-only), `uart_flight_test.py`.

## Level-drone UART test: resets at motor start (power dip)

Drone propped roughly level; calibration passes by itself (`g64` -> 0,
accel X/Y/Z = 2/172/4022). UART test (takeoff bit, then throttle 60), no SWD
writes, props off. Result: **the MCU resets whenever the motors are commanded
to start** — at the takeoff bit (state 3, idle PWM) and again when throttle
60 arrives. SWD reads return 0xff garbage for one sample, `g64` restarts at
~300, state drops to 0. Motors spin only for a brief moment.

Reset cause (`SCU_PWRC` at `0x40000008`; flags cleared via `SCU_PROT`
unlock key `0x55aa6996` at `0x40000000`, `mww 0x40000008 0`, relock with 0):
before test 0x20 (MRSTF stuck), after the reset `0x25` = PORF + PORRSTF +
MRSTF. **No BORF, WDTRSTF or SOFT_RSTF** => a power-on-reset-level supply
dip, not the firmware, watchdog, or brown-out detector. Bench supply: 4.2 V,
2 A limit, 0.10 A idle draw. Earlier SWD-forced runs (gradual ramp from
~100) did not reset; the UART takeoff path starts the motors more abruptly.

Fix to try: bulk capacitor (e.g. 470-1000 uF low-ESR) across the supply pads
at the board, short/thick supply leads, higher current limit; look at whether
the PSU drops into CC at motor start.

### Correction / control tests (same day)

The line above saying earlier SWD-forced runs "did not reset" was **wrong**.
Controls, each starting from `SCU_PWRC` cleared (reads 0x20, MRSTF sticks):
- Idle 6 s, no motors: stays 0x20 (no reset).
- SWD-forced motor run (`gated_stick_write.py 120 5`): ends 0x25
  (PORF+PORRSTF) => it also resets; the write loop re-poked the cells so the
  resets were invisible. The 69 zero-arg hits and the "failsafe" hits seen
  earlier in `UpdateMotors` traces may have been resets too.
- UART takeoff with hard-fault vector catch enabled: no fault halt, PWRC 0x25.
- Firmware has no AIRCR/SYSRESETREQ, WDT, or SCU literals for a self-reset.

So every run that drives the motors causes a POR-type reset; nothing else
does. Cause is electrical (supply dip and/or motor EMI/ground bounce),
not the UART path or the flight code. Not yet distinguished: supply sag vs
ground bounce; fix candidates are the same (bulk capacitor, short thick
leads, higher current limit, LiPo).

### Capacitor test (same day) — resets NOT fixed

- Run 1 after adding the capacitor: no resets (PWRC stayed 0x20), state held
  at 3. **But the drone was tilted ~15 deg (Y=-1075), so calibration kept
  failing and the flight loop stayed on the zero-args path — the motors were
  never commanded, so this run proves nothing.** Earlier note "capacitor
  fixed it" was wrong.
- Run 2 with the drone level (`level_check.py`: X=-148 Y=-105 Z=4025,
  CALIBRATED): resets came back at the takeoff bit (t=1.2 s) and at
  throttle 60 (t=3.6 s), PWRC = 0x25 again. So with this capacitor, motors
  still cause a POR-level reset.
- Note: PWRC shows the *last* reset's cause, it does not accumulate (it read
  0x128 = CFG_RST+BORF+MRSTF at the start of run 2, i.e. a BOR-type reset
  happened while the drone was being handled between runs, then 0x25 after
  the motor-start reset).
- Next: isolate supply vs ground/EMI — try one motor connected only, a
  charged 1S LiPo, or a scope/min-hold meter on the MCU VDD.

### One-motor test: UART-only path works, no reset

Three motors disconnected, drone level and calibrated, capacitor in place,
no SWD writes (read-only watch), PWRC cleared to 0x20 first. Sequence:
takeoff bit (b=1) for 1.5 s, then throttle byte 60 for 3 s, then 0.
- **No reset**: PWRC stayed 0x20, `g64` stayed 0 (calibrated) the whole run.
- Takeoff bit -> state 3 (`0x20000686`), `0x20000674` = 500.
- **Throttle byte 60 (-272) at t=3.6 s -> state 2** (flying), stayed 2 even
  after throttle returned to byte 0 (-512) and after `x`/neutral packets
  (state was still 2 at t=9.3 s).
So resets are supply-limited (4 motors starting together exceeds what the
bench supply + cap can hold); with one motor the whole chain works from UART
alone: level+calibrated -> takeoff bit -> raise throttle -> state 2.
Open: how the state is left (state 2 persisted with throttle at minimum);
what the one motor did (user to report); a LiPo or bigger supply for 4 motors.

## State 2 exit and UART control commands (verified, one motor, props off)

The "all sticks minimum" idea (from the `0x1524` slot checks) was tested and
**falsified**: all four decoded sticks at -512 for 3 s left the state at 2.
Those slots are processed motor outputs, not raw sticks.

Button bits (byte 5 of the UART packet), tested by pulsing each from state 2:
| Bit | Effect | Evidence |
|---|---|---|
| 0x01 | takeoff: state 0 -> 3 (then throttle above minimum -> 2) | state trace |
| 0x02 | **landing**: state 2 -> 4 within 0.3 s, then 4 -> 0 by itself after ~6 s | trace: (0.3 s, 4), (6.0 s, 0) |
| 0x04 | **emergency stop**: state 2 -> 0 within 0.3 s | trace: (0.3 s, 0) |
| 0x08, 0x10, 0x20, 0x40 | no state change (function unknown; probably flips/speed/LEDs) | state stayed 2 |
| 0x80 | loads `0x20000064/66` with 520 (calibration/lock timer); not pulsed in flight | code `0x3d2a` |

The decoder acts on a *change* of `b5 & 4` (`[0x20000096]` vs `[0x20000097]`),
so buttons must be pulsed, not held. ESP32 firmware now does this: `x` =
emergency stop (bit 0x04 pulsed 300 ms, throttle 0, sticks centred), `l` =
land (0x02), `k` = takeoff (0x01, 1.5 s). Verified end to end from the
console: `k` -> 3, `t 60` -> 2, `x` -> 0, `k`/`t 60` -> 2, `l` -> 4 -> 0.
Takeoff also needs: drone level/still (calibration), supply that can start
the motors without a reset (four motors still unproven).

## CORRECTION (stage 2): packet byte order
Byte order is `[pitch][yaw][throttle][roll]`, not throttle-first; the tests
above that call byte 1 "throttle" were really driving pitch (byte 1 = 0 is
full pitch stick). See STAGE2_FLIGHT_LOOP_RE.md. Takeoff/landing/e-stop button
bits and the signal-loss results are unaffected.

## CORRECTION 2 (stage 2): full packet order is [pitch][roll][throttle][yaw]
Bytes 2 and 4 were mislabelled in the earlier correction: byte2 = roll, byte4 = yaw
(see STAGE2_FLIGHT_LOOP_RE.md Update 4).

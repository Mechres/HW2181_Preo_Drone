# Bench flight tests (one motor, NO propellers) — 2026-09-29

Setup: drone calibrated (level, still), bench supply ~4.2 V / 2 A, ONE motor connected, ESP32-C3 sending the
corrected packet `[pitch][roll][throttle][yaw][buttons]` (neutral 0x80) over EUART0, status telemetry from PA9
(inverted build). All runs: no reset (`SCU_PWRC` unchanged), no unexpected state change.
Scripts: `swd_tools/flight_test_takeoff.py`, `swd_tools/flight_test_scenarios.py <estop|sigloss|throttle|pitch|roll|yaw>`.
Logged from RAM at ~5 Hz: state, `f200-f204` (altitude setpoint above takeoff reference), `A` (altitude PID output),
`outs` = the four UpdateMotors arguments (0x20000676..7c).

## Results
| Test | Result |
|---|---|
| Takeoff (neutral sticks) | state 3 immediately; setpoint +0.5 m/s; **state 2 at 2.47 s** (model: 2.4 s); thrust base ramps 500 -> ~860-880 |
| Hover | mean output **~860-880** (clamp 880); `A = 300 x error` exactly (no integral term); per-motor spread +-100 from pitch/roll corrections on the bench |
| Button landing (0x02) from 1.2 m | state 4, setpoint ramps down 0.5 m/s, thrust fades ~720 -> 0 over **~4.7 s**, then state 0 |
| Button landing from 3 m (after throttle test) | 8.6 s: thrust holds at the 880 clamp until error < ~1.3 m, then fades |
| Emergency stop (0x04) at hover | **state 0 and all outputs 0 within 0.21 s** |
| Signal loss at hover (`z`) | after **3.2 s**: link 0, state 4, and thrust collapses **immediately** (mean 879 -> 75 in one sample, 0 by ~4.5 s). Not a glide. |
| Throttle byte 255 | setpoint climbs ~+1.3 m/s; `A` jumps (feed-forward while the stick is held), thrust stays at the 880 clamp on the bench |
| Throttle byte 0 (1.2 s) | setpoint falls ~-1.0 m/s; no disarm in 1.2 s (disarm needs ~1.6 s at the bottom) |
| Pitch 255 / 0 | (r0,r1) vs (r2,r3) differential about +-280 (predicted +-299), e.g. `[705,565,1151,1112]` |
| Roll 255 / 0 | (r0,r3) vs (r1,r2), e.g. `[700,1148,1149,522]` — confirms byte 2 = roll |
| Yaw 255 / 0 | (r0,r2) vs (r1,r3) with **two outputs going negative (motors off)** and the other two saturating (`[1191,-827,1119,-897]`); the yaw integral stays wound after centring because the bench gyro never sees rotation |

## What these tell us (and cautions for real flight)
- The state machine, timing, stop paths and mixer all behave as decoded from the firmware.
- **Signal loss = fast thrust collapse**: a drone in the air will drop about 3.2 s after the ESP32 goes silent. Keep
  the link robust; consider landing (0x02) *before* any planned quiet period.
- On a real drone the hover point is set by the barometer error, not the 880 clamp seen here; expect the
  altitude loop to settle at a much lower base once the drone actually lifts to +1.2 m.
- **Yaw at full deflection can switch two motors off at hover thrust**; limit yaw commands in the first real flights.
- The mean thrust is capped at 880 (88 %): plan the battery/prop accordingly.
- Not yet tested: physical motor response (needs the user's observation), real altitude change, propellers,
  four-motor supply behaviour (bench supply resets with four motors; a LiPo is needed).

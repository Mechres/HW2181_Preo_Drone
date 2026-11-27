# Moving the electronics to a mini frame — mapping and checklist (2026-09-29)

## Output channel -> motor pin (from firmware + live pin functions)
`UpdateMotors(r0,r1,r2,r3)` writes PWM compare registers (value - 1):
| Output | PWM register | Pin (QFN48) | Live pin function |
|---|---|---|---|
| r0 | T16N3 CCP0 `0x40002c30` | **PB0 (pin 24)** | FUN3 = T16N3_0 |
| r1 | T16N3 CCP1 `0x40002c38` | **PB1 (pin 25)** | FUN3 = T16N3_1 |
| r2 | T16N0 CCP0 `0x40002030` | **PB2 (pin 26)** | FUN1 = T16N0_0 |
| r3 | T16N0 CCP1 `0x40002038` | **PB3 (pin 27)** | FUN1 = T16N0_1 |
(Verified: timer register writes in the emulator match the output args; pin functions read from the running drone.
Which MOSFET/pad each pin drives on the stock PCB was not traced.)

## Mixer roles (hardware runs, full stick byte = 255 pushes these outputs UP / DOWN)
| Output | pitch 255 | roll 255 | yaw 255 |
|---|---|---|---|
| r0 | down | down | up |
| r1 | down | up | down |
| r2 | up | up | up |
| r3 | up | down | down |
=> r0 and r2 are **diagonal opposites** and must spin the **same** direction; r1 and r3 are the other diagonal and spin
the **opposite** direction. r0+r1 are on one pitch side, r0+r3 on one roll side. Which side is "front" depends on how the
board (its IMU) is mounted; keep the same board orientation relative to the motors as on the old frame.

## Before dismantling the old frame
1. Label each motor's wire pair with its corner (front-left etc.) and note the board's front direction and the MPU6050's
   orientation (pin-1 dot). Photograph the wiring. Note each motor's rotation (CW/CCW; prop type).
2. Keep the project backup (`HW2181_project_backup_2026-09-29.tar.gz`).

## Mini-frame build
- Keep the **same layout**: each motor in the same corner relative to the board as before, same rotation directions.
- Flash the **normal-polarity** status build if PA9 goes straight to your receiver:
  `python3 patches/build_status_patch.py --direct` then `python3 swd_tools/iap_program_page.py 8 fw_patched_status_tx.bin`.
  (The inverted build is only for the stock LED pad.)
- Keep SWD (PA0/PA1) + reset pads reachable. Don't `reset run` mid-test (I2C hang; `swd_tools/i2c_recover.py`).
- Any custom board: pull **PA2, PA3, PA28, PA29 to ground** (~10 k) or the drone disarms ~0.4 s into flight.
- Shield the **barometer** (SPL06 @0x76) from prop wash/wind with foam; the altitude loop lives on it.
- IMU must be **level and still** for ~1.2 s after power-up for calibration (telemetry flag bit 2 = calibrated).
- Supply: use a LiPo (a bench supply at 2 A resets the MCU with four motors). Land by ~3.5 V; the firmware only lands at
  ~3.07 V.
- Verify the corner mapping **props off** on the finished frame: run state 2, tilt the frame by hand and confirm the
  outputs on the low side rise (I can script this).

## First flights (props on)
- Start with a tether or very short hops; keep the emergency stop (`x`) at hand.
- **Signal loss = fast thrust collapse after 3.2 s**; land (`l`) before any planned quiet period.
- Limit yaw commands early: full yaw can switch two motors off at hover thrust.
- Takeoff climbs by itself to +1.2 m; throttle is a climb/descend rate stick; holding it at the bottom ~1.6 s disarms.

## Powering the ESP32 from the drone battery (USB back-feed hazard)
- **Never plug USB into the ESP32 while it is also fed from the drone battery** unless a diode isolates them. Most ESP32-C3
  Super Mini boards tie the 5V pin directly to USB VBUS, so USB 5 V would be connected straight onto the battery rail /
  drone supply. Check yours with a continuity test (USB VBUS pad to the 5V pin, unpowered).
- Rule 1: program/log over USB only with the **battery disconnected**; in flight use Wi-Fi only (see `esp32_uart_ctrl/WIFI_CONTROL.md`).
- Rule 2 (insurance): feed the ESP32 through a **Schottky diode** (>= 1 A, e.g. SS14/1N5819) from the supply into the 5V
  pin, so USB can never push current back into the supply, plus 100-470 uF low-ESR at the ESP32 supply.
- Rule 3: the 5V pin feeds a 3.3 V LDO that needs ~3.5 V in. Straight from a 1S LiPo through a diode the ESP32 can brown out
  under Wi-Fi peaks (~350 mA) at battery ~3.8 V, before the drone lands (3.07 V). A small **boost to 5 V** (then the Schottky)
  keeps the ESP32 alive down to ~3.0 V.
- Keep a common ground with the drone. Expect supply dips from the motors; give the ESP32 its own capacitor.

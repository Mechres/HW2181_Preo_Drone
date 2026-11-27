# HW2181 pins as actually configured by the firmware (verified 2026-09-29)

Source: live GPIO registers read over SWD (`0x40000400` block: PADIR `+0x14`,
PAFUNC0..3 `+0x24..30`, PBDIR `+0x94`, PBFUNC0/1 `+0xA4/A8`) matched against the
datasheet pin-mux table, plus firmware code. **This corrects `HW2181_PINOUT.md`
(which was unverified and wrong in several places).**

| Pins (QFN48) | Live function | Notes |
|---|---|---|
| PB0, PB1 (24, 25) | T16N3_0 / T16N3_1 (PWM) | two motors |
| PB2, PB3 (26, 27) | T16N0_0 / T16N0_1 (PWM) | two motors |
| PB4 (28) | E0RX0 = **EUART0 RX** | the UART control input (camera connector signal) |
| PA18, PA19 (12, 13) | SCL0 / SDA0 (I2C0) | MPU6050 @0x69 + SPL06 baro @0x76. **Not LEDs** |
| PA12, PA13, PA15 (+PA14 GPIO) | SPI0 MISO/MOSI/SCK/CSN | internal link to the RF core |
| **PA9 (48)** | GPIO output | **the LED** (`0x1fec`: bit 9 of port A via BSR/BCR/BRR; on = `0x2062` driving it) |
| PA2, PA3, PA28, PA29 (41, 42, 20, 21) | GPIO inputs | sampled by the **state-2 motor check** (below) |
| PB13 | input | (buzzer function, not driven) |

## LED pin can become a UART TX
- PA9 alternate function 1 = **TXD1** (UART1), PA8 (pin 47) = **RXD1**.
- The firmware never references UART0/UART1 (no `0x40006000/0x40006400` literals);
  it only uses EUART0 RX. It never transmits anything on any UART, and EUART0 TX
  (PB5 pin 29 / PB7 pin 31) is not enabled either.
- So dropping the LED frees PA9 for UART1 TX with no conflict, but the firmware has
  no code that transmits: telemetry needs a firmware patch (see STAGE2 notes).

## State-2 motor check (`0x1672-0x1738`) — needs the 4 pins LOW
Every 21 ticks in state 2: `UpdateMotors(0,0,0,0)`, then PA2/PA3/PA28/PA29 are
driven high (PADATABSR), switched to inputs (DIRBSR), ~10 us delay, PAPORT read.
For each pin still reading **high** while its motor output > 550, a counter
increments; >4 consecutive => **state 0 (disarm)**.
Emulator test (`re_tools/exp25_motorcheck_pins.py`): any one of the four reading high
disarms at tick 103 (**0.41 s**); all four low stays armed.
On the stock board these pins evidently read low (the drone stays armed). **A custom
tiny-drone board must pull PA2/PA3/PA28/PA29 to GND (e.g. 10 k), or the firmware
patched, or the drone will disarm ~0.4 s into flight.** Pin-to-motor mapping:
PA2 <-> UpdateMotors r3, PA3 <-> r2, PA29 <-> r1, PA28 <-> r0 (slot order 22,24,26,28).

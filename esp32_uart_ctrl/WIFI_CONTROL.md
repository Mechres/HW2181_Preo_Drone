# ESP32 Wi-Fi control (no USB needed in flight)

Built and flashed 2026-09-29. Verified: the phone joined the AP and the page loaded; over the home LAN the token check, telemetry
frames and both failsafe triggers were tested from this PC (see below). Stick responses of the page with the real drone: not yet.

## Use
1. Join Wi-Fi **HW2181-DRONE**, password **`drone2181!`** (change `AP_PASS` in `main/wifi_ctrl.c`; WPA2, one client).
2. Open **http://192.168.4.1/** in the phone/laptop browser.
3. Left pad: throttle (up = climb, centre = hold, down = descend) and yaw. Right pad: pitch and roll. Buttons: TAKEOFF, LAND,
   big red EMERGENCY STOP. The bar shows drone state, battery volts (from the PA9 status packets), link, IMU-calibrated flag.
4. Limits in the page: pitch/roll 60 %, yaw 50 %, throttle 100 %. Invert checkboxes for axis directions: **the physical sign of
   each axis is not verified yet** (do a props-off tilt test on the finished frame before flying).

## Protocol (WebSocket `/ws`, text)
`A,pit,rol,thr,yaw` (0..255, 128 centre, every 50 ms), `K` takeoff, `L` land, `X` emergency stop, `G` resume/clear
the stop latch. Telemetry from the ESP32 every 200 ms: `{"st":state,"v":volts,"lk":link,"fl":flags,"age":ms,"fs":latched}`.

## Failsafe (main.c watchdog, `WIFI_TIMEOUT_MS = 400`)
If control messages stop for 400 ms, or the WebSocket disconnects, and the drone is (or may be) flying (state 2 or 3, or no
telemetry yet), the ESP32 recentres the sticks and pulses **LAND** (0x02) immediately, printing `WIFI LOST -> landing`.
This gives a **controlled 0.5 m/s landing** instead of the drone's own fallback (3.2 s of silence, then a fast thrust collapse).
Not covered: the ESP32 itself crashing or losing power (then the drone's 3.2 s fallback applies).

## Stop latch (added 2026-10-08)
Any stop path (`x` / `X`, bare Enter or space, and the watchdog above) **latches** the control path: `ctrl_set_axes()` and
`ctrl_takeoff()` are refused until a resume. `ctrl_land()` is always allowed. Resume with `c` on the USB console, the **RESUME**
button in the page, or `G` over the WebSocket. Telemetry carries `"fs":1` while latched; the page greys out the pads and
disables TAKEOFF until resumed, and switches to a `P` watchdog keepalive so a deliberate stop does not also trigger a landing.

Why it is there: without the latch, `EMERGENCY STOP` was overwritten ~50 ms later by the page's next `A,...` frame, and a client
that reconnected after a link drop re-applied the stick position it was still holding when the link dropped — a full-throttle
command re-appearing right after the failsafe had landed the drone. The page also zeroes `axes` on both `onopen` and `onclose`.

## USB console still works (`x l k t p r y z g v w q d s`), last writer wins. `x`/Enter/space latches, `c` resumes.

## Credentials
`main/wifi_secrets.h` is **gitignored** and holds the real home Wi-Fi password and the LAN token. Copy
`main/wifi_secrets.h.example` to recreate it — the build fails without it. Both values end up inside the compiled image,
so treat `build/hw2181_uart_ctrl.bin` as secret too. The soft-AP password is the `AP_PASS` #define in `main/wifi_ctrl.c`
and is also in the image. **Change both before flying anywhere public** — as shipped the AP password is a documented default
and `/api/tlm` needs no token.

## Home-network mode (station + AP at the same time)
The ESP32 also joins the home Wi-Fi (credentials in `main/wifi_secrets.h`, private) and serves the same page/API there, so it can be
tested from a PC: `http://<ip>/#<token>` (token in `wifi_secrets.h`). It registers the hostname `hw2181-drone` (DHCP).
- Works with WPA2/WPA3 transition routers (PMF capable + `sae_pwe_h2e = BOTH`; WPA3-SAE negotiated at -54 dBm).
- **Home clients must authenticate**: the first WebSocket message must be `T,<token>`; the ESP32's server completes the WS handshake
  before handler code runs, so authentication is per frame. Frames from any other socket are dropped and the socket is closed.
  AP-side clients (192.168.4.x, already behind the WPA2 password) need no token. One controlling client at a time (a new authorized
  one replaces the old).
- `GET /api/tlm` (read-only JSON: state, volts, link, flags, age, ws, sta ip, AP clients, fs) needs no token.
- **Safety policy for joining the home network:** the ESP32 only tries when no phone is on its AP, no WebSocket client is connected and
  the drone is not flying (a scan hops the radio off the AP channel and would disturb the flight link). Do not fly on the home network.
- Console commands: `n` network status, `a` scan, `j` retry join.
- Tool: `tools/drone_ws.py watch|fly` (use `~/.local/share/re_venv/bin/python`); `fly` sends `G` first to clear a latch.

## Tests done over the LAN (this PC -> ESP32, drone not connected)
no-token frame -> closed; wrong token -> closed; correct token -> authorized, 9 telemetry frames in 2 s; 1.5 s control silence ->
`WIFI LOST -> landing` after 0.4 s; abrupt TCP abort -> `WS client gone -> failsafe` + landing command.

**Re-test after the 2026-10-08 latch change** (drone still not connected):
- silence while flying-ish -> message now reads `... LATCHED (press c / RESUME)`, telemetry shows `"fs":1`.
- after that, send `A,128,128,255,128` -> throttle must stay at 128 (refused); `K` -> refused; `L` -> still lands.
- `G` -> telemetry `"fs":0`, then `A,128,128,255,128` -> throttle reaches 255.
- abort + reconnect -> sticks must be 128/128/128/128 until a pad is touched.

## Still open (not fixed, known before first flight)
- **No battery failsafe.** `fl&1` LOW BATTERY is displayed but never acted on; the page allows 100 % throttle rate with no
  altitude ceiling. The drone's own firmware reportedly derates power at low battery, but the ESP32 adds nothing.
- **Browser timers vs. the 400 ms watchdog.** The page's `setInterval(…,50)` is throttled to >= 1 s (or suspended) when the
  phone screen locks or the tab is backgrounded -> automatic LAND. Do not rely on a phone browser as the only flight link.
- **Axis signs unverified** (invert checkboxes exist, but the physical sign per axis is not confirmed). Props-off tilt test first.
- Soft-AP password and `/api/tlm` auth as described under Credentials.

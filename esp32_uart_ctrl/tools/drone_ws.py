#!/usr/bin/env python3
"""LAN client for the ESP32 Wi-Fi control (reads the token from main/wifi_secrets.h).
  drone_ws.py [--host 192.168.10.150] watch [seconds]        print telemetry
  drone_ws.py [--host ...] fly [hover_seconds]               takeoff, hover with neutral sticks at 20 Hz, land  (ONE motor, NO props for now)
Run with ~/.local/share/re_venv/bin/python (has `websockets`). Always sends an emergency stop on Ctrl-C.
The stop LATCHES the control path (ESP32 refuses axes + takeoff until a "G" resume), so `fly` resumes
first; after Ctrl-C a new `fly` run is required before the drone can be armed again."""
import asyncio, json, re, sys, time, websockets, os
HERE = os.path.dirname(os.path.abspath(__file__))
TOK = re.search(r'LAN_TOKEN\s+"([^"]+)"', open(f"{HERE}/../main/wifi_secrets.h").read()).group(1)
args = sys.argv[1:]; host = "192.168.10.150"
if args and args[0] == "--host": host = args[1]; args = args[2:]
async def run():
    async with websockets.connect(f"ws://{host}/ws", open_timeout=5) as w:
        last = {}
        async def rx():
            async for m in w:
                try: last.update(json.loads(m))
                except Exception: pass
        rt = asyncio.create_task(rx()); await w.send("T," + TOK)
        async def neutral(sec, tag=""):
            t = time.time()
            while time.time() - t < sec:
                await w.send("A,128,128,128,128"); await asyncio.sleep(0.05)
                if int((time.time() - t) * 5) != int((time.time() - t - 0.05) * 5): print(f"{tag} {last}", flush=True)
        cmd = args[0] if args else "watch"
        try:
            if cmd == "watch": await neutral(float(args[1]) if len(args) > 1 else 5, "tlm")
            elif cmd == "fly":
                hover = float(args[1]) if len(args) > 1 else 6
                await w.send("G")                      # clear any latch left by a previous stop
                await neutral(1, "pre"); await w.send("K"); print(">>> takeoff")
                t0 = time.time()
                while last.get("st") != 2 and time.time() - t0 < 8: await neutral(0.2, "takeoff")
                await neutral(hover, "hover"); await w.send("L"); print(">>> land")
                t0 = time.time()
                while last.get("st") not in (0,) and time.time() - t0 < 15: await neutral(0.2, "landing")
                print("done, state", last.get("st"))
        except BaseException:
            await w.send("X"); raise
        finally: rt.cancel()
asyncio.run(run())

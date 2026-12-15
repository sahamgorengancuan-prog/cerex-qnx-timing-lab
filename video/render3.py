#!/usr/bin/env python3
"""Render scenes3.html frame by frame with headless Chrome (CDP) and encode each scene to mp4.
S7 is an overlay: it is rendered as transparent PNG frames; S7bg is one opaque background still.
Needs google-chrome, ffmpeg, python3 requests + websocket-client.   Usage: python3 render3.py [S1 S2 ... S7 S7bg]"""
import json, os, subprocess, sys, time, base64, requests, websocket
FPS = 15
SCENES = [("S1", 7), ("S2", 11), ("S3", 13), ("S4", 9), ("S5", 11), ("S6", 22), ("S7", 23.07), ("S8", 14), ("S9", 14), ("S10", 14)]
HERE = os.path.dirname(os.path.abspath(__file__)); PORT = 9412
chrome = subprocess.Popen(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
    "--remote-debugging-port=%d" % PORT, "--user-data-dir=/tmp/vidchrome-render3", "--window-size=1280,720",
    "--force-device-scale-factor=1", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(60):
        try: tabs = requests.get("http://127.0.0.1:%d/json" % PORT, timeout=2).json(); break
        except Exception: time.sleep(0.5)
    tab = [t for t in tabs if t["type"] == "page"][0]
    ws = websocket.create_connection(tab["webSocketDebuggerUrl"], timeout=60, suppress_origin=True)
    n = [0]
    def call(m, p=None):
        n[0] += 1; i = n[0]; ws.send(json.dumps({"id": i, "method": m, "params": p or {}}))
        while True:
            r = json.loads(ws.recv())
            if r.get("id") == i: return r
    call("Page.enable")
    call("Emulation.setDeviceMetricsOverride", {"width": 1280, "height": 720, "deviceScaleFactor": 1, "mobile": False})
    call("Page.navigate", {"url": "file://" + HERE + "/scenes3.html"}); time.sleep(2)
    only = sys.argv[1:]
    def shot(name, t, fmt, path):
        call("Runtime.evaluate", {"expression": "setT('%s',%f)" % (name, t)})
        r = call("Page.captureScreenshot", {"format": fmt, **({"quality": 92} if fmt == "jpeg" else {})})
        open(path, "wb").write(base64.b64decode(r["result"]["data"]))
    for name, dur in SCENES:
        if only and name not in only: continue
        d = os.path.join(HERE, "frames3", name); os.makedirs(d, exist_ok=True)
        total = int(round(dur * FPS))
        if name == "S7":
            call("Emulation.setDefaultBackgroundColorOverride", {"color": {"r": 0, "g": 0, "b": 0, "a": 0}})
        for f in range(total):
            if name == "S7": shot(name, f / FPS, "png", os.path.join(d, "%05d.png" % f))
            else: shot(name, f / FPS, "jpeg", os.path.join(d, "%05d.jpg" % f))
            if f % 60 == 0: print(name, f, "/", total, flush=True)
        if name == "S7":
            call("Emulation.setDefaultBackgroundColorOverride", {})
            continue   # composed with the footage in compose3.py
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(d, "%05d.jpg"),
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", os.path.join(HERE, name + ".mp4")], check=True)
        print("encoded", name, flush=True)
    if not only or "S7bg" in only:
        call("Emulation.setDefaultBackgroundColorOverride", {})
        shot("S7bg", 0, "png", os.path.join(HERE, "S7bg.png")); print("S7bg still", flush=True)
    print("ALLDONE", flush=True)
finally:
    chrome.terminate()

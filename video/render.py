#!/usr/bin/env python3
"""Render the animated scenes (scenes.html) frame by frame with headless Chrome (CDP) and encode each scene to mp4.

Needs google-chrome, ffmpeg, and the python packages requests and websocket-client.
Usage: python3 render.py [S1 S2 ...]   (no argument renders every scene)
"""
import json, os, subprocess, sys, time, base64, requests, websocket
FPS = 15
SCENES = [("S1", 12), ("S2", 26), ("S3", 18), ("S4", 20), ("S6", 20), ("S7", 20)]
HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 9411
chrome = subprocess.Popen(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
    "--remote-debugging-port=%d" % PORT, "--user-data-dir=/tmp/vidchrome-render", "--window-size=1280,720",
    "--force-device-scale-factor=1", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(60):
        try:
            tabs = requests.get("http://127.0.0.1:%d/json" % PORT, timeout=2).json(); break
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
    call("Page.navigate", {"url": "file://" + HERE + "/scenes.html"}); time.sleep(2)
    only = sys.argv[1:]
    for name, dur in [s for s in SCENES if not only or s[0] in only]:
        d = os.path.join(HERE, "frames", name); os.makedirs(d, exist_ok=True)
        total = dur * FPS
        for f in range(total):
            call("Runtime.evaluate", {"expression": "setT('%s',%f)" % (name, f / FPS)})
            r = call("Page.captureScreenshot", {"format": "jpeg", "quality": 92})
            open(os.path.join(d, "%05d.jpg" % f), "wb").write(base64.b64decode(r["result"]["data"]))
            if f % 60 == 0: print(name, f, "/", total, flush=True)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(d, "%05d.jpg"),
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", os.path.join(HERE, name + ".mp4")], check=True)
        print("encoded", name, flush=True)
    print("ALLDONE", flush=True)
finally:
    chrome.terminate()

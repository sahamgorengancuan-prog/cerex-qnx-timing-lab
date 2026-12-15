#!/usr/bin/env python3
"""Run the QNX mission with CereX core and print timestamped live status lines (also kept as JSONL).
Needs the CereX core package (separate, private repository) importable: adjust the sys.path line below."""
import asyncio, json, sys, time, subprocess
sys.path.insert(0, "/root/qnx-work/cx/core")
from cerex_core.orchestrator import run
ROOT = sys.argv[1]
mission = json.loads(subprocess.check_output([sys.executable, "/root/qnx-work/cx/make_mission.py", ROOT]))
t0 = time.time(); last = {}
log = open(ROOT.rstrip("/") + ".events.jsonl", "w")
def on_update(u):
    t = time.time() - t0
    for a, s in u["statuses"].items():
        if last.get(a) != s:
            last[a] = s
            print("[%5.1fs] %-14s %-14s %s" % (t, u["handles"][a], a, s), flush=True)
            log.write(json.dumps({"t": round(t, 2), "handle": u["handles"][a], "agent": a, "status": s}) + "\n"); log.flush()
print("CereX core 0.4.1 | mission %s | owner LLM: placeholder" % mission["id"], flush=True)
res = asyncio.run(run(mission, ROOT, on_update=on_update))
print("[%5.1fs] mission %s | recommended workers %s" % (time.time() - t0, res["status"], res["resource"]["recommended_workers"]), flush=True)
for a in ("guest_check", "toolchain_build", "guest_run", "analyse", "summarize"):
    r = res["results"].get(a)
    if not r: continue
    print("\n== %s (%s)" % (a, res["handles"][a]))
    for st in r["steps"]:
        print("\n".join("   " + l for l in (st.get("stdout") or "").splitlines()[:12]))
        if st.get("stderr"): print("   stderr: " + st["stderr"].strip()[:300])
print()

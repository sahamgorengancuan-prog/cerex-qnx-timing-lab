#!/usr/bin/env python3
"""Build the CereX mission used in the demo: sandboxed agents analyse the QNX 8.0 captures in this repo.

Usage: python3 make_mission.py /path/to/this/repo > mission_qnx.json
Run it with the CereX core (separate repo): python -m cerex_core run --config mission_qnx.json
The output of the run shown in the video is in cerex-run-output.json.
"""
import json, sys
LAB = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "."
E = LAB + "/evidence/qnx-8-qemu-tcg"
sets = [("attempt0", "attempt0-budget5ms/qnx-baseline.jsonl", "attempt0-budget5ms/qnx-injected.jsonl", 5000),
        ("pair01", "pairs/p01-baseline.jsonl", "pairs/p01-injected.jsonl", 30000),
        ("pair04", "pairs/p04-baseline.jsonl", "pairs/p04-injected.jsonl", 30000),
        ("demo", "demo-run/qnx-baseline.jsonl", "demo-run/qnx-injected.jsonl", 30000)]
code = ("import subprocess,sys,os,json;"
        "r=subprocess.run([sys.executable,%r,%r,'--compare',%r,'--budget-us',%r,'--require-qnx'],capture_output=True,text=True);"
        "d=json.loads(r.stdout);"
        "open(os.path.join(os.environ['CEREX_SHARED'],%r+'.json'),'w').write(json.dumps({'set':%r,'budget_us':%r,'exit':r.returncode,'result':d['result'],'expected_first_miss':d.get('expected_first_miss'),'observed_first_miss':d.get('observed_first_miss'),'baseline_max_us':d['baseline']['max_lateness_us']}));"
        "print(%r,'->',d['result'],'(report.py exit',r.returncode,')')")
agents = []
for name, b, i, bud in sets:
    c = code % (LAB + "/report.py", E + "/" + b, E + "/" + i, str(bud), name, name, bud, name)
    agents.append({"id": "analyze_" + name,
                   "role": "Run report.py --require-qnx on the QNX 8.0 capture pair '%s' and write the verdict to the shared folder." % name,
                   "steps": [{"label": "report", "command": ["python3", "-c", c]}]})
summ = ("import os,json,glob;rows=[json.load(open(f)) for f in sorted(glob.glob(os.path.join(os.environ['CEREX_SHARED'],'*.json')))];"
        "print('%-9s %-7s %-19s %-9s %s'%('set','budget','verdict','1st miss','baseline max us'));"
        "[print('%-9s %-7s %-19s %-9s %.0f'%(r['set'],r['budget_us']//1000,r['result'],r['observed_first_miss'],r['baseline_max_us'])) for r in rows]")
agents.append({"id": "summarize", "role": "Collect the four verdicts from the shared handoff folder.",
               "depends_on": ["analyze_" + s[0] for s in sets], "steps": [{"label": "table", "command": ["python3", "-c", summ]}]})
print(json.dumps({"id": "qnx_timing_analysis",
                  "goal": "Analyze the QNX 8.0 timing captures with sandboxed agents (host-side analysis of captures from a QNX 8.0 guest).",
                  "owner_llm": "example", "max_workers": 4, "agent_timeout_seconds": 60,
                  "sandbox": {"allowlist": ["python3", "python"], "cpu_seconds": 20, "wall_seconds": 30, "memory_mb": 512},
                  "agents": agents}, indent=1))

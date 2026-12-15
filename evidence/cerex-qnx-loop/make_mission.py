#!/usr/bin/env python3
"""Mission for CereX core: build the QNX probe, check the QNX guest, run baseline + injected captures, analyse, summarise.
Usage: make_mission.py <run-root> > mission.json     (run-root is the --root given to `cerex_core run`; its shared/ folder is the handoff folder)"""
import json, sys
ROOT = sys.argv[1].rstrip("/"); SH = ROOT + "/shared"
BIN = "/root/qnx-work/cx/bin"
analyse = ("import subprocess,sys,json,os;sh=os.environ['CEREX_SHARED'];"
  "r=subprocess.run([sys.executable,sh+'/report.py',sh+'/qnx-baseline.jsonl','--compare',sh+'/qnx-injected.jsonl','--budget-us','30000','--require-qnx'],capture_output=True,text=True);"
  "d=json.loads(r.stdout);b=d['baseline'];"
  "open(sh+'/verdict.json','w').write(r.stdout);"
  "print('verdict:',d['result'],'| report.py exit',r.returncode);"
  "print('expected first miss: sample',d.get('expected_first_miss'),'| observed: sample',d.get('observed_first_miss'));"
  "print('target:',b['target_reported_by_probe'],'| cycle counter',b['qnx_cycle_frequency_hz'],'Hz');"
  "print('baseline max lateness:',round(b['max_lateness_us']),'us | budget 30000 us')")
summ = ("import json,os;sh=os.environ['CEREX_SHARED'];d=json.load(open(sh+'/verdict.json'));"
  "print('QNX timing loop:',d['result']);"
  "print('input digests: baseline',d['baseline']['capture_sha256'][:12],'| injected',d['injected']['capture_sha256'][:12])")
agents = [
 {"id": "toolchain_build", "role": "Cross-build the timing probe for QNX 8.0 with qcc from the public repository.",
  "steps": [{"label": "qcc build", "command": ["qnx-build"], "timeout": 240}],
  "messages": [{"to": "guest_run", "kind": "handoff", "body": "timing-probe-qnx and report.py are in the shared folder"}]},
 {"id": "guest_check", "role": "Check that the QNX 8.0 guest is up and report its OS.",
  "steps": [{"label": "uname", "command": ["qnx-guest", "info"], "timeout": 60}]},
 {"id": "guest_run", "role": "Run the baseline and the 80 ms injected capture on the QNX 8.0 guest.",
  "depends_on": ["toolchain_build", "guest_check"],
  "steps": [{"label": "captures", "command": ["qnx-guest", "run"], "timeout": 240}]},
 {"id": "analyse", "role": "Compare the captures with report.py --require-qnx.",
  "depends_on": ["guest_run"], "steps": [{"label": "report", "command": ["python3", "-c", analyse]}]},
 {"id": "summarize", "role": "Collect the verdict for the owner.",
  "depends_on": ["analyse"], "steps": [{"label": "summary", "command": ["python3", "-c", summ]}]},
]
print(json.dumps({"id": "qnx_timing_loop", "owner_llm": "example", "max_workers": 3, "agent_timeout_seconds": 420,
  "goal": "Cross-build the QNX timing probe, run it on the QNX 8.0 guest with and without an injected delay, and report whether the delay is detected.",
  "sandbox": {"allowlist": {"qnx-build": BIN + "/qnx-build", "qnx-guest": BIN + "/qnx-guest", "python3": "/usr/bin/python3"},
              "cpu_seconds": 300, "wall_seconds": 300, "memory_mb": 8192, "output_bytes": 200000},
  "agents": agents}, indent=1))

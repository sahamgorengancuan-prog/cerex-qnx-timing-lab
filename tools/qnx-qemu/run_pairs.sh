#!/bin/bash
# Run N baseline/injected pairs of the probe inside the guest and compare each pair with report.py --require-qnx.
# Parameters were fixed before the run: 20 samples @ 10 ms, 80 ms delay injected at sample 8, budget 30 ms (QEMU TCG guest).
# Usage: run_pairs.sh <out-dir> [pairs=14]   Env: SSH_KEY (private key), LAB (repo dir containing report.py)
OUT=${1:?out dir}; N=${2:-14}; LAB=${LAB:-$(cd "$(dirname "$0")/../.." && pwd)}
SSH_KEY=${SSH_KEY:-$HOME/.ssh/id_ed25519}
SSHO="-i $SSH_KEY -p 2222 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=15 -o BatchMode=yes"
mkdir -p "$OUT"
scp -i "$SSH_KEY" -P 2222 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR "$LAB/timing-probe-qnx" root@127.0.0.1:/tmp/timing-probe-qnx || exit 1
ssh $SSHO root@127.0.0.1 'chmod +x /tmp/timing-probe-qnx'
printf 'pair\ttime\texit\tresult\texpected_first_miss\tobserved_first_miss\tbaseline_max_us\tbaseline_misses\n' > "$OUT/attempts.tsv"
for i in $(seq -w 1 "$N"); do
  ssh $SSHO root@127.0.0.1 '/tmp/timing-probe-qnx 20 10000' > "$OUT/p$i-baseline.jsonl" 2>/dev/null
  ssh $SSHO root@127.0.0.1 '/tmp/timing-probe-qnx 20 10000 8 80000' > "$OUT/p$i-injected.jsonl" 2>/dev/null
  python3 "$LAB/report.py" "$OUT/p$i-baseline.jsonl" --compare "$OUT/p$i-injected.jsonl" --budget-us 30000 --require-qnx > "$OUT/p$i-result.json" 2>"$OUT/p$i-result.err"; rc=$?
  python3 - "$i" "$rc" "$OUT/p$i-result.json" >> "$OUT/attempts.tsv" <<'PY'
import sys, json, time
i, rc, p = sys.argv[1:4]
try:
    d = json.load(open(p)); b = d["baseline"]
    print("\t".join(map(str, [i, time.strftime("%H:%M:%S"), rc, d["result"], d.get("expected_first_miss"), d.get("observed_first_miss"), b["max_lateness_us"], b["budget_miss_count"]])))
except Exception as e:
    print("\t".join([i, time.strftime("%H:%M:%S"), rc, "error:" + str(e)[:40], "", "", "", ""]))
PY
done

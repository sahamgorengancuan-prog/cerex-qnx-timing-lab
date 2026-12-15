# CereX QNX Timing Lab

A prototype host/target tool for teams verifying timing-sensitive software on QNX. A small probe runs a periodic workload and records wake-up lateness. The host-side reporter identifies deadline-budget misses, locates a known injected delay, and generates a JSON result that can be compared across repeated runs.

Entry for the QNX Global Hackathon, category Developer Tooling & Host Tools. Demo video (2:39): https://youtu.be/de4jnTx53g8

## Why: the problem

Checking timing on QNX is slow and manual. Someone cross-builds with `qcc`, boots a target, runs a probe, copies the captures back and compares them by hand. A pass on a development PC is easy to mistake for a pass on the target.

## CereX in one picture

CereX turns a chat LLM (ChatGPT or Claude) into a team of desktop agents. CereX has no model of its own.

```
your LLM (the brain) --MCP--> CereX Cloud (device registry, agent ownership, log)
                                   |  outbound connection from your PC
                                   v
                          CereX PC agent
                           doctor        read-only CPU/RAM/GPU/disk check -> recommended number of agents
                           orchestrator  resource-aware graph of agents
                           executor      one process per agent
                           sandbox       allowlisted programs only, no arbitrary shell, CPU/RAM/time caps,
                                         private workspace per agent
                           bus           messages between agents + a shared handoff folder
```

The owner opts in and every action is logged. CereX core is a separate developer prototype (private repository). This repository is the QNX use case plus the evidence from running it.

## The QNX use case: four stages

| Stage | What happens | Who ran it in the demo |
| --- | --- | --- |
| 1 Build | `make qnx` cross-compiles the probe with qcc 12.2.0 for QNX SDP 8.0 | Real run by an AI agent (Claude Code) on the owner's VPS |
| 2 Run | Boot a QNX 8.0 x86_64 guest in QEMU, ssh in, run the baseline and an 80 ms injected capture | Real run by the same AI agent |
| 3 Analyse | `report.py --require-qnx` finds the first budget miss and checks the QNX evidence | Real run by **CereX core agents** (5 agents, allowlisted `python3`), see [`evidence/cerex-run/`](evidence/cerex-run/) |
| 4 Summarise | One agent collects the verdicts | CereX core, same run |

Next: allowlist `qcc` and `qemu` in the CereX sandbox so CereX agents run stages 1 and 2 as well. That has not been done.

The CereX run was started from the CereX core command line (`python -m cerex_core run`) with a placeholder LLM owner. In normal use the owner's LLM sends the same mission through MCP. `evidence/cerex-run/make_mission.py` regenerates the mission file and `cerex-run-output.json` is the real output (verdicts: attempt 0 `inconclusive`, demo run `injection_detected`, pair 01 `injection_detected`, pair 04 `inconclusive`). On the small machine used for the run the doctor recommended one worker, so the agents ran one after another.

## What this gives a QNX team

- Repeatable: the same loop and parameters every time, not hand-copied captures.
- Evidence: each verdict carries SHA-256 digests of the inputs and the QNX marker, and weak data is reported as `inconclusive`, not as a pass.
- Safe on a developer PC: agents run only allowlisted programs in a sandbox with resource caps, and the doctor sizes the number of agents to the machine.
- Works with the LLM you already use.

## Demo video structure (2:39)

| Time | Content |
| --- | --- |
| 0:00 | The problem |
| 0:12 | CereX architecture, animated |
| 0:37 | The QNX workflow, with real / next labels |
| 0:55 | How the detection works, with the real data |
| 1:14 | Real footage: qcc build, QNX 8.0 guest boot, ssh, injected delay detected, 14 pairs |
| 1:59 | Real CereX core run on the captures |
| 2:18 | Results, benefits, what is next |

Source of the animated scenes: [`video/scenes.html`](video/scenes.html). Build scripts: [`video/render.py`](video/render.py) (frame-by-frame render with headless Chrome) and [`video/compose.py`](video/compose.py) (real footage, captions, cross-fades).

## The tool

## Validate the host path

Requires a C11 compiler, Make and Python 3. No package installation is needed.

```sh
make host
./timing-probe-host 20 10000 > host-baseline.jsonl
./timing-probe-host 20 10000 8 18000 > host-injected.jsonl
python3 report.py host-baseline.jsonl --compare host-injected.jsonl --budget-us 5000
```

The deliberate delay exceeds the 5 ms budget. The comparison reports `injection_detected` when the baseline stays within budget and the first miss matches the configured injection sample. It rejects captures with incompatible target metadata or timing settings. Each result includes the original capture SHA-256 digests and per-run statistics.

Comparison exit codes are `0` for a detected injection, `1` for an inconclusive experiment, and `2` for malformed or incompatible captures. Single-capture reporting is also available by omitting `--compare`. Its exit codes are `0` for a pass, `1` for a valid capture with a budget miss, and `2` for a malformed or unsupported capture. Use `--require-qnx` to require the QNX 8 target metadata and a progressing cycle counter for both captures.

## QNX 8.0 build and run (verified)

This tool has been cross-compiled with the QNX SDP 8.0 toolchain and run on a QNX 8.0 x86_64 guest. The guest is virtual (QEMU, software emulation), so the numbers show that the workflow works on QNX 8.0. They are not hardware latency figures.

| Item | Value |
| --- | --- |
| QNX version | QNX SDP 8.0 (`com.qnx.qnx800 8.0.0.00141T202311271501L`), installed with QNX Software Center 2.0.4 under a QNX SDP 8.0 Education development licence |
| Toolchain | `qcc` 12.2.0, variant `gcc_ntox86_64` (`make qnx`) |
| Target | `mkqnximage --type=qemu --arch=x86_64 --ram=1G --cpu=2` image, `QNX 8.0.0 2026/10/30 x86pc x86_64` |
| Emulator | QEMU 6.2.0 with TCG (no KVM available), user-mode networking, ssh forwarded to the guest |
| Capture host | AMD EPYC, 6 vCPUs, shared VPS, load average about 13.6 during capture |
| Binary | `timing-probe-qnx`: ELF 64-bit, interpreter `/usr/lib/ldqnx-64.so.2`, built with `-Wall -Wextra -Werror` |

Details are in [`evidence/qnx-8-qemu-tcg/ENVIRONMENT.md`](evidence/qnx-8-qemu-tcg/ENVIRONMENT.md).

### Reproduce

```sh
source ~/qnx/qnx800/qnxsdp-env.sh              # your SDP 8.0 install
make qnx                                       # qcc -Vgcc_ntox86_64 ... -> timing-probe-qnx
SSH_PUB=~/.ssh/id_ed25519.pub tools/qnx-qemu/build_image.sh WORKDIR   # mkqnximage QEMU x86_64, key-only ssh
tools/qnx-qemu/run_guest.sh WORKDIR &          # boots the guest, ssh on 127.0.0.1:2222
SSH_KEY=~/.ssh/id_ed25519 tools/qnx-qemu/run_pairs.sh OUTDIR 14   # copies the probe, runs and compares 14 pairs
```

Single run, by hand inside the guest and on the host:

```sh
./timing-probe-qnx 20 10000         > qnx-baseline.jsonl     # on the guest
./timing-probe-qnx 20 10000 8 80000 > qnx-injected.jsonl     # on the guest
python3 report.py qnx-baseline.jsonl --compare qnx-injected.jsonl --budget-us 30000 --require-qnx
```

The scripts take their paths from environment variables and contain no keys or credentials. Create your own throwaway ssh key for the guest.

### What was measured

1. **First attempt (5 ms budget, 18 ms injection): inconclusive.** The emulated guest on a busy host missed the 5 ms budget by itself, so the reporter refused to claim a detection (expected miss at sample 8, observed at sample 2). The capture is kept in `evidence/qnx-8-qemu-tcg/attempt0-budget5ms/`.
2. **Noise baseline.** Three baseline-only runs of 200 samples at 10 ms were used to choose the parameters before the pair runs:

| Run | p50 | p95 | p99 | max |
| --- | --- | --- | --- | --- |
| 1 | 2.0 ms | 17.0 ms | 40.5 ms | 50.4 ms |
| 2 | 1.6 ms | 15.7 ms | 41.5 ms | 51.4 ms |
| 3 | 2.9 ms | 94.0 ms | 119.6 ms | 122.1 ms |

3. **Fixed parameters.** Budget 30 ms, injected delay 80 ms at sample 8, 20 samples at 10 ms. They were chosen from the noise runs and not tuned per pair.
4. **14 baseline/injected pairs on the same guest: 10 `injection_detected`, 4 `inconclusive`.** The four inconclusive pairs (03, 04, 09, 13) are the ones where the baseline run alone exceeded the 30 ms budget because of host noise. The reporter treats those as invalid experiments instead of detections. Every pair is listed in [`evidence/qnx-8-qemu-tcg/pairs/attempts.tsv`](evidence/qnx-8-qemu-tcg/pairs/attempts.tsv), including the failures.
5. **Demo run.** The pair shown in the demo video is in `evidence/qnx-8-qemu-tcg/demo-run/` (`injection_detected`, observed first miss at sample 8, baseline max 6.93 ms).

Raw captures kept in the repo: attempt 0, pair 01 (first conclusive), pair 04 (worst inconclusive), the demo run, and the noise summary with SHA-256 digests of the raw noise files. The remaining pairs are summarised in `attempts.tsv`. Each captured `*.jsonl` can be re-run through `report.py` and must reproduce the recorded result.

## Limits

- The guest runs under software emulation on a shared host. Lateness figures include host scheduling noise and say nothing about QNX on hardware.
- Only the x86_64 target was built and run. Other architectures need the matching `QNX_VARIANT` and a target image.
- Detection depends on the baseline staying inside the budget. When it does not, the tool reports `inconclusive` and exits with code 1.

## Hackathon entry

Category: Developer Tooling & Host Tools (QNX Global Hackathon). The build, boot and capture steps (stages 1 and 2) were driven by an AI agent (Claude Code) on the owner's VPS. The analysis stage (3 and 4) was run by CereX core agents. The owner confirmed the QNX account login, EULA and licence steps and holds the licence.

Demo video (2:39: animated CereX architecture, real QNX 8.0 build and run, real CereX run): https://youtu.be/de4jnTx53g8

## References

- [QNX Everywhere documentation](https://www.qnx.com/developers/docs/qnxeverywhere/index.html)
- [QNX ClockCycles reference](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/clockcycles.html)

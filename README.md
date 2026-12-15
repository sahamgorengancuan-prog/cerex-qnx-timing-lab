# CereX QNX Timing Lab

A prototype host/target tool for teams verifying timing-sensitive software on QNX. A small probe runs a periodic workload and records wake-up lateness. The host-side reporter identifies deadline-budget misses, locates a known injected delay, and generates a JSON result that can be compared across repeated runs.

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
5. **Demo run.** The pair shown in the demo video is in `evidence/qnx-8-qemu-tcg/demo-run/` (`injection_detected`, observed first miss at sample 8, baseline max 3.57 ms).

Raw captures kept in the repo: attempt 0, pair 01 (first conclusive), pair 04 (worst inconclusive), the demo run, and the noise summary with SHA-256 digests of the raw noise files. The remaining pairs are summarised in `attempts.tsv`. Each captured `*.jsonl` can be re-run through `report.py` and must reproduce the recorded result.

## Limits

- The guest runs under software emulation on a shared host. Lateness figures include host scheduling noise and say nothing about QNX on hardware.
- Only the x86_64 target was built and run. Other architectures need the matching `QNX_VARIANT` and a target image.
- Detection depends on the baseline staying inside the budget. When it does not, the tool reports `inconclusive` and exits with code 1.

## Hackathon entry

Category: Developer Tooling & Host Tools (QNX Global Hackathon). The build, boot, capture and report steps were driven by an AI agent (Claude Code) on the owner's VPS. The owner confirmed the QNX account login, EULA and licence steps and holds the licence.

Demo video (1:47, real footage of the build and run on QNX 8.0): https://youtu.be/RKipLSCzNU8

## References

- [QNX Everywhere documentation](https://www.qnx.com/developers/docs/qnxeverywhere/index.html)
- [QNX ClockCycles reference](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/clockcycles.html)

#!/usr/bin/env python3
"""Compose the final video: animated scenes + the real QNX terminal footage (sped up between marked steps) with captions.

W is the directory that holds the screen recording (qnx-real2.mp4), rec_epoch (epoch seconds when the recording
started) and marks.log (one "NAME epoch_seconds" line per marked step). Adjust W for your own recording.
"""
import subprocess, os, json, sys
HERE = os.path.dirname(os.path.abspath(__file__)); W = "/root/qnx-work"
FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
epoch = float(open(W + "/rec_epoch").read())
M = {l.split()[0]: float(l.split()[1]) - epoch for l in open(W + "/marks.log")}
segs = [  # start, end, speed, caption
 (M["M1_toolchain"] - 1.0, M["M2_build"], 1.25, "1  QNX SDP 8.0 cross toolchain: qcc 12.2.0 for x86_64"),
 (M["M2_build"], M["M3_boot"], 1.0, "2  qcc cross-compiles the probe: the result is a QNX ELF"),
 (M["M3_boot"], M["M4_ssh"], 3.0, "3  The QNX 8.0 image boots in QEMU"),
 (M["M4_ssh"], M["M5_runs"], 1.6, "4  ssh into the QNX guest: uname reports QNX 8.0.0"),
 (M["M5_runs"], M["M6_pairs"], 1.6, "5  Baseline run, then an 80 ms delay injected: detected at sample 8"),
 (M["M6_pairs"], M["M7_end"], 1.0, "6  All 14 pairs on this guest: 10 detected, 4 inconclusive"),
 (M["M7_end"], M["M7_end"] + 2.0, 1.0, "Virtual guest (QEMU, no KVM): the numbers are not hardware latency"),
]
parts, dens, t = [], [], 0.0
cap_f = []
for i, (a, b, sp, cap) in enumerate(segs):
    parts.append("[0:v]trim=start=%.3f:end=%.3f,setpts=(PTS-STARTPTS)/%.3f,fps=15[v%d]" % (a, b, sp, i))
    d = (b - a) / sp
    fn = "%s/cap%d.txt" % (HERE, i); open(fn, "w").write(cap + ("" if sp == 1.0 else "    (x%s speed)" % ("%g" % sp)))
    cap_f.append((fn, t, t + d)); t += d
total = t
concat = "".join("[v%d]" % i for i in range(len(segs))) + "concat=n=%d:v=1:a=0[c]" % len(segs)
vf = "[c]scale=1120:630,pad=1280:720:80:46:color=0x0b1220"
open(HERE + "/banner.txt", "w").write("REAL FOOTAGE   |   QNX SDP 8.0   |   QNX 8.0 guest in QEMU (virtual)")
vf += ",drawtext=fontfile=%s:textfile=%s/banner.txt:fontcolor=0x4ade80:fontsize=24:x=80:y=11" % (FONT, HERE)
for fn, a, b in cap_f:
    vf += ",drawtext=fontfile=%s:textfile=%s:fontcolor=white:fontsize=25:x=(w-text_w)/2:y=686:enable='between(t,%.2f,%.2f)'" % (FONT, fn, a, b - 0.01)
vf += "[out]"
graph = ";".join(parts + [concat, vf])
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", W + "/qnx-real2.mp4", "-filter_complex", graph, "-map", "[out]",
    "-r", "15", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", HERE + "/S5.mp4"], check=True)
print("S5 duration %.1f" % total, flush=True)

# final assembly with 0.4 s cross-fades
order = ["S1", "S2", "S3", "S4", "S5", "S6", "S7"]
def dur(n):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", "%s/%s.mp4" % (HERE, n)]))
D = [dur(n) for n in order]; X = 0.4
inputs = []; [inputs.extend(["-i", "%s/%s.mp4" % (HERE, n)]) for n in order]
f = []; prev = "[0:v]"; off = D[0] - X
for i in range(1, len(order)):
    f.append("%s[%d:v]xfade=transition=fade:duration=%.2f:offset=%.3f[x%d]" % (prev, i, X, off, i)); prev = "[x%d]" % i
    off += D[i] - X
subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + inputs + ["-filter_complex", ";".join(f), "-map", prev, "-r", "15",
    "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", HERE + "/cerex-qnx-demo-v2.mp4"], check=True)
print("final %.1f s" % (sum(D) - X * (len(order) - 1)), flush=True)

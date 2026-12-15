#!/usr/bin/env python3
"""Compose the final video: animated scenes S1-S10 with 0.4 s cross-fades. S7 = real screen recording of the CereX run
(footage scaled into the window of S7bg.png) with the transparent S7 overlay frames on top.
W holds cx-real.mp4 (the recording) rendered by rec3.sh; frames3/S7/*.png and S7bg.png come from render3.py."""
import subprocess, os
HERE = os.path.dirname(os.path.abspath(__file__)); W = "/root/qnx-work"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-framerate", "15", "-i", HERE + "/S7bg.png",
    "-i", W + "/cx-real.mp4", "-framerate", "15", "-i", HERE + "/frames3/S7/%05d.png",
    "-filter_complex", "[1:v]fps=15,scale=940:529[f];[0:v][f]overlay=20:63:shortest=1[b];[b][2:v]overlay=0:0:shortest=1,format=yuv420p[o]",
    "-map", "[o]", "-t", "23.07", "-r", "15", "-c:v", "libx264", "-preset", "medium", "-crf", "18", HERE + "/S7.mp4"], check=True)
order = ["S%d" % i for i in range(1, 11)]
def dur(n):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", "%s/%s.mp4" % (HERE, n)]))
D = [dur(n) for n in order]; X = 0.4
inputs = []; [inputs.extend(["-i", "%s/%s.mp4" % (HERE, n)]) for n in order]
f = []; prev = "[0:v]"; off = D[0] - X
for i in range(1, len(order)):
    f.append("%s[%d:v]xfade=transition=fade:duration=%.2f:offset=%.3f[x%d]" % (prev, i, X, off, i)); prev = "[x%d]" % i
    off += D[i] - X
subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + inputs + ["-filter_complex", ";".join(f), "-map", prev, "-r", "15",
    "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", HERE + "/cerex-qnx-demo-v3.mp4"], check=True)
print("final %.1f s" % (sum(D) - X * (len(order) - 1)), flush=True)

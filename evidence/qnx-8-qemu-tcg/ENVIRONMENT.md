# Environment for the QNX 8.0 guest captures (collected 2026-12-15)

## Host
kernel: Linux 5.15.0-198-generic
cpu: AMD EPYC Processor (with IBPB) x6
kvm: NOT available -> QEMU TCG software emulation
qemu: QEMU emulator version 6.2.0 (Debian 1:6.2+dfsg-2ubuntu6.32)
host load average at capture time: 13.62 13.26 11.12 (shared VPS, 6 CPUs)

## QNX SDP 8.0 (installed with QNX Software Center 2.0.4, baseline com.qnx.qnx800 8.0.0.00141T202311271501L)
QNX_TARGET=/root/qnx/qnx800/target/qnx
cc: targets available in /root/qnx/qnx800/host/linux/x86_64/etc/qcc:
	12.2.0,gcc_ntox86_64	(default)
	12.2.0,gcc_ntoaarch64le_cxx
	12.2.0,gcc_ntox86_64_cxx
Toolchain:  12.2.0	Version:  gcc_ntox86_64

## Built binary
lab/timing-probe-qnx: ELF 64-bit LSB pie executable, x86-64, version 1 (SYSV), dynamically linked, interpreter /usr/lib/ldqnx-64.so.2, 

## Guest (mkqnximage --type=qemu --arch=x86_64 --ram=1G --cpu=2)
QNX cerex-qnx 8.0.0 2026/10/30-09:10:05EDT x86pc x86_64
CPU:X86_64 Release:8.0.0  FreeMem:861MB/1023MB BootTime:Dec 15 07:29:24 UTC 2026
Processes: 22, Threads: 114
Processor1: 394802 AMD ?86 F15M107S1 2809MHz FPU 
Processor2: 394802 AMD ?86 F15M107S1 2809MHz FPU 

-rwxr-xr-x  1 root root 13864 2026-12-15 07:30 /tmp/timing-probe-qnx

## Probe binary check (host build SHA-256, then guest cksum + size; guest has no sha256 tool)
f7d8670cbed3eeac0aba54b859e263131f15430826aef381b43f8139c8ab32eb
522304508 13864 /tmp/timing-probe-qnx

lab commit: c6cd7f0c3d7efacefb499f302f5bfb27a00c1f8b

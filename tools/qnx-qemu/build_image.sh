#!/bin/bash
# Build a QNX 8.0 x86_64 QEMU image with the SDP's mkqnximage. Usage: build_image.sh [work-dir]
# Needs: QNX SDP 8.0 installed; QNX_ENV=<path to qnxsdp-env.sh>; an ssh public key (SSH_PUB) for root login.
set -e
QNX_ENV=${QNX_ENV:-$HOME/qnx/qnx800/qnxsdp-env.sh}
SSH_PUB=${SSH_PUB:-$HOME/.ssh/id_ed25519.pub}
WORK=${1:-$PWD/qimg}
source "$QNX_ENV" >/dev/null 2>&1
mkdir -p "$WORK"; cd "$WORK"
mkqnximage --type=qemu --arch=x86_64 --ram=1G --cpu=2 --ssh-ident="$SSH_PUB" --hostname=cerex-qnx --noprompt --build

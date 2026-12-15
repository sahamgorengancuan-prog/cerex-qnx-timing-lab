#!/bin/bash
# Boot the image built by build_image.sh under QEMU with user-mode networking (no bridge/root network changes).
# ssh is forwarded to 127.0.0.1:2222. Uses KVM when /dev/kvm is writable, otherwise software emulation (TCG).
# Usage: run_guest.sh [work-dir]    (console output goes to <work-dir>/console.log)
WORK=${1:-$PWD/qimg}; cd "$WORK" || exit 1
if [ -w /dev/kvm ]; then CPU="-enable-kvm -cpu host"; else CPU="-cpu max"; fi
rm -f console.log
exec qemu-system-x86_64 -smp 2 $CPU -m 1G \
  -drive file=output/disk-qemu.vmdk,if=ide,id=drv0 \
  -netdev user,id=net0,hostfwd=tcp:127.0.0.1:2222-:22 -device virtio-net-pci,netdev=net0 \
  -object rng-random,filename=/dev/urandom,id=rng0 -device virtio-rng-pci,rng=rng0 \
  -kernel output/ifs.bin -display none -monitor none -serial file:console.log \
  -pidfile output/qemu.pid

#!/bin/bash
# Verification boot of the prepared image (no seed) with the image's own cloud kernel; virtio-net because
# the Debian cloud kernel has no e1000.  ssh forwarded to 127.0.0.1:27121.
S=/tmp/claude-0/s/907188311055/scratchpad
G=$S/guest-img
exec qemu-system-x86_64 -machine q35,accel=tcg -cpu qemu64 -smp 2 -m 2G \
  -drive file=$G/cxl-test.qcow2,format=qcow2 \
  -device virtio-net-pci,netdev=net0 -netdev user,id=net0,hostfwd=tcp:127.0.0.1:27121-:22 \
  -display none -serial file:$G/verify2-console.log -pidfile $G/verify2-qemu.pid

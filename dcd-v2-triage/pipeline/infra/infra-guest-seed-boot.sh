#!/bin/bash
# First boot of the Debian 13 cloud image with the NoCloud seed (system QEMU, image's own kernel/grub).
S=/tmp/claude-0/s/907188311055/scratchpad
G=$S/guest-img
exec qemu-system-x86_64 -machine q35,accel=tcg -cpu qemu64 -smp 2 -m 2G \
  -drive file=$G/cxl-test.qcow2,format=qcow2 \
  -drive file=$G/seed.iso,format=raw,media=cdrom \
  -device e1000,netdev=net0 -netdev user,id=net0,hostfwd=tcp:127.0.0.1:27121-:22 \
  -display none -serial file:$G/seed-console.log -pidfile $G/seed-qemu.pid

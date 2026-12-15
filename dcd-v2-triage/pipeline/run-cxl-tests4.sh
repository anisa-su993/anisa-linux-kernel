#!/bin/bash
# Wait for the patched QEMU and the re-squashed =y kernel, then run the DCD suites.
S=/tmp/claude-0/s/801040892204/scratchpad
while ! grep -q 'QEMU BUILD EXIT' $S/qemu-rebuild2.log 2>/dev/null; do sleep 20; done
grep 'QEMU BUILD EXIT' $S/qemu-rebuild2.log
grep -q 'QEMU BUILD EXIT 0' $S/qemu-rebuild2.log || { echo "QEMU BUILD FAILED"; exit 1; }
while ! grep -q 'YBUILD EXIT' $S/y-build.log 2>/dev/null; do sleep 20; done
grep 'YBUILD EXIT' $S/y-build.log
grep -q 'YBUILD EXIT 0' $S/y-build.log || { echo "YBUILD FAILED"; exit 1; }
cd $S/src/cxl-tests || exit 1
export QEMU=$S/src/qemu-dcd/build/qemu-system-x86_64
export KERNEL=$S/src/linux-y-build/arch/x86/boot/bzImage
export IMG=$S/guest-img/cxl-test.qcow2
export SSH_KEY=$S/guest-img/id_ed25519
export ACCEL=tcg CPU_MODEL=qemu64 SMP=2 MEM=4G
export RUNDIR=$S/cxl-tests-run4 OUT=$S/cxl-tests-run4/results
export BOOT_TIMEOUT=600
mkdir -p $RUNDIR
./dcd/run-all.sh t9
echo "CXL-TESTS EXIT $?"

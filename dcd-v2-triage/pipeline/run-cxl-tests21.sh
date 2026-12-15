#!/bin/bash
# Run the cxl-tests DCD suites (t1 t2 t3 t4 t5 t6 t8 t9) under the patched QEMU
# against the =y kernel built by the kernel agent.  Round 20 copy of
# dcd-v2-triage/pipeline/run-cxl-tests4.sh: same env, no wait loops on old logs.
S=/tmp/claude-0/s/907188311055/scratchpad
export QEMU=$S/src/qemu-dcd/build/qemu-system-x86_64
export KERNEL=$S/src/linux-y-build/arch/x86/boot/bzImage
export IMG=$S/guest-img/cxl-test.qcow2
export SSH_KEY=$S/guest-img/id_ed25519
export ACCEL=tcg CPU_MODEL=qemu64 SMP=2 MEM=4G
export RUNDIR=$S/cxl-tests-run21 OUT=$S/cxl-tests-run21/results
export BOOT_TIMEOUT=600
for f in "$QEMU" "$KERNEL" "$IMG" "$SSH_KEY"; do
	[ -e "$f" ] || { echo "missing: $f"; echo "CXL-TESTS EXIT 3"; exit 3; }
done
mkdir -p "$RUNDIR" "$OUT"
cd $S/src/cxl-tests || { echo "CXL-TESTS EXIT 3"; exit 3; }
# run-all.sh takes the suite names as positional args and runs them in order
# ("./run-all.sh t5 t6" = a subset); no args would run everything incl. the
# slow t7 matrix, so name the eight suites explicitly.
./dcd/run-all.sh t1 t2 t3 t4 t5 t6 t8 t9
rc=$?
echo "CXL-TESTS EXIT $rc"
exit $rc

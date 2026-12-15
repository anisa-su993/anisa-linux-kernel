#!/bin/bash
# r21g: the cxl-tests DCD suites under the patched QEMU (More flag on a split
# Add DC Response, DVSEC control reset on a type3 reset) against the =y kernel
# at squashed-r21g.  Suites: the new t10 first, then the extent suites the
# QEMU change could touch (t5 t6 t8 t9), then the enumeration suites.
S=/tmp/claude-0/s/907188311055/scratchpad
export QEMU=$S/src/qemu-dcd/build/qemu-system-x86_64
export KERNEL=$S/src/linux-y-build/arch/x86/boot/bzImage
export IMG=$S/guest-img/cxl-test.qcow2
export SSH_KEY=$S/guest-img/id_ed25519
export ACCEL=tcg CPU_MODEL=qemu64 SMP=2 MEM=4G
export RUNDIR=$S/cxl-tests-run21g OUT=$S/cxl-tests-run21g/results
export BOOT_TIMEOUT=600
for f in "$QEMU" "$KERNEL" "$IMG" "$SSH_KEY"; do
	[ -e "$f" ] || { echo "missing: $f"; echo "CXL-TESTS EXIT 3"; exit 3; }
done
mkdir -p "$RUNDIR" "$OUT"
cd $S/src/cxl-tests-r21 || { echo "CXL-TESTS EXIT 3"; exit 3; }
./dcd/run-all.sh ${SUITES:-t10 t5 t6 t8 t9 t1 t2 t3 t4}
rc=$?
echo "CXL-TESTS EXIT $rc"
exit $rc

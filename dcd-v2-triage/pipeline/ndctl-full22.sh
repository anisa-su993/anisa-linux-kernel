#!/bin/bash
# r21l + ndctl on upstream pending: the full 38-test ndctl suite (branch ndctl-part-2 = ndctl-part-1 + daxctl --uuid +
# the DAX device tests, clone src/anisa-ndctl, rebuilt first) against the full series
# (tag squashed-r22).
set -u
S=/tmp/claude-0/s/907188311055/scratchpad
N=$S/src/anisa-ndctl
export CCACHE_DIR=$S/ccache
cd $N && git checkout -q --detach ndctl-part-2-pending && git log --oneline -1 && ninja -C build > $S/ndctl-part2-pending-build.log 2>&1 || { echo "NDCTL BUILD FAIL"; tail -20 $S/ndctl-part2-build.log; exit 1; }
grep -c "warning" $S/ndctl-part2-pending-build.log
cd $S/src/linux-build || exit 1
MODS=$PWD/.virtme_mods
source $S/ndctl-funcs.sh
git checkout -q -- . && git checkout -q --detach squashed-r22 && git log --oneline -1
install_mods || { echo "MODULES FAILED"; exit 1; }
run_vng cxl-dcd.sh $S/ndctl-full-r22.log
grep -E 'CXL_DCD_EXIT|VNG EXIT|FAIL|^Test:' $S/ndctl-full-r22.log | head -60
echo "NDCTL FULL DONE"

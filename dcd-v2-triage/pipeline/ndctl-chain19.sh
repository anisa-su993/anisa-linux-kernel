#!/bin/bash
# r19: ndctl dcd-v2-tests (= dcd-v8 + the three test commits), the three new tests and the whole cxl-dcd.sh at the r19 DAX tip (tag squashed-r19).
set -u
S=/tmp/claude-0/s/801040892204/scratchpad
N=$S/src/anisa-ndctl
export CCACHE_DIR=$S/ccache
cd $N && git checkout -q dcd-v2-tests && git log --oneline -1 && meson compile -C build > $S/ndctl-build-r19.log 2>&1 || { echo "NDCTL BUILD FAIL"; exit 1; }
cd $S/src/linux-build || exit 1
MODS=$PWD/.virtme_mods
source $S/ndctl-funcs.sh
git checkout -q -- . && git checkout -q --detach squashed-r19 && git log --oneline -1
install_mods || { echo "MODULES FAILED"; exit 1; }
run_vng cxl-dcd-new.sh $S/ndctl-new-r19.log
grep -E 'CXL_DCD_EXIT|VNG EXIT|FAIL' $S/ndctl-new-r19.log | head
run_vng cxl-dcd.sh $S/ndctl-full-r19.log
grep -E 'CXL_DCD_EXIT|VNG EXIT|FAIL' $S/ndctl-full-r19.log | head
echo "NDCTL CHAIN DONE"

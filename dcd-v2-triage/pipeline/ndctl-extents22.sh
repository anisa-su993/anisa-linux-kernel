#!/bin/bash
# r21l: the extent-only ndctl suite (branch ndctl-part-1, worktree
# src/ndctl-extents, already built) against the kernel at the end of the
# CXL half of the series (tag cxl-half-r22, position 20 of r21).
set -u
S=/tmp/claude-0/s/907188311055/scratchpad
N=$S/src/anisa-ndctl
export CCACHE_DIR=$S/ccache
cd $N && git checkout -q --detach ndctl-part-1-pending && git log --oneline -1 && ninja -C build > $S/ndctl-part1-pending-build.log 2>&1 || { echo "NDCTL BUILD FAIL"; exit 1; }
cd $S/src/linux-build || exit 1
MODS=$PWD/.virtme_mods
source $S/ndctl-funcs.sh
git checkout -q -- . && git checkout -q --detach cxl-half-r22 && git log --oneline -1
install_mods || { echo "MODULES FAILED"; exit 1; }
run_vng cxl-dcd.sh $S/ndctl-extents-r22.log
grep -E 'CXL_DCD_EXIT|VNG EXIT|FAIL|^Test:|Test: ' $S/ndctl-extents-r22.log | head -40
echo "NDCTL EXTENTS DONE"

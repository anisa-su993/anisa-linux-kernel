#!/bin/bash
# r17: the extent-only ndctl suite (branch dcd-v8-extents, worktree
# src/ndctl-extents, already built) against the kernel at the end of the
# CXL half of the series (tag cxl-half-r19, position 20 of r19).
set -u
S=/tmp/claude-0/s/801040892204/scratchpad
N=$S/src/ndctl-extents
export CCACHE_DIR=$S/ccache
cd $N && git log --oneline -1 && [ -x build/cxl/cxl ] || { echo "NDCTL EXTENTS NOT BUILT"; exit 1; }
cd $S/src/linux-build || exit 1
MODS=$PWD/.virtme_mods
source $S/ndctl-funcs.sh
git checkout -q -- . && git checkout -q --detach cxl-half-r19 && git log --oneline -1
install_mods || { echo "MODULES FAILED"; exit 1; }
run_vng cxl-dcd.sh $S/ndctl-extents-r19.log
grep -E 'CXL_DCD_EXIT|VNG EXIT|FAIL|^Test:|Test: ' $S/ndctl-extents-r19.log | head -40
echo "NDCTL EXTENTS DONE"

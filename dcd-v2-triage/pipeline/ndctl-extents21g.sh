#!/bin/bash
# r21g: the extent-only ndctl suite (branch ndctl-part-1, worktree
# src/ndctl-extents, already built) against the kernel at the end of the
# CXL half of the series (tag cxl-half-r21g, position 20 of r21).
set -u
S=/tmp/claude-0/s/907188311055/scratchpad
N=$S/src/ndctl-extents
export CCACHE_DIR=$S/ccache
cd $N && git log --oneline -1 && [ -x build/cxl/cxl ] || { echo "NDCTL EXTENTS NOT BUILT"; exit 1; }
cd $S/src/linux-build || exit 1
MODS=$PWD/.virtme_mods
source $S/ndctl-funcs.sh
git checkout -q -- . && git checkout -q --detach cxl-half-r21g && git log --oneline -1
install_mods || { echo "MODULES FAILED"; exit 1; }
run_vng cxl-dcd.sh $S/ndctl-extents-r21g.log
grep -E 'CXL_DCD_EXIT|VNG EXIT|FAIL|^Test:|Test: ' $S/ndctl-extents-r21g.log | head -40
echo "NDCTL EXTENTS DONE"

#!/bin/bash
# r21g: rebuild the =y guest kernel (config as y-build21.sh left it) at squashed-r21g.
set -u
S=/tmp/claude-0/s/907188311055/scratchpad
export CCACHE_DIR=$S/ccache
cd $S/src/linux-y-build || exit 1
git checkout -q -- . && git checkout -q --detach squashed-r21g && git log --oneline -1
nice make -j3 CC="ccache gcc" bzImage > $S/y-build21g.log 2>&1; echo "YBUILD EXIT $?" >> $S/y-build21g.log
tail -3 $S/y-build21g.log
echo "YBUILD DONE"

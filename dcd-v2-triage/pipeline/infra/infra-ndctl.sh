#!/bin/bash
# infra-ndctl.sh: clone and build the two ndctl trees the pipeline uses (recorded 12 Dec 2026).
#   $S/src/anisa-ndctl    anisa-su993/anisa-ndctl branch dcd-v2-tests, tip f1c2fb6
#                         (= dcd-v8 90bf5b8 + the three dcd-v2-triage/patches/000[123]-cxl-*.patch; verified identical tree)
#   $S/src/ndctl-extents  anisa-su993/anisa-ndctl branch ndctl-part-1, tip 6c8626d
# Both: meson setup build -Ddocs=disabled -Dasciidoctor=disabled -Dsystemd=disabled -Dtest=enabled -Ddestructive=enabled
# The untracked test/cxl-dcd-new.sh (pre_existing + log_overflow_group + forced_release only) is regenerated
# from test/cxl-dcd.sh (a copy is kept at $S/infra-cxl-dcd-new.sh).
set -eu
S=/tmp/claude-0/s/801040892204/scratchpad
URL=https://github.com/anisa-su993/anisa-ndctl
cd $S/src
[ -z "$(find . -maxdepth 1 -name '*:*')" ] || { echo "refusing to clone: colon-named entry in $PWD"; exit 1; }
clone() { # clone <branch> <dir> <expected tip>
	[ -d "$2" ] || GIT_LFS_SKIP_SMUDGE=1 timeout 600 git clone --depth 60 -b "$1" $URL "$2" || { sleep 5; rm -rf "$2"; GIT_LFS_SKIP_SMUDGE=1 timeout 600 git clone --depth 60 -b "$1" $URL "$2"; }
	[ "$(git -C "$2" rev-parse --short=7 HEAD)" = "$3" ] || echo "WARNING: $2 tip is $(git -C "$2" rev-parse --short=7 HEAD), expected $3"
}
clone dcd-v2-tests anisa-ndctl f1c2fb6
clone ndctl-part-1 ndctl-extents 6c8626d
for d in anisa-ndctl ndctl-extents; do
	( cd $d
	  [ -d build ] || meson setup build -Ddocs=disabled -Dasciidoctor=disabled -Dsystemd=disabled -Dtest=enabled -Ddestructive=enabled
	  meson compile -C build
	  ls -l build/ndctl/ndctl build/daxctl/daxctl build/cxl/cxl >/dev/null && [ -d build/test ] && echo "$d: built" )
done
# the extracted three-test script the chain runs first
cd $S/src/anisa-ndctl
f=test/cxl-dcd.sh; start=$(grep -n '^test_pre_existing_extents$' $f | cut -d: -f1); end=$(grep -n '^test_event_reporting$' $f | cut -d: -f1)
{ head -n $((start-1)) $f; printf 'test_pre_existing_extents\ntest_log_overflow_group\ntest_forced_release\n'; tail -n +$((end+1)) $f; } > test/cxl-dcd-new.sh
chmod +x test/cxl-dcd-new.sh; cp test/cxl-dcd-new.sh $S/infra-cxl-dcd-new.sh
echo "ndctl trees ready"

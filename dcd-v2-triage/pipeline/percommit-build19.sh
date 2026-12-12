#!/bin/bash
# Build every commit of the v2 series individually in its own worktree.
# For each commit: olddefconfig, W=1 bzImage+modules (incremental, ccache),
# cxl_test mock modules, checkpatch --strict, kernel-doc -none on touched files.
set -u
S=/tmp/claude-0/s/801040892204/scratchpad
WT=$S/src/linux-percommit
LOGDIR=$S/percommit-logs-squashed-r19
mkdir -p "$LOGDIR"
export CCACHE_DIR=$S/ccache
cd "$WT" || exit 1
SUMMARY=$LOGDIR/summary.txt
: > "$SUMMARY"
n=0
total=$(wc -l < $S/percommit-list-squashed19.txt)
while read -r c; do
	n=$((n+1))
	short=$(git -C $S/src/linux-fix log -1 --format='%h %s' "$c")
	tag=$(printf '%02d-%s' "$n" "$(git -C $S/src/linux-fix log -1 --format='%h' "$c")")
	echo "=== [$n/$total] $short" | tee -a "$SUMMARY"
	git checkout -q --detach "$c" || { echo "CHECKOUT FAIL" | tee -a "$SUMMARY"; continue; }
	cp $S/src/linux-build/.config .config
	make -s CC="ccache gcc" olddefconfig >/dev/null 2>&1
	start=$(date +%s)
	nice -n 10 make -j3 CC="ccache gcc" W=1 bzImage modules > "$LOGDIR/$tag.build.log" 2>&1
	brc=$?
	nice -n 10 make -j3 CC="ccache gcc" W=1 M=tools/testing/cxl > "$LOGDIR/$tag.cxltest.log" 2>&1
	trc=$?
	end=$(date +%s)
	# warnings/errors in the series' own files only
	warns=$(grep -E 'warning:|error:|Warning:' "$LOGDIR/$tag.build.log" "$LOGDIR/$tag.cxltest.log" | grep -E 'drivers/cxl|drivers/dax|tools/testing/cxl|include/cxl' | sort -u)
	nwarn=$(printf '%s' "$warns" | grep -c .)
	# checkpatch on the commit itself
	git -C $S/src/linux-fix format-patch -1 --stdout "$c" > "$LOGDIR/$tag.patch"
	./scripts/checkpatch.pl --strict --no-signoff --ignore FILE_PATH_CHANGES "$LOGDIR/$tag.patch" > "$LOGDIR/$tag.checkpatch.log" 2>&1
	cp_summary=$(grep -E '^total:' "$LOGDIR/$tag.checkpatch.log" | head -1)
	# kernel-doc on touched C/H files present at this commit
	files=$(git -C $S/src/linux-fix diff-tree --no-commit-id --name-only -r "$c" | grep -E '\.(c|h)$' | grep -E '^(drivers/cxl|drivers/dax|include/cxl|tools/testing/cxl)')
	kd=""
	for f in $files; do
		[ -f "$f" ] && kd+=$(./scripts/kernel-doc -none -Wall "$f" 2>&1)
	done
	printf '%s\n' "$kd" > "$LOGDIR/$tag.kerneldoc.log"
	nkd=$(printf '%s' "$kd" | grep -c .)
	echo "    build=$brc cxl_test=$trc warnings=$nwarn kernel-doc=$nkd time=$((end-start))s | $cp_summary" | tee -a "$SUMMARY"
	[ -n "$warns" ] && printf '%s\n' "$warns" | sed 's/^/    W: /' | tee -a "$SUMMARY"
done < $S/percommit-list-squashed19.txt
echo "ALL DONE" | tee -a "$SUMMARY"

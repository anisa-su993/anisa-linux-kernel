#!/bin/bash
# For every graft point reachable from squashed-r22 that the fork lacks, fetch its
# real parents (depth 1) and drop the graft once all parents are local, so the
# push walk reaches the commits the fork is missing.  Stops at commits the fork has.
cd /home/user/anisa-linux-kernel || exit 1
R=repos/anisa-su993/anisa-linux-kernel
declare -A forkhas
fork_has() { [ -n "${forkhas[$1]}" ] || { gh api $R/git/commits/$1 --jq .sha >/dev/null 2>&1 && forkhas[$1]=1 || forkhas[$1]=0; }; [ "${forkhas[$1]}" = 1 ]; }
round=0
while :; do
	round=$((round+1)); changed=0; fetched=0
	for b in $(git rev-list squashed-r22 | grep -Fxf .git/shallow); do
		fork_has $b && continue
		for p in $(git cat-file -p $b | awk '/^parent /{print $2} /^$/{exit}'); do
			git cat-file -e $p 2>/dev/null && continue
			ok=0; for try in 1 2 3; do timeout 600 git fetch -q --depth=1 https://github.com/torvalds/linux $p 2>/dev/null && { ok=1; break; }; sleep 5; done
			[ $ok = 1 ] || { echo "FETCH FAILED $p"; exit 1; }
			fetched=$((fetched+1)); changed=1
		done
	done
	keep=$(mktemp); pruned=0
	for b in $(cat .git/shallow); do
		all=1; for p in $(git cat-file -p $b | awk '/^parent /{print $2} /^$/{exit}'); do git cat-file -e $p 2>/dev/null || { all=0; break; }; done
		if [ $all = 1 ]; then pruned=$((pruned+1)); changed=1; else echo $b >> $keep; fi
	done
	mv $keep .git/shallow
	echo "round $round ($(date +%H:%M)): fetched $fetched, ungrafted $pruned, grafts left $(wc -l < .git/shallow)"
	[ $changed = 0 ] && break
	[ $round -ge 60 ] && { echo "giving up after 60 rounds"; break; }
done
echo "=== push"
git -c push.negotiate=false push --force-with-lease=dcd-dax-v2:9e9381633d50861a4152cfb485193ce8c25920ef origin squashed-r22:dcd-dax-v2 2>&1 | grep -v "^Enumerating\|^Counting\|^Compressing\|^Writing\|^Total\|Resolving" | tail -3
git -c push.negotiate=false push --force-with-lease=dcd-cxl-v2:142e4e6fac73e38c00355f135da82d10f4e3984c origin cxl-half-r22:dcd-cxl-v2 2>&1 | grep -v "^Enumerating\|^Counting\|^Compressing\|^Writing\|^Total\|Resolving" | tail -3
git ls-remote origin dcd-cxl-v2 dcd-dax-v2
echo "UNSHALLOW FIX2 DONE"

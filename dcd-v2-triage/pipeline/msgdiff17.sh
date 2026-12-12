#!/bin/bash
# Per position: tree diff and message diff between squashed-r16 and the r17 candidate ($1, default dcd-v2-squashed)
S=/tmp/claude-0/s/801040892204/scratchpad
cd $S/src/linux-fix || exit 1
NEW=${1:-dcd-v2-squashed}
mapfile -t OLD < <(git rev-list --reverse 6628e7d4c6..squashed-r16)
mapfile -t CUR < <(git rev-list --reverse 6628e7d4c6..$NEW)
[ ${#OLD[@]} -eq 30 ] && [ ${#CUR[@]} -eq 30 ] || { echo "count mismatch ${#OLD[@]} ${#CUR[@]}"; exit 1; }
for i in $(seq 0 29); do
	o=${OLD[$i]}; c=${CUR[$i]}
	so=$(git log -1 --format=%s $o); sc=$(git log -1 --format=%s $c)
	[ "$so" = "$sc" ] || echo "SUBJECT MISMATCH at $((i+1)): $so | $sc"
	tdiff=$(git diff --stat $o $c | tail -1)
	mdiff=$(diff <(git log -1 --format=%B $o) <(git log -1 --format=%B $c))
	auth=$(git log -1 --format='%an <%ae> / %cn <%ce>' $c)
	printf '=== %2d %s -> %s  %s\n    author/committer: %s\n' $((i+1)) "$(git rev-parse --short $o)" "$(git rev-parse --short $c)" "$sc" "$auth"
	[ -n "$tdiff" ] && echo "    TREE: $tdiff"
	if [ -n "$mdiff" ]; then echo "    MESSAGE DIFF:"; echo "$mdiff" | sed 's/^/      /'; fi
done

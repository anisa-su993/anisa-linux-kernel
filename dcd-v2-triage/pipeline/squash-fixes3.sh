#!/bin/bash
# Rebuild dcd-dax-v2 on its base with every review fix folded into the
# commit it belongs to.  r5: open items 13-18, 20, 21 and D15 on top of r4.
# r8/r9: D16 and the mock's side of it.  r10: A66 (a)+(b) in P11, P14, P16.
# r12: P16/P26 doc and changelog say the host panics when a group cannot be removed
# (the dax layer refuses only for capacity in use), r11 having dropped group->devs.
# r11: comments trimmed, mock input checks and the overlap warning dropped,
# devs[] preallocation dropped, alignment check moved into
# cxl_validate_extent(), one-line release-failure reports.
# r13: A93 reorder (see ORDER below), A97 shared_extn_seq.
# r14/r15: P04 lock comment says why the lock is taken (Anisa, 11 Dec).
# r16: P06 drops Alison's Reviewed-by (alignment rewritten after it), P20 gets a Changes
# item for the mock's overlap refusal (Anisa, 11 Dec).  ORDER is checked against the tag
# dcd-dax-v2-fetched: the dcd-dax-v2 branch now holds the rebuilt DAX half.
# r17: S9: the dax region holds its memdev and the teardown's Release DC and the
# existing-extent scan use the driver state under cxl_memdev_rwsem (pin-p*.py);
# changelog audit corrections (Anisa, 12 Dec).  r18: P05 refuses a tag group longer than
# the u16 seq_num can number (sweep #9; Anisa: "add the quick check").
# r19: P05 refuses a zero or wrapping length in its own right (A44, Alison).
# r20 (Anisa, 14 Dec): B.22 (P10 zero length), Sashiko r17 run: CXL #1, #18, #24-#28,
# #39, DAX #3, #5, #12, #15, #18, sweep D11, D35, D37; the .github commit (fetched 30)
# is left out of the series; the DAX half (positions 15-29, never posted) carries no
# Changes sections (strip-changes.py).
# r21 (Anisa, 14 Dec): a repeated tag is refused in the Add response (P10, P14);
# the release chain asks the dax layer first and invalidates once per region
# (P11 #15/#17, P16 D3); a recovered group that repeats held capacity is dropped
# (P12 #20); rst #26; mock D33; uuid changelog D13; the uncalled single-resource
# exports go (D1, D8).
set -e
export GIT_COMMITTER_NAME="Anisa Su" GIT_COMMITTER_EMAIL=anisa.su@samsung.com
S=/tmp/claude-0/s/907188311055/scratchpad
cd $S/src/linux-fix
BASE=6628e7d4c6
git checkout -q -B dcd-v2-squashed $BASE
append() {	# append <item text>: add a numbered item to HEAD's message
	git log -1 --format=%B | python3 $S/append-item.py "$1" > /tmp/msg.$$
	git commit -q --amend -F /tmp/msg.$$
}
msgrep() {	# msgrep <old-file> <new-file>: replace text in HEAD's message
	git log -1 --format=%B | python3 $S/msg-replace.py "$1" "$2" > /tmp/msg.$$
	git commit -q --amend -F /tmp/msg.$$
}
# r13 (A93): the CXL half comes first and is testable on its own: the cxl
# sysfs commits (22-25) and the cxl_test mock (27, 28) move ahead of the
# dax half (15-21, 26), the mock enabling DCD for itself until 29 enables
# it for every device.  Numbers are the dcd-dax-v2 positions.
ORDER="c7fc53e19b 42655f8f32 50958a965e d66ca320bc 41afc9c4c0 db86e459cf
de2bc6f0bd 23d0997523 07891867cd 84ca060427 566501830c f4261213b6
c494394485 fed1035b12
94723200d3 af6def4ba8 fcf7f90599 51836bc6c0 3b33c32966 fab680e613
ea1bb42bb2 464764309c 66284e4f2d 55167fbd80 7862aae181 60a68ce764
062989a234 77a0fd2d5c 181aa165aa"
# r20: fe11feccc8 (.github workflow) is not part of the series (open-items A12)
[ "$(echo $ORDER fe11feccc8 | tr ' ' '\n' | sort)" = "$(git rev-list $BASE..dcd-dax-v2-fetched | cut -c1-10 | sort)" ] || { echo "ORDER does not cover dcd-dax-v2"; exit 1; }
n=0
for c in $ORDER; do
	n=$((n+1))
	subj=$(git log -1 --format=%s $c)
	echo "=== pick $c $subj"
	if ! git cherry-pick --allow-empty $c; then
		case $c in
		ea1bb42bb2*)
			[ "$(git diff --name-only --diff-filter=U)" = drivers/cxl/core/mbox.c ] || { echo "UNEXPECTED CONFLICT at $c"; exit 1; }
			python3 $S/squash-gate-conflict.py --partial	# r11: the gate's comment block
			python3 $S/squash-p15b.py
			git add drivers/cxl/core/mbox.c
			GIT_EDITOR=true git cherry-pick --continue
			;;
		fcf7f90599*)
			[ "$(git diff --name-only --diff-filter=U)" = drivers/cxl/cxl.h ] || { echo "UNEXPECTED CONFLICT at $c"; exit 1; }
			python3 $S/squash-p24-conflict.py
			git add drivers/cxl/cxl.h
			GIT_EDITOR=true git cherry-pick --continue
			;;
		23d0997523*)	# the alignment gate moved out of mbox.c (r11)
			[ "$(git diff --name-only --diff-filter=U)" = drivers/cxl/core/mbox.c ] || { echo "UNEXPECTED CONFLICT at $c"; exit 1; }
			python3 $S/squash-gate-conflict.py
			git add drivers/cxl/core/mbox.c
			GIT_EDITOR=true git cherry-pick --continue
			;;
		566501830c*)	# r11: the gate; r17: cxlmd sits where extents_scanned is added
			[ "$(git diff --name-only --diff-filter=U | sort | tr '\n' ' ')" = "drivers/cxl/core/mbox.c drivers/cxl/cxl.h " ] || { echo "UNEXPECTED CONFLICT at $c"; exit 1; }
			python3 $S/squash-gate-conflict.py
			python3 $S/squash-pin-cxlh-conflict.py
			git add drivers/cxl/core/mbox.c drivers/cxl/cxl.h
			GIT_EDITOR=true git cherry-pick --continue
			;;
		c494394485*)	# r21: cxl_unlisted_group() lands next to the flush helper, gone since position 10
			[ "$(git diff --name-only --diff-filter=U | sort | tr '\n' ' ')" = "drivers/cxl/core/core.h drivers/cxl/core/extent.c " ] || { echo "UNEXPECTED CONFLICT at $c"; exit 1; }
			python3 $S/squash-p13-conflict.py
			git add drivers/cxl/core/core.h drivers/cxl/core/extent.c
			GIT_EDITOR=true git cherry-pick --continue
			;;
		464764309c*)	# r21: the release path was reshaped at position 10 (#15, D3)
			for f in $(git diff --name-only --diff-filter=U); do
				case $f in
				drivers/cxl/core/mbox.c|drivers/cxl/core/extent.c|drivers/dax/dax-private.h)
					git checkout HEAD -- $f ;;	# re-added by squash-p22-r21.py
				drivers/dax/cxl.c)	# the stub comment (reworded at 21 for D1) gives way to cxl_dax_group_rm()
					git checkout $c -- $f ;;
				*) echo "UNEXPECTED CONFLICT at $c: $f"; exit 1 ;;
				esac
			done
			GIT_EDITOR=true git cherry-pick --continue
			;;
		77a0fd2d5c*)	# r11: the Alignment bullet rewritten in P14
			[ "$(git diff --name-only --diff-filter=U)" = Documentation/driver-api/cxl/linux/cxl-driver.rst ] || { echo "UNEXPECTED CONFLICT at $c"; exit 1; }
			python3 $S/squash-p26-conflict.py
			git add Documentation/driver-api/cxl/linux/cxl-driver.rst
			GIT_EDITOR=true git cherry-pick --continue
			;;
		*) echo "CONFLICT at $c"; git status --short | head; exit 1 ;;
		esac
	fi
	case $c in
	c7fc53e19b*)
		git show $c -- Documentation/ABI/testing/debugfs-driver-habanalabs | git apply -R
		git add -A Documentation/ABI/testing/debugfs-driver-habanalabs
		git commit -q --amend --no-edit
		;;
	42655f8f32*)	# r17 audit: an undocumented linkage change
		append "cxl_dc_mode_parse() is static to port.c; nothing else uses it."
		;;
	50958a965e*)	# r17 audit: item 2 also covers the store_targetN() cleanup
		msgrep $S/msg-p03-item2-old.txt $S/msg-p03-item2-new.txt
		;;
	d66ca320bc*)	# P04: items 14, 15; r17 audit: "last" dropped, the empty Release DC
		python3 $S/squash-p04.py
		python3 $S/squash-p04-comment.py
		python3 $S/squash-p04-raw.py	# r20: DAX #18, CXL #1
		git add -A drivers/cxl/mem.c drivers/cxl/core/mbox.c
		git commit -q --amend --no-edit
		msgrep $S/msg-p04-item1-old.txt $S/msg-p04-item1-new.txt	# r21i: item 1 credit "(me)"
		append "The devres action that drops an open chain is registered in
cxl_mem_probe() after the steps that fail while the port topology is
still coming up, so that a probe retried later does not drop a chain
in flight (Sashiko)."
		append "The DC event log is drained after the Fatal, Failure, Warning and
Informational logs: the extents of a DC record take work, and a
fatal record must not wait for it (Sashiko)."
		append "An empty Release Dynamic Capacity command (invalid, CXL r4.0 Table
8-352) is refused by a single check at the top of
cxl_send_dc_response(). v1 refused it only when the response
allocation failed; Alison asked for the cnt == 0 path too."	# r21j
		append "The Add Dynamic Capacity Response and Release Dynamic Capacity
commands are refused on the RAW mailbox path, like Set Partition
Info: a raw release hands back DPA under a live mapping, and a raw
response accepts an offer the host never tracked (Sashiko)."
		append "The response payload, which can be as large as the mailbox payload,
is kvzalloc()ed (Sashiko)."
		;;
	41afc9c4c0*)
		python3 $S/squash-p06.py
		python3 $S/squash-p06b.py
		python3 $S/pin-p05.py .	# r17: the dax region holds its memdev
		python3 $S/squash-p06-cap.py	# r18: sweep #9
		python3 $S/squash-p05-zero.py	# r19: A44
		python3 $S/squash-p05-span.py	# r21e: the one-region rule is a Linux choice
		python3 $S/squash-p05-warn.py	# r21f: a spanning group is refused with a warning
		git add -A drivers/cxl/core/extent.c drivers/cxl/core/mbox.c drivers/cxl/cxl.h \
			drivers/cxl/core/region_dax.c drivers/cxl/core/memdev.c drivers/cxl/core/core.h
		git commit -q --amend --no-edit
		msgrep $S/msg-p06-item1-old.txt $S/msg-p06-item1-new.txt
		msgrep $S/msg-p06-item4-old.txt $S/msg-p06-item4-new.txt
		msgrep $S/msg-p06-item10-old.txt $S/msg-p06-item10-new.txt
		msgrep $S/msg-p06-item11-old.txt $S/msg-p06-item11-new.txt	# r19: A44
		msgrep $S/msg-p06-body-old.txt $S/msg-p06-body-new.txt
		msgrep $S/msg-p06-body2-old.txt $S/msg-p06-body2-new.txt
		msgrep $S/msg-p05-span-old.txt $S/msg-p05-span-new.txt	# r21e
		append "A duplicate or overlapping extent is also caught when its
counterpart is earlier in the same chain, not only when it is
already online (Sashiko, Alison Schofield)."
		append "A Release DC that fails, after a group could not be onlined or
at region teardown, is reported at error level, because the device
goes on counting that capacity as the host's; the host does not
retry it.  The release of a group that fails to online is staged
before the online is attempted, as a failed online frees the group
(Richard Cheng)."
		append "cxl_build_tag_group() refuses a group of more than 65536 extents, the
most the u16 seq_num can number, instead of wrapping the position
into the duplicate-seq_num warning (Sashiko)."
		append "A tag group whose extents resolve to two regions is refused with a
warning that names both regions, instead of silently (Anisa)."
		;;
	db86e459cf*)	# P07: item 16
		git checkout -q HEAD~1 -- drivers/cxl/core/mbox.c
		python3 $S/squash-p07b.py
		git add -A drivers/cxl/core/mbox.c drivers/cxl/core/extent.c
		git commit -q --amend --no-edit
		msgrep $S/msg-p07-old.txt $S/msg-p07-new.txt
		msgrep $S/msg-p07-old2.txt $S/msg-p07-new2.txt
		append "Alignment is judged on the host physical address the dax region
maps, not on the DPA: a decoder whose HPA and DPA bases differ by
a fraction of PMD_SIZE (an arm64 64K kernel, a DC partition at an
odd multiple of 256M) would otherwise refuse mappable extents and
pass unmappable ones (Sashiko).  The check is made in
cxl_validate_extent(), which holds the decoder the HPA comes from,
instead of in a group-wide gate of its own."
		git log -1 --format=%B | grep -v '^Reviewed-by: Alison Schofield' > /tmp/msg.$$
		git commit -q --amend -F /tmp/msg.$$
		;;
	de2bc6f0bd*)	# r19: the length check uses the dev local this commit adds
		python3 $S/squash-p08-dev.py
		git add -A drivers/cxl/core/extent.c
		git commit -q --amend --no-edit
		;;
	23d0997523*)	# r21e: the one-region rule is a Linux choice
		msgrep $S/msg-p08-span-old.txt $S/msg-p08-span-new.txt
		;;
	07891867cd*)	# r21: a repeated tag is refused in the Add response
		python3 $S/squash-p09-tagcheck.py
		python3 $S/squash-p09-warn.py	# r21l: CXL #12, one warning
		git add -A drivers/cxl/core/extent.c drivers/cxl/core/core.h drivers/cxl/core/mbox.c
		git commit -q --amend --no-edit
		msgrep $S/msg-p09-body-old.txt $S/msg-p09-body-new.txt
		msgrep $S/msg-p09-body2-old.txt $S/msg-p09-body2-new.txt
		msgrep $S/msg-p09-item1-old.txt $S/msg-p09-item1-new.txt
		;;
	84ca060427*)
		python3 $S/squash-p11.py
		python3 $S/squash-p11b.py
		python3 $S/pin-p10.py .	# r17: match groups by the recorded memdev
		python3 $S/squash-p10-zero.py	# r20: B.22, CXL #1
		python3 $S/squash-p10-flush.py	# r21: CXL #15, #17
		python3 $S/squash-p10-stub.py .	# r21h: CONFIG_CXL_REGION=n stub (Sashiko r21f CXL #13)
		git add -A drivers/cxl/core/extent.c drivers/cxl/core/mbox.c drivers/cxl/core/core.h
		git commit -q --amend --no-edit
		msgrep $S/msg-p11-item1-old.txt $S/msg-p11-item1-new.txt	# r17 audit
		msgrep $S/msg-p11-item3-old.txt $S/msg-p11-item3-new.txt	# r17 audit
		msgrep $S/msg-p10-item1-old.txt $S/msg-p10-item1-new.txt	# r21
		msgrep $S/msg-p10-item3-old.txt $S/msg-p10-item3-new.txt	# r21
		msgrep $S/msg-p10-dax-old.txt $S/msg-p10-dax-new.txt	# r21b: DAX check paragraph
		append "A zero-length or wrapped release record is refused and held with a
warning, instead of being acknowledged to the device as capacity
the host does not own (Sashiko, Alison Schofield)."
		append "The Release DC for a chain is allocated before any of its groups
is torn down, so the host cannot fail the command itself once
capacity is gone, and a command the device refuses is reported at
error level: the device still counts that capacity as the host's
until the FM releases it again or the dax region is re-bound
(Alison Schofield)."
		append "The Release Dynamic Capacity payload is kvzalloc()ed, like the Add
response (Sashiko)."
		append "The groups a chain names are resolved before any is torn down, and
a region's cached lines are invalidated once for all of the chain's
groups there, not once per group; cxl_queue_group_release() and
cxl_flush_rm_tag_group() are gone (Sashiko)."
		append "cxl_region_invalidate_memregion() gets a CONFIG_CXL_REGION=n stub:
mbox.o is built either way and did not compile without one
(Sashiko)."
		;;
	566501830c*)
		python3 $S/squash-p12.py
		python3 $S/squash-p12b.py
		python3 $S/squash-p12c.py
		python3 $S/pin-p11.py .	# r17: the scan holds cxl_memdev_rwsem
		python3 $S/squash-p11-err.py	# r20: CXL #18
		python3 $S/squash-p11-drop.py	# r21: CXL #20
		python3 $S/squash-p11-span.py	# r21e: the outside-extents comment
		git add -A drivers/cxl/core/extent.c drivers/cxl/core/mbox.c drivers/cxl/core/region_dax.c
		git commit -q --amend --no-edit
		msgrep $S/msg-p11-recov-old.txt $S/msg-p11-recov-new.txt	# r21
		msgrep $S/msg-p11-async-old.txt $S/msg-p11-async-new.txt	# r21d: one sentence, the devres text dropped
		msgrep $S/msg-p11-title-old.txt $S/msg-p11-title-new.txt	# r21d: title
		msgrep $S/msg-p11-span-old.txt $S/msg-p11-span-new.txt	# r21e
		msgrep $S/msg-p12-item6-old.txt $S/msg-p12-item6-new.txt
		msgrep $S/msg-p12-item2-old.txt $S/msg-p12-item2-new.txt
		msgrep $S/msg-p12-body-old.txt $S/msg-p12-body-new.txt
		msgrep $S/msg-p12-body3-old.txt $S/msg-p12-body3-new.txt	# r17 audit
		append "The scan holds cxl_memdev_rwsem and recovers nothing if the memdev's
driver state is already gone: an admin's detach clears the decoder's
region without waiting for the probe, and the memdev's removal waits
only for an attached decoder, so the memdev can be deleted mid-scan
(Sashiko)."
		append "The dax region probe says why it refuses a host without cache
invalidation support; the failure used to be logged at debug level
only, by the driver core (Sashiko)."
		append "A recovered group that repeats a tag or a range the host already
holds is dropped with an error instead of being released back: the
Release DC would name capacity in use (Sashiko)."
		;;
	c494394485*)	# P13: item 13a
		python3 $S/squash-p13.py
		python3 $S/pin-p13.py .	# r17: match groups by the recorded memdev
		git add -A drivers/cxl/core/mbox.c drivers/cxl/core/extent.c
		git commit -q --amend --no-edit
		# r21k: no item for the open-chain drop; the commit is new in v2
		;;
	fed1035b12*)
		python3 $S/squash-p14.py
		python3 $S/squash-p14b.py
		python3 $S/squash-p14c.py
		python3 $S/squash-p14-forced.py	# r17 audit: a forced release panics at this point
		python3 $S/squash-p14-docs.py	# r20: CXL #24-#26
		python3 $S/squash-p14-r21.py	# r21: tag rule, #26, #15, #20
		python3 $S/squash-p14-span.py	# r21e: the one-region rule is a Linux choice
		python3 $S/squash-p14-recovery.py	# r21g: Recovering Extents section (A88)
		git add -A Documentation/driver-api/cxl/linux/cxl-driver.rst
		git commit -q --amend --no-edit
		msgrep $S/msg-p14-item5-old.txt $S/msg-p14-item5-new.txt	# r17 audit
		msgrep $S/msg-p14-item6-old.txt $S/msg-p14-item6-new.txt	# r17 audit
		append "What happens when a Release Dynamic Capacity command sent by the
host fails, and how that capacity is recovered, is described
(Richard Cheng)."
		append "The release section says the chain's response is allocated before
any group is torn down and that a refused one is reported (Alison
Schofield)."
		append "The chain-refusal list names a Dynamic Capacity Event Log overflow;
the teardown text says a region whose memdev was deleted drops its
groups without a Release Dynamic Capacity command and that a missing
platform invalidation is what gets reported; the release rules say a
record for part of a held extent names the whole of it (Sashiko)."
		append "The tag rule is checked before the Add response; a Region
Configuration Updated record does not drop a chain; the invalidation
is once per region for a release chain; a recovered group that
repeats held capacity is dropped (Sashiko)."
		append "The existing-extent scan and the recovery of a failed release have
a section of their own, Recovering Extents, between Accepting and
Releasing, which the cross-references name (Alison Schofield)."
		;;
	ea1bb42bb2*)
		python3 $S/squash-p15.py
		python3 $S/squash-p21-export.py	# r21: D1
		git add -A drivers/dax/bus.c drivers/dax/dax-private.h drivers/dax/cxl.c
		git commit -q --amend --no-edit
		;;
	464764309c*)	# P16: items 13b, 17
		python3 $S/squash-p16.py
		python3 $S/squash-p22-r21.py	# r21: replaces squash-p16b.py and squash-p16-resync.py; D3, #15, D8
		python3 $S/squash-p16-forced.py	# r17 audit: the clause returns here
		git add -A drivers/dax/bus.c drivers/dax/dax-private.h drivers/dax/cxl.c drivers/cxl/core/mbox.c drivers/cxl/core/core.h drivers/cxl/core/extent.c drivers/cxl/cxl.h Documentation/driver-api/cxl/linux/cxl-driver.rst
		git commit -q --amend --no-edit
		msgrep $S/msg-p16-old.txt $S/msg-p16-new.txt
		msgrep $S/msg-p22-body-old.txt $S/msg-p22-body-new.txt	# r21: D3
		;;
	66284e4f2d*)
		python3 $S/squash-p17.py
		git add -A drivers/dax/bus.c
		git commit -q --amend --no-edit
		;;
	7862aae181*)	# r17 audit: @parent came with the earlier resize commit
		python3 $S/squash-p19-alloc.py	# r20: D11
		git add -A drivers/dax/bus.c
		git commit -q --amend --no-edit
		msgrep $S/msg-p19-body-old.txt $S/msg-p19-body-new.txt
		msgrep $S/msg-p19-body2-old.txt $S/msg-p19-body2-new.txt	# r20: D11
		;;
	55167fbd80*)	# r20: DAX #12
		python3 $S/squash-p18-date.py
		git add -A Documentation/ABI/testing/sysfs-bus-dax
		git commit -q --amend --no-edit
		;;
	60a68ce764*)	# r21: D13 (the align attribute)
		msgrep $S/msg-p26-align-old.txt $S/msg-p26-align-new.txt
		python3 $S/squash-p20.py
		python3 $S/squash-p20-abi.py	# r17 audit
		python3 $S/squash-p20-claim.py	# r20: DAX #15, D11 call sites
		git add -A drivers/dax/bus.c Documentation/ABI/testing/sysfs-bus-dax
		git commit -q --amend --no-edit
		msgrep $S/msg-p20-body-old.txt $S/msg-p20-body-new.txt
		;;
	062989a234*)	# P21: item 18
		python3 $S/squash-p21.py
		git add -A drivers/dax/fsdev.c
		git commit -q --amend --no-edit
		msgrep $S/msg-p21-old.txt $S/msg-p21-new.txt
		msgrep $S/msg-p21-body-old.txt $S/msg-p21-body-new.txt	# r17 audit
		;;
	af6def4ba8*)	# A97: the attribute is spelled like the struct field
		python3 $S/squash-a97.py
		python3 $S/pin-p16.py .	# r17: the memdev through the recorded one
		python3 $S/squash-p16-share.py	# r20: CXL #28
		git add -A drivers/cxl/core/extent.c Documentation/ABI/testing/sysfs-bus-cxl
		git commit -q --amend --no-edit
		msgrep $S/msg-a97-old.txt $S/msg-a97-new.txt
		msgrep $S/msg-a97-old2.txt $S/msg-a97-new2.txt
		;;
	51836bc6c0*)	# r17 audit: the shareable spelling of the files, KernelVersion of the entry
		python3 $S/squash-p18-abi.py
		git add -A Documentation/ABI/testing/sysfs-bus-cxl
		git commit -q --amend --no-edit
		;;
	94723200d3*)	# sysfs: D15, D16
		python3 $S/squash-p22.py
		python3 $S/squash-p22b.py
		python3 $S/squash-p22-lock.py	# r20: CXL #27
		python3 $S/squash-p15-comment.py	# r21l: CXL #24
		git add -A drivers/cxl/pci.c include/cxl/cxl.h drivers/cxl/core/cdat.c \
			drivers/cxl/core/memdev.c Documentation/ABI/testing/sysfs-bus-cxl
		git commit -q --amend --no-edit
		;;
	77a0fd2d5c*)	# P26: item 20 and the forced release
		python3 $S/squash-p26.py
		python3 $S/squash-p28-r21.py	# r21: D3, #15
		git add -A Documentation/driver-api/cxl/linux/dax-driver.rst
		git commit -q --amend --no-edit
		;;
	fab680e613*)	# mock2: item 21 and the forced-release test
		python3 $S/squash-mock.py
		python3 $S/squash-mock2b.py
		python3 $S/squash-mock2c.py
		python3 $S/squash-mock-enable.py
		python3 $S/squash-mock-r20.py	# r20: CXL #39, D35, D37
		python3 $S/squash-mock-r21.py	# r21: D33
		python3 $S/squash-p20-small.py	# r21l: CXL #29, #34
		git add -A tools/testing/cxl/test/mem.c tools/testing/cxl/test/cxl.c
		git commit -q --amend --no-edit
		msgrep $S/msg-mock-body-old.txt $S/msg-mock-body-new.txt	# r17 audit: the optional fields
		msgrep $S/msg-p20-fixture-old.txt $S/msg-p20-fixture-new.txt	# r21l: CXL #33, the shareable fixture
		# r20: positions 15-29 were never posted and carry no Changes section (the
		# r16-r20 items this case appended are in ../logs/changes-dax-half-r19.txt)
		;;
	181aa165aa*)	# P29: the mock no longer forces the flag (r13)
		python3 $S/squash-p29.py
		git add -A tools/testing/cxl/test/mem.c
		git commit -q --amend --no-edit
		msgrep $S/msg-p29-old.txt $S/msg-p29-new.txt
		;;
	esac
	if [ $n -ge 15 ]; then	# r20: the DAX half carries no Changes section
		git log -1 --format=%B | python3 $S/strip-changes.py > /tmp/msg.$$
		git commit -q --amend -F /tmp/msg.$$
	fi
done
rm -f /tmp/msg.$$
# r21d (Anisa, 14 Dec): one space after a period in every message of the series
git filter-branch -f --msg-filter "python3 $S/msg-single-space.py" $BASE..HEAD
echo "SQUASH DONE: $(git rev-parse --short HEAD)"
git diff --stat squashed-r20 HEAD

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
set -e
export GIT_COMMITTER_NAME="Anisa Su" GIT_COMMITTER_EMAIL=anisa.su@samsung.com
S=/tmp/claude-0/s/801040892204/scratchpad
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
062989a234 77a0fd2d5c 181aa165aa fe11feccc8"
[ "$(echo $ORDER | tr ' ' '\n' | sort)" = "$(git rev-list $BASE..dcd-dax-v2-fetched | cut -c1-10 | sort)" ] || { echo "ORDER does not cover dcd-dax-v2"; exit 1; }
for c in $ORDER; do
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
		git add -A drivers/cxl/mem.c drivers/cxl/core/mbox.c
		git commit -q --amend --no-edit
		append "The devres action that drops an open chain is registered in
cxl_mem_probe() after the steps that fail while the port topology is
still coming up, so that a probe retried later does not drop a chain
in flight (Sashiko)."
		append "The DC event log is drained after the Fatal, Failure, Warning and
Informational logs: the extents of a DC record take work, and a
fatal record must not wait for it (Sashiko)."
		append "cxl_send_dc_response() sends no Release Dynamic Capacity command for
an empty extent list: an empty one is invalid (CXL r4.0 Table 8-352)."
		;;
	41afc9c4c0*)
		python3 $S/squash-p06.py
		python3 $S/squash-p06b.py
		python3 $S/pin-p05.py .	# r17: the dax region holds its memdev
		python3 $S/squash-p06-cap.py	# r18: sweep #9
		python3 $S/squash-p05-zero.py	# r19: A44
		git add -A drivers/cxl/core/extent.c drivers/cxl/core/mbox.c drivers/cxl/cxl.h \
			drivers/cxl/core/region_dax.c drivers/cxl/core/memdev.c drivers/cxl/core/core.h
		git commit -q --amend --no-edit
		msgrep $S/msg-p06-item1-old.txt $S/msg-p06-item1-new.txt
		msgrep $S/msg-p06-item4-old.txt $S/msg-p06-item4-new.txt
		msgrep $S/msg-p06-item10-old.txt $S/msg-p06-item10-new.txt
		msgrep $S/msg-p06-item11-old.txt $S/msg-p06-item11-new.txt	# r19: A44
		msgrep $S/msg-p06-body-old.txt $S/msg-p06-body-new.txt
		msgrep $S/msg-p06-body2-old.txt $S/msg-p06-body2-new.txt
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
	84ca060427*)
		python3 $S/squash-p11.py
		python3 $S/squash-p11b.py
		python3 $S/pin-p10.py .	# r17: match groups by the recorded memdev
		git add -A drivers/cxl/core/extent.c drivers/cxl/core/mbox.c
		git commit -q --amend --no-edit
		msgrep $S/msg-p11-item1-old.txt $S/msg-p11-item1-new.txt	# r17 audit
		msgrep $S/msg-p11-item3-old.txt $S/msg-p11-item3-new.txt	# r17 audit
		append "A zero-length or wrapped release record is refused and held with a
warning, instead of being acknowledged to the device as capacity
the host does not own (Sashiko, Alison Schofield)."
		append "The Release DC for a chain is allocated before any of its groups
is torn down, so the host cannot fail the command itself once
capacity is gone, and a command the device refuses is reported at
error level: the device still counts that capacity as the host's
until the FM releases it again or the dax region is re-bound
(Alison Schofield)."
		;;
	566501830c*)
		python3 $S/squash-p12.py
		python3 $S/squash-p12b.py
		python3 $S/squash-p12c.py
		python3 $S/pin-p11.py .	# r17: the scan holds cxl_memdev_rwsem
		git add -A drivers/cxl/core/extent.c drivers/cxl/core/mbox.c drivers/cxl/core/region_dax.c
		git commit -q --amend --no-edit
		msgrep $S/msg-p12-item6-old.txt $S/msg-p12-item6-new.txt
		msgrep $S/msg-p12-item2-old.txt $S/msg-p12-item2-new.txt
		msgrep $S/msg-p12-body-old.txt $S/msg-p12-body-new.txt
		msgrep $S/msg-p12-body3-old.txt $S/msg-p12-body3-new.txt	# r17 audit
		append "The scan holds cxl_memdev_rwsem and recovers nothing if the memdev's
driver state is already gone: an admin's detach clears the decoder's
region without waiting for the probe, and the memdev's removal waits
only for an attached decoder, so the memdev can be deleted mid-scan
(Sashiko)."
		;;
	c494394485*)	# P13: item 13a
		python3 $S/squash-p13.py
		python3 $S/pin-p13.py .	# r17: match groups by the recorded memdev
		git add -A drivers/cxl/core/mbox.c drivers/cxl/core/extent.c
		git commit -q --amend --no-edit
		append "A chain left open by the lost records is dropped before the extent
list is read, so that the next record does not join it (Sashiko)."
		;;
	fed1035b12*)
		python3 $S/squash-p14.py
		python3 $S/squash-p14b.py
		python3 $S/squash-p14c.py
		python3 $S/squash-p14-forced.py	# r17 audit: a forced release panics at this point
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
		;;
	ea1bb42bb2*)
		python3 $S/squash-p15.py
		git add -A drivers/dax/bus.c
		git commit -q --amend --no-edit
		append "kernel-doc for dax_region_add_resources() describes its parameters
and return value (W=1 build warnings, Sashiko)."
		;;
	464764309c*)	# P16: items 13b, 17
		python3 $S/squash-p16.py
		python3 $S/squash-p16b.py
		python3 $S/squash-p16-forced.py	# r17 audit: the clause returns here
		git add -A drivers/dax/bus.c drivers/dax/cxl.c drivers/cxl/core/mbox.c drivers/cxl/core/core.h drivers/cxl/core/extent.c drivers/cxl/cxl.h Documentation/driver-api/cxl/linux/cxl-driver.rst
		git commit -q --amend --no-edit
		msgrep $S/msg-p16-old.txt $S/msg-p16-new.txt
		msgrep $S/msg-p16-item1-old.txt $S/msg-p16-item1-new.txt
		msgrep $S/msg-p16-item1b-old.txt $S/msg-p16-item1b-new.txt	# r17 audit
		append "kernel-doc for dax_region_rm_resources() describes its parameters
and return value (W=1 build warnings, Sashiko)."
		append "The resync after a log overflow returns the still-listed members of
a group it gives up with a Release Dynamic Capacity command, as a
release of any member releases the group, reports a release that
fails instead of stopping at it, and goes on to the next group
(Sashiko, D6/D7)."
		append "cxl_flush_rm_tag_group() takes a forced flag: a forced release
reports a failed cache invalidation and goes on, as the device no
longer offers the capacity, where a device-initiated release holds
the group for retry."
		;;
	66284e4f2d*)
		python3 $S/squash-p17.py
		git add -A drivers/dax/bus.c
		git commit -q --amend --no-edit
		;;
	7862aae181*)	# r17 audit: @parent came with the earlier resize commit
		msgrep $S/msg-p19-body-old.txt $S/msg-p19-body-new.txt
		;;
	60a68ce764*)
		python3 $S/squash-p20.py
		python3 $S/squash-p20-abi.py	# r17 audit
		git add -A drivers/dax/bus.c Documentation/ABI/testing/sysfs-bus-dax
		git commit -q --amend --no-edit
		msgrep $S/msg-p20-body-old.txt $S/msg-p20-body-new.txt
		append "The uuid ABI entry says the attribute is read-only on devices outside
a DC region, where it promised -EOPNOTSUPP for a write the file mode
refuses first."
		append "A tagged claim that fails part-way also unregisters the mapping
devices of the ranges it rolls back, as dev_dax_shrink() does; they
used to outlive their ranges and index freed ranges[] entries
(Sashiko)."
		;;
	062989a234*)	# P21: item 18
		python3 $S/squash-p21.py
		git add -A drivers/dax/fsdev.c
		git commit -q --amend --no-edit
		msgrep $S/msg-p21-old.txt $S/msg-p21-new.txt
		msgrep $S/msg-p21-body-old.txt $S/msg-p21-body-new.txt	# r17 audit
		append "The fsdev character device refuses writable opens of read-only
capacity like the dax device does; a filesystem writing through the
dax_device itself is out of its reach and is told so (Sashiko)."
		;;
	af6def4ba8*)	# A97: the attribute is spelled like the struct field
		python3 $S/squash-a97.py
		python3 $S/pin-p16.py .	# r17: the memdev through the recorded one
		git add -A drivers/cxl/core/extent.c Documentation/ABI/testing/sysfs-bus-cxl
		git commit -q --amend --no-edit
		msgrep $S/msg-a97-old.txt $S/msg-a97-new.txt
		msgrep $S/msg-a97-old2.txt $S/msg-a97-new2.txt
		msgrep $S/msg-a97-item2-old.txt $S/msg-a97-item2-new.txt
		append "The attribute is spelled shared_extn_seq, like the struct field and
the trace event (Alison Schofield)."
		;;
	51836bc6c0*)	# r17 audit: the shareable spelling of the files, KernelVersion of the entry
		python3 $S/squash-p18-abi.py
		git add -A Documentation/ABI/testing/sysfs-bus-cxl
		git commit -q --amend --no-edit
		append "The files are create_dynamic_ram_shareable_region and
create_dynamic_ram_shareable_ro_region, spelled like the decoder mode
selectors (Jonathan Cameron)."
		append "The ABI entry dates the create_dynamic_ram*_region files v7.5, like
the series' other new entries."
		;;
	94723200d3*)	# sysfs: D15, D16
		python3 $S/squash-p22.py
		python3 $S/squash-p22b.py
		git add -A drivers/cxl/pci.c include/cxl/cxl.h drivers/cxl/core/cdat.c \
			drivers/cxl/core/memdev.c Documentation/ABI/testing/sysfs-bus-cxl
		git commit -q --amend --no-edit
		append "The dynamic_ram_1 group is re-evaluated when cxl_event_config()
disables DCD, which runs after the memdev registers; the group used
to stay visible on a device whose DC event log cannot be serviced
(Sashiko)."
		append "shareable and read_only are absent until the partition's CDAT DSMAS
entry has been applied, as qos_class is while it has no value; they
used to read 0 between memdev registration and the endpoint probe
(Sashiko)."
		;;
	77a0fd2d5c*)	# P26: item 20 and the forced release
		python3 $S/squash-p26.py
		git add -A Documentation/driver-api/cxl/linux/dax-driver.rst
		git commit -q --amend --no-edit
		append "dax-driver.rst now matches the code: the tag group holds its members
and is their parent, the DAX layer is given a group with one
all-or-none dax_region_add_resources() call and asked before the
group is removed, a claimed group is kept whole until its DAX
device is destroyed, and a uuid write on a non-DC device fails at
open with EACCES rather than with -EOPNOTSUPP (Sashiko)."
		append "What a forced release, and capacity missing after a log overflow,
mean for the DAX layer is stated."
		;;
	fab680e613*)	# mock2: item 21 and the forced-release test
		python3 $S/squash-mock.py
		python3 $S/squash-mock2b.py
		python3 $S/squash-mock2c.py
		python3 $S/squash-mock-enable.py
		git add -A tools/testing/cxl/test/mem.c tools/testing/cxl/test/cxl.c
		git commit -q --amend --no-edit
		msgrep $S/msg-mock-body-old.txt $S/msg-mock-body-new.txt	# r17 audit: the optional fields
		append "The mock enables DCD for its own devices, ahead of the commit that
enables it for every device once the dax plumbing is in place, so
that the extent handling can be tested at this point of the series."
		append "The mock refuses an Add Dynamic Capacity Response entry that
overlaps an extent it already lists as accepted, by an earlier
response or earlier in the same one, as a device does (Invalid
Physical Address, CXL r4.0 8.2.10.9.9.3), so that the host-side
duplicate checks can be tested against it (Sashiko)."
		append "The mock CDAT parser marks the DC partition's DSMAS flags as applied,
as cxl_memdev_apply_dsmas() does, so shareable and read_only are
visible under cxl_test."
		append "Extent bookkeeping is allocated plainly and freed when the extent
leaves the mock and at unbind, instead of being left to devres,
which freed it before the memdev went away (Sashiko)."
		append "Get DC Extent List returns no more extents than the output payload
holds and sets size_out; a Release Dynamic Capacity that names an
extent the host does not hold fails as a whole, as Invalid Physical
Address, instead of being ignored (Sashiko)."
		append "A forced delete also drops the extent from the accepted list, as a
device that took capacity back no longer lists it; the host's
re-read of the list then sees it gone."
		;;
	181aa165aa*)	# P29: the mock no longer forces the flag (r13)
		python3 $S/squash-p29.py
		git add -A tools/testing/cxl/test/mem.c
		git commit -q --amend --no-edit
		msgrep $S/msg-p29-old.txt $S/msg-p29-new.txt
		;;
	esac
done
rm -f /tmp/msg.$$
echo "SQUASH DONE: $(git rev-parse --short HEAD)"
git diff --stat squashed-r18 HEAD

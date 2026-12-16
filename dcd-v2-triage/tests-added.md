# Tests added in this round

Patches for the two test repositories are in patches/ (this session could only push to the
kernel repository).  The ndctl patch is authored as Anisa; adjust before posting.

## ndctl, test/cxl-dcd.sh (anisa-ndctl branch dcd-v8 + patches/0001-cxl-test-cover-in-chain-...patch + patches/0002-cxl-test-cover-a-forced-release-...patch; patches/0003-cxl-lib-read-the-extent-s-shared_extn_seq-...patch is the A97 libcxl path fix)

Runs under cxl_test.  New helpers `dmesg_count()` / `check_dmesg_logged()` assert that an action
logged a specific kernel message (the suite was state-only before; both bugs below leave the
same end state as the fixed kernel in some shapes, so the message is the discriminator).

1. test_reject_chain_duplicate - "duplicate extents inside one More-chain drop their group"
   - same tag: base (More=1) + its second quarter (More=0) -> 0 extents, kernel logs
     "already accepted; dropping group", the tag cannot be claimed;
   - two tags: base tag_a (More=1) + an extent overlapping its second half under tag_b
     -> 1 extent (tag_a), tag_b cannot be claimed, tag_a can (the overlap is refused
     silently, as in v2; r5-r10 logged it and the test grepped for the line, both dropped
     in r11).
   Result: FAILS on dcd-dax-v2 as fetched (the group was dropped only because the mock, now
   strict, refused the Add response), PASSES on the delivered branch.
2. test_zero_length_release - "zero-length release record is refused"
   - one extent under tag_a; a Release record of length 0 strictly inside it -> extent still
     present, kernel logs "names no owned extent; holding for retry", the tag is still
     claimable, a proper release afterwards works.
   Result: FAILS on dcd-dax-v2 as fetched (the group is released), PASSES on the delivered
   branch.  (Logs: logs/ndctl-zero-length-before-fix.log, logs/ndctl-new-tests-after-fix.log.)

3. test_group_spanning_regions - "tag group with an extent in each of two regions is dropped"
   - two regions split the DC partition; one More-chain under tag_a with an extent in each
     half -> neither region surfaces an extent, the tag cannot be claimed in either; the same
     two extents offered as two single-extent groups (tag_a, tag_b) are accepted, then
     released (S10/A32/A52: a tag group is confined to one region).  Added because the QEMU
     harness cannot build this shape (below).
   Result: PASSES on the delivered branch as part of the full suite (logs/ndctl-cxl-dcd-squashed.log, 36 tests, CXL_DCD_EXIT=0).

4. test_log_overflow_group - "a group that lost a member to a log overflow is returned whole"
   (patches/0002-cxl-test-cover-a-forced-release-...patch, r5)
   - one tagged group of two extents; `dc_lose_extent` drops one member unreported -> the
     region shows 0 extents (the host re-read the list and dropped the group) and both ranges
     can be offered again, which the mock only allows once the host returned the surviving
     member with a Release DC; then a normal release of the re-added group.
5. test_forced_release - "Forced Capacity Release" (same patch, r5; new helper
   force_remove_extent() writes the mock's dc_force_del_extent)
   - an unclaimed untagged extent is force-released: 0 extents, the range can be offered and
     released again;
   - one member of a two-extent tagged group is force-released: 0 extents, both ranges can be
     offered again (the surviving member went back with a Release DC), then a normal release.
   Both pass on the delivered branch (build-and-tests.md section 2, r5 rows); neither can pass
   on dcd-dax-v2 as fetched, where the mock keeps a force-deleted extent in its accepted list
   and the host answers a forced release with a Release DC the device refuses.

The first two are wired into the main sequence after test_reject_duplicate, the third after
test_two_regions, the last two after test_log_overflow.  The whole cxl-dcd.sh suite passes on the delivered branch
(logs/ndctl-cxl-dcd-squashed.log).

Not covered by a new test: the r10 release-path change (A66, fixes-squashed.md 9).  The
cxl_test mock cannot be made to refuse a well-formed Release DC for extents it holds, and the
payload allocation failure it guards against is not injectable; the 35 existing test
functions exercise the unchanged success path (the chain's single Release DC, More-chained
when long) and pass on r10 (build-and-tests.md section 2).

The ndctl suite already covers the dax-driver readiness gate (A38/P12) with
`modprobe -r dax_cxl` in test_driver_tear_down / test_driver_bring_up ("no driver inject
refused"), which is why the QEMU t10 suite below was dropped.

## ndctl, extent-only branch ndctl-part-1 (pushed to anisa-ndctl; patches/ndctl-extents/0001-0005, 11 Dec, A93)

15 Dec: ndctl-part-1 (3757957 after the 16 Dec doc/whitespace fixes; 723a6d1 after the message clean-up
in HANDOFF.md; b7e641b before) and ndctl-part-2 (4baf1f0; 44f2870 and 02a6731 before) = part-1 + "daxctl: Add --uuid option"
+ "cxl/test: Add Dynamic Capacity DAX device tests", replacing dcd-v2-tests) are on upstream
pmem/ndctl pending (v86); the series' libcxl symbols are in a new LIBCXL_14 section.  The
section above describes the dcd-v2-tests layout before the split; HANDOFF.md has the current one.

Each of the 5 commits builds on its own with meson, no warnings (logs/ndctl-part-1-percommit.txt);
the 6 commits of the cleaned-up series likewise (logs/ndctl-percommit-r3.txt).

For the CXL half of the series on its own (tag cxl-half-r13, position 20).  Four libcxl/cxl
commits (Ira's three of dcd-v8 with Anisa's fixes folded in, libcxl reading `shared_extn_seq`, and
the partition-kind selector), then "cxl/test: Add Dynamic
Capacity extent tests": dcd-v8's test/cxl-dcd.sh without anything that needs a DAX device or a
forced release.  18 tests: test_pre_existing_extents (listing and release of the two mock
fixtures), test_untagged_extents_not_grouped, test_shared_extent_inject, test_seq_integrity_gap
(now: the gapped group is refused, "must be dense 0..n-1" logged), test_cross_more_uniqueness,
test_alignment_rejection, test_destroy_region_without_extent_removal, test_reject_overlapping,
test_reject_duplicate, test_reject_chain_duplicate, test_zero_length_release,
test_group_all_or_nothing, test_shared_group_all_or_nothing, test_two_regions,
test_group_spanning_regions, test_more_bit, test_driver_reload (unbind returns the extents,
an add is refused until dax_cxl is bound again), test_event_reporting.  Left to the DAX suite:
the 15 DAX-device tests and test_log_overflow, test_log_overflow_group, test_forced_release
(the CXL half panics on a forced release).  Result: PASS on cxl-half-r13, 18/18, CXL_DCD_EXIT=0
(logs/ndctl-extents-cxl-half-r13.log); the full dcd-v8 suite passes on the r13 tip.

## cxl-tests, dcd/ (anisa-su993/cxl-tests + patches/0001-dcd-follow-the-v2-kernel-ABI-...patch)

QEMU (anisa-su993/qemu branch dcd-tests) cannot emit the two shapes above (its QMP add refuses
duplicate/overlapping extents and zero-length extents, and forced removal is "not supported
yet"), so the QEMU suites cover review-found behaviour that QEMU can drive:

Harness update to the v2 ABI (needed before any extent suite passes on v2):
- `create_dynamic_ram_region` (+ _shareable/_ro variants) instead of `create_dynamic_ram_1_region`,
  decoder mode `dynamic_ram` instead of `dynamic_ram_1`; the memdev partition stays dynamic_ram_1;
- extents under `dax_regionX/tag_groupX.Y/extentX.Y` for tagged groups, `uuid`/`size` on the
  tag group; untagged extents stay direct children (`extents_in`, `extent_dirs`, `tag_groups_in`,
  `group_uuids`, `dax_region_driver` helpers);
- `create_dc_region <mem> [size]` takes the next free endpoint decoder, so two regions can share
  one partition;
- t8 re-ordered for the v2 whole-group release semantics: an untagged release of a tagged
  group is held ("names no owned extent; holding for retry"); naming one extent of a group
  releases the whole group (device accepts the unsolicited member); then re-add and release the
  whole group in reverse order; two one-extent groups; one chain naming both.

New suite:
4. t9 "two DC regions, host-wide tag uniqueness" (topos/t9-dcd-two-regions.sh: two type3
   devices, sn=0x1/0x2, each behind its own pxb-cxl host bridge and fixed memory window):
   - grp1 accepted in region A (mem0); grp1 offered again in region B (mem1) is refused
     ("Tag ... already online on this host; refusing the group", P10 cross-region uniqueness);
   - grp2 accepted in B; a tag-based release of grp1 empties only A.
   Two regions on *one* memdev are not possible in QEMU: its root ports and host bridges
   expose one HDM decoder (`hdm_init_common()` gives 4 only to the type3 device), and the
   kernel reports "next decoder to commit (decoder1.0) is already reserved (region0)".  The
   one-chain-spanning-two-regions case therefore lives in the ndctl suite (test 3 above).

Dropped again during this round:
- t10 "dax-driver readiness gate": cxl_dax_region has `suppress_bind_attrs`, so the driver
  cannot be unbound through sysfs, and with a built-in dax_cxl there is no module to remove.
  The ndctl suite covers the gate (test_driver_bring_up).

Harness fixes found by running the suites against the v2 kernel:
- every QMP add/release now carries a tag (the null uuid for untagged extents): the QEMU DCD
  branch dereferenced an omitted tag and died, which took t5 and t8 down with "ssh: connection
  refused" (patches/0001-hw-cxl-keep-the-offered-tag-...patch fixes QEMU too);
- QEMU dropped the tag when the host accepted an extent (unless total_capacity_cmd), so a
  tag-based release matched nothing and its status command still said "Released": t6c failed
  with the group intact.  Once that was fixed the tag-based records went out with a *null* tag
  and shared_seq 0, so the kernel held them ("names no owned extent; holding for retry"):
  fixed in the same QEMU patch (copy the committed extent's tag);
- a prescriptive release can carry only one tag per QMP command, so "one chain naming both
  whole groups" (t8g) could not be expressed; the patched QEMU puts each extent's own tag in
  its record when the QMP tag is omitted (the harness passes the word `none`), and still sends
  an explicit null uuid as given so t8c can provoke the mismatched, held release;
- t6b's "tag_group size is the sum of its extents" compared against a string concatenation
  (num() prints no newline), fixed;
- helpers take `DCD_DEV=/machine/peripheral/memN` to target the second device.

Result: all eight suites pass, 126 checks, 0 failures (details in build-and-tests.md; delivered branch built =y, patched
QEMU DCD branch, Debian 13 guest, TCG).

### t10, responses split across the 256-byte mailbox payload (15 Dec, cxl-tests 9403761, patches/0001-dcd-t10-covers-host-responses-split-*.patch)

Anisa: "I recall adding a test to make a minimum size mailbox (256b) or something like that. Just
do that".  The 256-byte mailbox is the TEST ONLY QEMU commit's; with it an Add DC Response or
Release DC carries 10 extents per payload (8-byte header, 24-byte entries) and a Get DC Extent
List read returns 6 (16-byte header, 40-byte extents).  t10 reuses the t6 topology: phase B adds a
twelve-extent group (16M at 32M strides, tag grp1) and the guest asserts 12 extents under one
tag_group, the size sum, 0x4802 count 2 and 0x4803 count 0; phase C reboots the guest with the
group still accepted by the device (the kernel's shutdown sends no Release DC), creates the region
again and asserts 12 extents recovered as one group under the same uuid, 0x4801 count 2 with "Got
extent list 0-5 of 12" and "6-11 of 12", 0x4802 and 0x4803 count 0; phase D releases by tag and
asserts 0 extents and 0x4803 count 2.  21 checks, all pass, no skips (logs/cxl-tests/r21g/t10.tap,
t10-c.dmesg, t10.dmesg).  The generation-number retry of the list read is not driven: nothing
changes the list between the two reads.

Three QEMU changes were needed on qemu-anisa dcd-v2-tests (61f6bd5, 70ef9f9;
patches/0001-hw-cxl-honour-the-More-flag-*.patch, 0002-TEST-ONLY-CXL_TEST_EVENT_LOG_DEPTH-*.patch):
(1) cmd_dcd_add_dyn_cap_rsp() deleted the first pending group after every payload, so the second
part of a split response found no pending group and was refused (Invalid PA); it now keeps the
group while the More flag is set; (2) ct3d_reset() left the device DVSEC's Mem_Enable as the
previous host wrote it, which is the "Range register decodes outside platform defined CXL ranges"
the README blamed on a QMP system_reset, so recovery after a reboot was undriveable; the reset
restores the control register; (3) QEMU's event log overflows at eight records
(CXL_TEST_EVENT_OVERFLOW), so a twelve-record chain was aborted by the driver with one empty Add DC
Response before any split could happen (the first run, logs/cxl-tests/r21g/run-all-first.out: 0
extents, 0x4802 count 1); a CXL_TEST_EVENT_LOG_DEPTH environment knob, default 8, which run-all.sh
sets to 16 for t10 only.  The kernel's behaviour was right on the first attempt in every phase.

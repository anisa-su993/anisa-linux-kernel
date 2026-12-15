# Sashiko sweep of the v2 branches (fresh run, not the v1 bot replies)

Tool: sashiko-dev/sashiko (built from main, provider claude-cli, model opus, effort high),
`sashiko review 6628e7d4c6..dcd-cxl-v2 --project linux` and
`sashiko review dcd-cxl-v2..dcd-dax-v2 --project linux` on the branches as fetched (before the
squashed fixes).  Full output: logs/sashiko-cxl-v2.log, logs/sashiko-dax-v2.log.

## CXL half (14 patches): 0 Critical, 0 High, 12 Medium, 14 Low

Disposition key: FIXED = squashed on the delivered branch; KNOWN = already an open list item;
VALID = new, worth a change (not applied here); NIT = wording/robustness; FP = not an issue.

| # | Patch | Sev | Finding | Disposition |
|---|-------|-----|---------|-------------|
| 1 | P01 | Low | unrelated habanalabs ABI contact edit | FIXED (hunk dropped) |
| 2 | P03 | Low | changelog says the region 'target' write gives -ENXIO; in this series it returns -EINVAL first (mode mismatch), the -ENXIO branch is reachable only for an auto-assembled DC region, user-created DC regions arrive in the DAX half | NIT: reword to "once dynamic regions can be created" or note the auto-assembly case |
| 3 | P04 | Low | cxl_send_dc_response(): a failure after the first More=1 payload leaves the device's response chain open; caller clears the chain regardless | VALID, low probability (>10 extents with a 256-byte payload); ties to A15 |
| 4 | P04 | Low | no cap on chain length; each More=1 record is a kmalloc until More=0 | VALID hardening: abort a chain past e.g. num_avail_extents (also bounds #9) |
| 5 | P04 | Low | DCD log is drained before Fatal/Failure/Warning/Info | APPLIED r5 (P04 Changes item: the DC log is drained after the Fatal, Failure, Warning and Informational logs) |
| 6 | P04 | Med | cxl_mem_probe() registers cxl_drop_dc_chain before devm_cxl_enumerate_ports()/cxl_mem_find_port()/endpoint checks that return -ENXIO during topology bring-up; each failed probe aborts an open chain, splitting it and sending a second response | APPLIED r5 (P04 Changes item: the devres action is registered after the steps that fail while the topology comes up) |
| 7 | P06 | Med | cxlr_dax_classify_extent() misses overlaps within one Add chain | FIXED |
| 8 | P06 | Med | teardown sends Release DC after a failed cache invalidation | KNOWN (A34/A64): documented policy; DAX half refuses DC regions on hosts without invalidate support |
| 9 | P06 | Low | int group_cnt narrowed to u16 seq_num; >65535 extents wrap and hit dev_WARN_ONCE | FIXED (r18, 12 Dec, Anisa: "add the quick check"): cxl_build_tag_group() refuses a group of more than 65536 extents before building it (-E2BIG, dev_err; a fresh group is left out of the Add response, a recovered one is released); #4's chain-length cap is still open |
| 10 | P06 | Low | cxl_dax_region_release_groups() rescans the host-wide list per group (quadratic under the write lock) | NIT/perf |
| 11 | P06 | Med | stage_group_release() -ENOMEM plus a failed online frees the group with no Release DC; teardown logs a staging/send failure only at debug level | APPLIED (P05 Changes item 16: the release of a group that fails to online is staged before the online is attempted; a failed Release DC is reported at error level and not retried) |
| 12 | P06 | Low | a chunked Add response that fails after earlier chunks reached the device drops built groups without Release DC | VALID, same family as #3 |
| 13 | P07 | Med | alignment checks the absolute DPA, not start_dpa - dpa_res->start; on arm64/64K (PMD 512M) a decoder at an odd multiple of 256M rejects dax-aligned extents and accepts misaligned ones | APPLIED r11 (P07: alignment is judged on the HPA the dax region maps, in cxl_validate_extent()) |
| 14 | P11 | Med | zero-length/wrapped release record | FIXED |
| 15 | P11 | Med | one region-wide WBINVD per released group (N groups -> N flushes in the event thread) | VALID perf: stage all, invalidate once per region, then remove | **APPLIED r21** (cxl_rm_pending() resolves all records, invalidates once per region, then stages and removes; fixes-squashed.md 16). |
| 16 | P11 | Med | cpu_cache_has_invalidate_memregion() false -> unratelimited dev_WARN per record and retry, group held forever; auto-assembled DC regions reach COMMIT without __commit()'s check; teardown releases anyway | KNOWN (A64) plus a new point: ratelimit/drop the WARN and align the two paths |
| 17 | P11 | Low | second cxl_rm_pending() loop: -ENXIO is not always "a sibling"; diagnostics depend on record order | NIT: keep the first resolve result per record | **APPLIED r21** (one pass; nothing is torn down while the records are walked). |
| 18 | P11 | Med | groups torn down before the one Release DC that can fail (ENOMEM payload, mailbox error) -> capacity stranded; changelog says refused groups stay intact | APPLIED 10 Dec (A66): response allocated before teardown; a refused command reported per extent (fixes-squashed.md 9) |
| 19 | P12 | Low | no host-side cap on total_extent_count from the device | VALID hardening |
| 20 | P12 | Low | recovered extents not checked against groups built in the same pass (device resends a batch) | FIXED by #7 (classifier sees chain->tag_groups during the scan too); residual: a recovered duplicate is *released* via cxl_release_recovered(), which for a device that lists one extent twice frees the live copy; dropping would be safer | **APPLIED r21** (a recovered group that repeats a tag or a range the host holds is dropped with an error; fixes-squashed.md 16). |
| 21 | P12 | Med | recovered-group release can return capacity another region holds online (device reuses a tag after a failed Release DC) | VALID but needs a prior failed release; limit cxl_release_recovered() to extents in this decoder's range that no online group owns | Anisa (14 Dec): not for v2 as written; r21's tag check covers the case: `cxl_tag_online()` refuses the recovered group and err_discard drops a -EBUSY/-EEXIST group instead of releasing it, so no online capacity reaches `cxl_release_recovered()`. |
| 22 | P12 | Med | dax_cxl unbind releases DC capacity that kmem failed to hot-remove (pages still System RAM) | VALID design point for the DAX half: check for in-use HPA before Release DC on unbind, or refuse unbind | Anisa (14 Dec): left alone for now. |
| 23 | P13 | Low | a failed post-overflow extent-list read (persistent -EAGAIN) drops the resync for good | VALID: keep a resync-pending flag / retry |
| 24 | P13 | Med | cxl_dc_resync() does not abort an open chain whose closing record the overflow lost; the next unrelated record merges into it | APPLIED r5 (P13 Changes item 2: a chain left open by the lost records is dropped before the extent list is read) |
| 25 | P14 | Low | docs claim the no-overlap rule covers extents of one chain | FIXED by #7 (now true) |
| 26 | P14 | Low | docs say any other-type record aborts an add chain; Region Configuration Updated does not, Forced release panics | NIT: reword (see open-items.md A17) | **APPLIED r21** (rst: a record of a different add/release type; a Region Configuration Updated record is ignored). |

Status (12 Dec): #5, #6, #11, #13 and #24 were applied in r5/r11 and #9 in r18 (rows above).
Still open: the robustness group #3/#4/#12/#19 (More-chained response failures, chain-length
cap, total_extent_count bound) and #15/#21/#22/#23 as design follow-ups for the list.

## DAX half (16 patches): 0 Critical, 0 High, 10 Medium, 21 Low

Patch numbers are the dcd-dax-v2 positions (P15 = first DAX commit).  Same disposition key.

| # | Patch | Sev | Finding | Disposition |
|---|-------|-----|---------|-------------|
| D1 | P15 | Low | `dax_region_add_resource()` is exported but has no caller; everything goes through `dax_region_add_resources()` | NIT: drop the single-resource export and prototype, or keep it for out-of-tree users and say so | **APPLIED r21** (wrapper, export and prototype gone; Anisa: not called anywhere, so not exported). |
| D2 | P15 | Low | kernel-doc of `dax_region_add_resources()` describes none of its four parameters; W=1 warns on every build of bus.c | FIXED (squashed into P15) |
| D3 | P16 | Low | `cxl_region_invalidate_memregion()` (WBINVD on every CPU) runs before the dax layer can still refuse the release with -EBUSY; every device retry of an in-use group stalls all CPUs for nothing | VALID perf: check use_cnt first, or invalidate only once the dax layer has consented | **APPLIED r21** (cxl_rm_pending() asks the dax layer for every group first, then invalidates once per region; fixes-squashed.md 16). |
| D4 | P16 | Med | a Forced release that fails with anything but -EBUSY (-ENXIO from the invalidate, -ENOMEM in `cxl_dax_group_rm()`) takes the "deferred" dev_dbg path; the group stays online and claimable although the device has reclaimed it, and forced records are never resent | FIXED (P16, r5): a forced chain is not handled through `cxl_rm_pending()` at all; the resync panics on any failure to remove a group the device no longer lists, -ENOMEM included (the r5 `devs[]` preallocation that made -EBUSY the only possible failure was dropped in r11 as unnecessary next to that panic); a forced record `cxl_resolve_extent()` refuses is simply dropped with the rest of the chain |
| D5 | P16 | Med | forced chains end in `cxl_send_dc_response(RELEASE_DC)` for capacity the device already reclaimed; a device rejecting that only reaches `dev_err_ratelimited()`, while `cxl_dc_resync()` gives up lost capacity with no Release DC: the two paths disagree | VALID/discuss: spec r3.1 9.13.3.3 does not require a Release DC after a forced release; decide once, document (ties to A64/A66) |
| D6 | P16 | Med | the resync loop (`cxl_unlisted_group()` / `cxl_flush_rm_tag_group()`) stops silently on any error but -EBUSY; the first unlisted group and every later one stay online and nothing re-triggers a resync | VALID, same family as #23/#24 of the CXL half |
| D7 | P16 | Med | `cxl_unlisted_group()` returns a whole group when one member is missing from the extent list and `cxl_flush_rm_tag_group()` tears all of it down without a Release DC: the still-listed members are stranded on the device with no host tracking, and a later Add of them is refused | VALID: stage the listed siblings with `stage_group_release()` and acknowledge them, as `cxl_rm_pending()` does |
| D8 | P16 | Low | `dax_region_rm_resource()` export unused; second loop of `dax_region_rm_resources()` repeats `__dax_region_rm_resource()`'s body | NIT | **APPLIED r21** (the export and prototype are not added; `__dax_region_rm_resource()` stays for the add rollback). |
| D9 | P16 | Low | kernel-doc of `dax_region_rm_resources()` lacks @dax_region/@devs/@n and Return: | FIXED (squashed into P16) |
| D10 | P17 | Low | "Return the amount..." without the colon is not recorded as a return section | FIXED (squashed into P17) |
| D11 | P17 | Low | `dev_dax_resize_static()` (later `__dev_dax_resize()`) returns a resource_size_t as ssize_t; on 32-bit with 64-bit phys_addr_t a step >= 2 GiB wraps negative or to 0 after the range was committed | VALID hardening: return the size through a pointer, keep the return for errors | **APPLIED r20** (position 25, `resource_size_t *allocated`; fixes-squashed.md 15). |
| D12 | P20 | Med | `uuid_claim_tagged()` rollback calls `trim_dev_dax_range()` only; the mappingN devices that `alloc_dev_dax_range()` registered for the trimmed ranges survive with stale range_ids, so `mappingN/start` and the unbind-time `unregister_dax_mapping()` index freed `ranges[]` | FIXED (squashed into P20): release each range's mapping first, as `dev_dax_shrink()` does |
| D13 | P20 | Low | `dev_dax_visible()` also makes `align` read-only on DC dax devices; changelog mentions only uuid | NIT: add a sentence | **APPLIED r21** (changelog sentence). |
| D14 | P21 | Med | `fsdev_dax` is the third dax bus driver and never looks at IORESOURCE_DAX_READONLY: a read-only DC device switched to fsdev mode is writable through a filesystem | FIXED (P21, r5): `fsdev_open()` refuses FMODE_WRITE opens of read-only capacity with -EROFS like `dax_open()`; traced (r11): FUSE's backing-device path takes an fd opened on the device, so a rw famfs mount gets no backing device; a server opening O_RDONLY still gets the dax_device and FUSE never checks f_mode, which the changelog names as out of reach.  Refusing the probe would kill the read-only famfs client case |
| D15 | P22 | Med | `memX/dynamic_ram_1/` is created at memdev registration, but `cxl_disable_dcd()` calls from `cxl_event_config()`/`cxl_irqsetup()` (e.g. "DCD requires interrupts") never call `cxl_memdev_update_perf()`, so the group stays visible with DCD off, against the ABI text | VALID: refresh the group wherever DCD is disabled after the memdev exists, or create the group only after `cxl_event_config()` |
| D16 | P22 | Low | `shareable`/`read_only` read 0 until `cxl_memdev_apply_dsmas()` runs from the endpoint probe; with no endpoint port they stay 0 while the ABI tells userspace to pick the decoder mode from them | VALID: gate the two files like qos_class (hide until DSMAS applied) | **APPLIED r8** (dsmas_applied flag; hidden like qos_class; flags-only path refreshes).
| D17 | P26 | Low | doc says cxl_dc_tag_group keeps a refcount on surviving siblings; no such field (left over from an earlier design) | VALID doc fix |
| D18 | P26 | Low | doc describes one `dax_region_add_resource()` call per member; the code makes one all-or-none `dax_region_add_resources()` call | VALID doc fix |
| D19 | P26 | Low | doc's order "cxl_rm_tag_group then dax consent" is reversed vs `cxl_flush_rm_tag_group()`; `cxl_rm_tag_group()` also runs with no dax consent on region teardown | VALID doc fix |
| D20 | P26 | Low | doc says a dax device can be left with no backing capacity; `dax_region_rm_resources()` returns -EBUSY while any member's use_cnt is non-zero, so the dax device must shrink first | VALID doc fix (contradicts the all-or-none sentence before it) |
| D21 | P26 | Low | doc says `uuid` write returns -EOPNOTSUPP on non-DC devices; the attribute is 0444 there, so the open fails with EACCES and the check is unreachable | VALID doc fix (say read-only / EACCES) |
| D22 | P27 | Low | mock event log holds 15 events, not 16 (`event_inc_handle()` skips 0 and one slot is kept empty) | NIT: rename/comment |
| D23 | P27 | Med | `mes_del_event()` indexes `events[]` with the u16 handle from Clear Event Records unchecked; a RAW command (CLEAR_EVENT_RECORD is not in `cxl_disabled_raw_commands[]`) writes out of bounds / frees a foreign devm pointer; a wrong in-range handle also corrupts the ring | applied in r5, DROPPED in r11 on Anisa's call: input checks guard against the kernel under test being wrong, which is what the mock is for (needs CONFIG_CXL_MEM_RAW_COMMANDS to reach) |
| D24 | P27 | Low | the old "cleared an unread event" negative check is gone; a core regression of that kind would pass cxl_test now; changelog silent | NIT: mention, or keep a read-cursor |
| D25 | P27 | Med | `mock_clear_event()` passes handles beyond the pending count to `mes_del_event()` unchecked (nr_recs up to 255) | applied in r5, DROPPED in r11 with D23 |
| D26 | P28 | Med | sysfs-injected extents are devm-allocated after `cxl_memdev_unregister` was registered, so devres frees them before the memdev goes away; an unbind with an open chain or accepted extents then makes `dc_clear_sent()` / `release_accepted_extent()` read freed memory | VALID: kzalloc + free in `release_dc_ext()` (runs after the memdev is gone) |
| D27 | P28 | Low | `extent->shared` is never read; `dc_inject_shared_extent` behaves like `dc_inject_extent`; sharing comes only from the serial stamp | NIT: drop the field or make it matter |
| D28 | P28 | Low | `-ENOMEM` returned for "extent never offered / wrong length" in `dc_accept_extent()` (nothing allocated); `release_accepted_extent()` uses -EINVAL for the same miss | NIT |
| D29 | P28 | Low | an extent is lost if `xa_insert()` fails after `xa_erase()` and the generation bump | NIT (test module) |
| D30 | P28 | Low | `xa_erase()` results are dropped without `devm_kfree()` in `dc_clear_sent()`, `dc_delete_extent()`, `release_accepted_extent()`, `dc_lose_extent_store()`: devres list grows per inject/accept/release cycle | VALID for long test loops (goes away with D26's kzalloc) |
| D31 | P28 | Low | `pre_ext_info`, `dcd_event_rec_template` not static (sparse) | NIT |
| D32 | P28 | Low | `ARRAY_SIZE()` printed with %u instead of %zu (32-bit -Wformat) | NIT |
| D33 | P28 | Low | `partition[]` is `__counted_by(partitions_returned)` but the count is set after the memcpy loop; FORTIFY/UBSAN_BOUNDS builds flag every Get DC Config | VALID: set partitions_returned before the loop | **APPLIED r21** (count computed first, set before the loop). |
| D34 | P28 | Low | DC mailbox handlers (`mock_get_dc_extents`, `mock_add_dc_response`, `mock_dc_release`, `mock_get_dc_config`) check neither size_in nor size_out; a RAW GET_DC_EXTENT_LIST with extent_cnt=1000 and a tiny out buffer overruns it | output half FIXED (mock commit, r5): the extent list is bounded by size_out and size_out is set; the size_in checks were applied in r5 and DROPPED in r11 with D23 |
| D35 | P28 | Low | the offer-order check rejects a response for a chain offered A(tag1), B(tag2), C(tag1): the host answers A, C, B (grouped by tag, sorted by seq), so the mock returns -EINVAL and the host drops the chain | VALID: check order per tag group, or against offer_seq within a tag only; the shipped ndctl tests happen not to interleave tags in one chain | **APPLIED r20** (per tag; fixes-squashed.md 15 carries a caveat on the spec reading). |
| D36 | P28 | Low | an early return mid-response leaves entries 0..i-1 accepted and skips `dc_clear_sent()`, so mock and host disagree | NIT/robustness (mock now also refuses overlaps, see fixes-squashed.md) |
| D37 | P28 | Low | `dc_clear_sent()` ignores the More flag: the first chunk of a chunked response clears what the next chunk will name | VALID for >170-extent chains (mailbox payload 4K) | **APPLIED r20** (dc_clear_sent() only when the response's More flag is clear). |
| D38 | P28 | Low | the `dc_fm_extents` loop in the release path can never match (inject moves extents to sent at once); an Add response can still accept capacity whose release was already logged | NIT |
| D39 | P28 | Low | `release_accepted_extent()` errors are not returned to the host: releasing an unknown extent, wrong length or releasing twice succeeds, unlike a real device | VALID: return the error (would have caught the zero-length case earlier) |
| D40 | P29/P30 | Low | `.github/workflows/ndctl-test.yml` pins the ndctl branch in two places | NIT (the workflow is CI glue; drop before posting, see open-items.md) |

### Worth acting on before v2 posts (DAX half)

(Status as of r12, 10 Dec; the rows above carry the per-item outcome.)

- D12 is fixed on the delivered branch.  D4/D5/D6/D7 were one design conversation (what a
  failed forced release or resync should do; A64/A66 on list are the same thread): decided in
  r5 (fixes-squashed.md 8.4) and written into both rst files.
- D14 (fsdev) and D15/D16 (sysfs group lifetime): fixed in r5/r8 (fixes-squashed.md 8.5, 8.6).
- D17-D21, five sentences in the DCD documentation that contradicted the code: fixed in the
  doc patch (8.7).
- The mock items: D26/D30/D39 and D34's output bounding fixed (8.9); D23/D25 and the D34
  input checks were applied in r5 and dropped in r11 on Anisa's call (10).  D39 is the one
  that would have caught the zero-length release earlier.

### Not pursued

D1/D8 (unused single-resource exports) are a style call; D11 only bites 32-bit builds with
64-bit physical addressing; D22/D24/D27-D32/D36/D38 are test-module nits.

## r21f run (15 Dec): `6628e7d4c6..cxl-half-r21f` and `cxl-half-r21f..squashed-r21f`

CXL 0/0/15/26, DAX 0/0/5/8 (Critical/High/Medium/Low).  Triaged in sashiko-triage-r21f.md: every
Medium is a repeat of a decided finding or one of five new ones there (one build break, CXL #13,
applied in r21h; four for Anisa: the PRM-normalized HPA arithmetic in dc_extent_build(), the
consented-then-deferred group in cxl_rm_pending(), the -ENOMEM panic in __cxl_dc_resync() against
its comment and dax-driver.rst, and the dropped recovered group on a host-wide tag hit, which is
r21's own design).  Logs: logs/sashiko-cxl-r21f.log, logs/sashiko-dax-r21f.log,
logs/sashiko-findings-r21f.md.

## r17 run (12 Dec): `6628e7d4c6..cxl-half-r17` and `cxl-half-r17..squashed-r17`

Same tool and settings (pipeline/sashiko-r17.sh, pipeline/sashiko-Settings.toml).  Output:
logs/sashiko-cxl-r17.log, logs/sashiko-dax-r17.log; every finding with its quoted context and
explanation, in the tool's order: logs/sashiko-findings-r17.md (66 sections).  Totals: CXL half
20 patches, 0 Critical / 0 High / 12 Medium / 30 Low; DAX half 10 patches, 0 / 0 / 6 / 18.  The
one code change between r17 and r18 (the P05 group-length check) does not touch any of them, so
the findings apply to r18 as they stand.

**Triage status (14 Dec): done for the Mediums, the easy ones and the 26 "new" findings**, in
sashiko-triage-r19.md (read against squashed-r19; its header lists what r20 applied and what
Anisa declined: CXL #19/#20 and DAX #19 stay as they are, fixes-squashed.md 15).  The mapping
below is the first pass from the titles and the earlier dispositions.  Numbers are the
inline-review numbers used in logs/sashiko-findings-r17.md.

Repeats of rows above (disposition carries over): CXL #2 = #3; #6 = #4; #7 = forced release
panics (design, documented in P14 and the cover letter; the DAX half resyncs); #9 = #10; #11 = #9
(fixed in r18); #12 = #12; #13 = #16/A64; #14 = #15; #15 = #21; #16 = #19; #23 = #23; #29 = D22;
#30 = D24; #31 = D23/D25 (dropped on Anisa's call); #32 = D28; #33 = D31; #34 = D34 input half
(dropped on Anisa's call); #35 = D36; #36 = D37; #41 = D27.  DAX #1 = D1; #2 = D3; #6 = D6; #8 =
D4 (decided: the resync panics on any failure); #9 = D5 (decided r5); #10 = D8; #11 = D11; #16 =
D13; #17 = D14 (traced, changelog names it); #20-#24 = D40 (CI glue, drop before posting).

New, to be read against the code (CXL): #1 kzalloc vs kvzalloc for the response payload; #3/#5
an aborted or dropped chain's tail is taken as a new chain; #4 cxl_drop_dc_chain() sends a
response to a device that is gone (AER/unplug); #8 unannotated read of mds->dcd_supported in the
IRQ thread (READ_ONCE/WRITE_ONCE); #10 one Release DC per group under the region write lock;
#17 cxl_release_recovered() and overlapping recovered groups; #18 no message when the
existing-extents scan fails for want of cache invalidation; #19/#20/#21/#22 cxl_dc_resync()
ordering vs the drain, lock held while aborting, a valid open chain refused, cxl_rwsem.region held
across retries (#19/#21 are the two sides of the design decision in P13: after an overflow the
host cannot tell a stale chain from a live one and drops it); #24/#25/#26 three cxl-driver.rst
gaps (overflow abort missing from the chain-refusal list; teardown text lacks the deleted-memdev
case from r17 and the invalidation-failure wording; release rules do not say a sub-range names
its whole extent); #27 cxl_memdev_update_perf() from cxl_pci_probe() vs the endpoint probe,
unserialized (Medium; came with the D15 fix in r8); #28 dc_extent_visible() reads the memdev's
partition flag rather than a region-level one; #37 mock probe ignores cxl_configure_dcd() failure;
#38 inject logs an Add event after mark_extent_sent() dropped it; #39 __dc_inject_extent_store()
comment vs format; #40 dc_clear_sent() vs a concurrent inject; #42 dc_force_del_extent panics the
CXL half alone (design: the CXL half panics on forced release; the extent-only ndctl suite does
not write it).  DAX: #3/#4 a prototype placed between cxl_rm_pending() and its comment (trivial
move); #5 a forced chain that is aborted never reaches __cxl_dc_resync(), so capacity the device
reclaimed stays online (Medium, read first); #7 rescans cxl_dc_groups per removed group; #12 the
sysfs-bus-dax uuid entry still says KernelVersion v7.3 / June 2026 (the audit fixed the wording
only; sysfs-bus-cxl says v7.5 / November, 2026); #13 uuid_claim_untagged() stops at the first
misaligned untagged extent; #14 rollback unregisters mapping devices under dax_region_rwsem; #15
uuid_store() vs delete_store() (Medium); #18 the DCD Add DC Response / Release DC opcodes are not
in cxl_disabled_raw_commands[] (a RAW command desynchronises host and device; small hardening);
#19 cxl_dcd_dsmas_missing() disables DCD in software but leaves the device's DCD interrupt policy
armed (Medium).

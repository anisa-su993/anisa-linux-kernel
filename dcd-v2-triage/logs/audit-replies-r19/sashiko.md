# Audit of dcd-v2-triage/replies/sashiko.md against squashed-r19

Tree: /home/user/anisa-linux-kernel, tag `squashed-r19` (tip 991ec73090), base 6628e7d4c6.
v1 as posted: `origin/dcd-dax-v1`.  All line numbers below refer to the files as shown by
`git show <sha>:<path> | cat -n`.

Position mapping used (every mail section was located in v2 by SUBJECT; the coordinator's
mid-task correction confirms it: v1 05 "Add 20 second timeout" is dropped, v2 13 "Read the
extent list when the DC event log overflows" is new, so from v1 06 to v1 13 the v2 position is
one less and v1 14 = v2 14):

| sashiko mail | v1 commit | v2 position / sha |
|---|---|---|
| v1 03 cxl/region: Add dynamic DAX region support | db61d532f1 | 3 e868db4c0a |
| v1 04 cxl/mem: Introduce DC event handlers | a99f73a285 | 4 093e07a141 |
| v1 05 cxl/mem: Add 20 second timeout | eda57d1df4 | dropped |
| v1 06 cxl/extent: Handle DC Add Capacity events | d2a6e6595c | 5 d7301e5877 |
| v1 10 cxl/extent: Enforce cross-region tag uniqueness | 987683b5bf | 9 9a8205d8f8 |
| v1 11 cxl/extent: Handle DC Release Capacity events | c06037b04f | 10 8b52b9c139 |
| v1 12 cxl/region: Read existing extents on region creation | 9ba6eebe4f | 11 bac9655504 (subject now "... when the dax region probes") |

"End state" claims were checked at the tip; where the mail's patch introduces the code, also
at that v2 position (5, 10, 11).  The S8/S9 answers were checked function by function at the
tip (r19), as asked.

## 1. Summary

| Verdict | Count |
|---|---|
| Claims checked | 45 |
| VERIFIED | 37 (3 of them with a caveat noted) |
| INACCURATE | 3 (C18 in S6, C33 in S11, C43 in S18) |
| NOT-FOUND | 0 |
| N/A | 5 |

## 2. Claims

### Header (lines 1-7)

- **C1** L3, header, "Anisa already replied to its patch 03 and patch 04 messages": **N/A** (mailing-list state, not in the tree).
- **C2** L4, header, "The v2 changelogs credit 'Sashiko' where its finding changed the code": **VERIFIED**.  `git log -1 --format=%B` per position: "(Sashiko)" appears in e868db4c0a (P03), 093e07a141 (P04, 3x), d7301e5877 (P05, 9x), 25211d9f74 (P06), 9a8205d8f8 (P09), 8b52b9c139 (P10, 2x), bac9655504 (P11, 5x), ddf14dda61 (P13), 8179f32bde (P14, 2x), 3c4cbd30e8, be2a87c49e, a379d0e69c, 0560a7f2a2, 2e5cb02049, 3db0d2a60d, 2eb07cb17b.
- **C3** L5-6, "remaining five bot messages", "seven sashiko mails of 4 Nov": **N/A**.

### S1 (lines 56-59, v1 03 -> v2 pos 3 e868db4c0a)

- **C4** "the cxled_dcd_enabled() check moves to cxl_region_attach() for v2": **VERIFIED**.  e868db4c0a region.c:2094 `if (!cxled_dcd_enabled(cxled)) {` inside `static int cxl_region_attach(` (the DC block `if (cxlr->mode == CXL_PARTMODE_DYNAMIC_RAM) {`, which also checks `part->shareable != cxlr->shareable || part->read_only != cxlr->read_only`).  v1 db61d532f1 region.c:2449 had the check in `store_targetN()`; at e868db4c0a `store_targetN()` has no dcd/DYNAMIC check (grep empty).  Same at the tip (region.c:2091-2097).
- **C5** "and stays in construct_region()": **VERIFIED**.  e868db4c0a region.c:3844 `if (!cxled_dcd_enabled(cxled)) {` in `construct_region()` (tip :3869).
- **C6** "a region is refused before it is created while DCD is disabled": **VERIFIED**.  construct_region() returns `ERR_PTR(-ENXIO)` with `dev_dbg(&cxled->cxld.dev, "DCD not enabled\n")` before the region is allocated.

### S2 (lines 95-98, v1 04 -> v2 pos 4 093e07a141)

- **C7** "the chain carries a discard flag set when a record fails to stage and the whole chain is refused when it closes": **VERIFIED**.  093e07a141 cxlmem.h:448 `bool discard;` in `struct cxl_dc_event_chain`; mbox.c:1300-1302 `if (chain->discard || stage_pending_extent(&chain->pending_extents, &event->extent)) chain->discard = true;`; :1309-1312 `if (chain->discard) { cxl_dc_chain_abort(mds); return -ENOMEM; }` after the More check.  Tip mbox.c:1825-1837 identical.

### S3 (lines 120-125)

- **C8** "no fix unless a real device misbehaves" (non-chain record inside an open chain is not aborted in v2): **VERIFIED, with caveat**.  At 093e07a141 and at the CXL-half tip `cxl_handle_dcd_event_records()` still routes only ADD/RELEASE into `handle_dcd_chain_event()`; REGION_CONFIGURATION_UPDATED (`dev_dbg "Region configuration updated event ignored."`), unknown types (`rc = -EINVAL`) and non-DC UUIDs (`return`) do not touch the chain.  FORCED panics at pos 4 (`panic("%s: DC capacity forcibly released\n", ...)`).  Caveat: from pos 22 (0560a7f2a2) FORCED is routed into `handle_dcd_chain_event()`, whose existing event-type check (`"DC %s record inside an open %s chain; dropping the chain"`, present in v1 a99f73a285 mbox.c:1266-1271 too) drops an open Add/Release chain when a forced record interrupts it.  Side effect, not a fix of S3; the bracket is correct as written.
- Table 8-229 reading and "covers the interloper-tail case Alison raised (A17)": **N/A** (spec reading / opinion).

### S4 (line 161, v1 05)

- **C9** "This patch is dropped in v2": **VERIFIED**.  `git rev-list --reverse 6628e7d4c6..squashed-r19` has no "Add 20 second timeout" subject (v1 eda57d1df4 added `queue_delayed_work(system_wq, &chain->timeout_work, ...)`).  `git grep -i 'timeout_work\|system_wq' squashed-r19 -- drivers/cxl drivers/dax` finds only the pre-existing security `poll_dwork` on `system_percpu_wq` in pci.c.  Pos 4 `struct cxl_dc_event_chain` has no timeout member.

### S8 (lines 223-229, v1 06 -> v2 pos 5 d7301e5877; end state checked at tip)

- **C10** "the chain handler holds the memdev device lock": **VERIFIED**.  Tip mbox.c:1806 `guard(device)(&mds->cxlds.cxlmd->dev);` first statement of `handle_dcd_chain_event()` (then :1807 `guard(mutex)(&chain->lock)`).  Present from pos 4 (093e07a141 :1282) and pos 5 (d7301e5877 :1532).
- **C11** "cannot race the cxl_mem unbind that tears down the endpoint ... (and drops the open chain)": **VERIFIED**.  mem.c:193 `devm_add_action_or_reset(dev, cxl_drop_dc_chain, mds)` in cxl_mem_probe(); mbox.c:1359-1367 `cxl_drop_dc_chain()` aborts a non-empty/discarded chain; the comment at :1800-1805 says exactly this.
- **C12** "The existing-extent scan does not take it: it runs under cxl_rwsem.region/dpa with the dax region's own pinned decoder": **VERIFIED**.  mbox.c:2526 `struct cxl_endpoint_decoder *cxled = cxlr_dax->cxled;`, :2553-2554 `guard(rwsem_read)(&cxl_rwsem.region); guard(rwsem_read)(&cxl_rwsem.dpa);`; no `guard(device)`/`device_lock` in `__cxl_process_extent_list()`, `cxl_process_extent_list()` or `cxl_region_add_existing_extents()`.  The decoder is pinned at region_dax.c:83 `get_device(&cxlr_dax->cxled->cxld.dev)`.
- **C13** "holds cxl_memdev_rwsem across the read so the memdev's driver state cannot go away under it": **VERIFIED**.  mbox.c:2540 `guard(rwsem_read)(&cxl_memdev_rwsem);` then :2541-2544 `if (cxlmd->cxlds) mds = to_cxl_memdev_state(cxlmd->cxlds); if (!mds) return -ENXIO;`; the guard scopes the whole function, i.e. through `cxl_read_extent_list()` and `cxl_add_pending(mds, &recovered, true)` (:2568, :2577).  Same at pos 11 (bac9655504 :2477-2481).

### S7 (lines 267-270, v2 pos 5)

- **C14** "The classifier checks the group under construction and the groups built earlier in the chain as well as the online groups": **VERIFIED**.  Tip extent.c:377-411 `cxlr_dax_classify_extent()`: `if (chain->group)` -> `tag_group_classify_extent(chain->group, ...)`; `list_for_each_entry(group, &chain->tag_groups, pending_online)`; `guard(mutex)(&cxl_dc_group_lock); list_for_each_entry(group, &cxl_dc_groups, node)`; the last two skip `group->cxlr_dax != cxlr_dax`.  Pos 5 d7301e5877 extent.c:224-248 same.
- **C15** "tag_group_insert_extent() refuses an extent whose region differs from its group's": **VERIFIED**.  extent.c:480-484 `if (*group && (!uuid_equal(&(*group)->uuid, &dc_extent->uuid) || (*group)->cxlr_dax != cxlr_dax)) { kfree(dc_extent); return -EINVAL; }` (pos 5 :301).

### S6 (lines 307-309, v2 pos 5)

- **C16** "cxl_rm_tag_group() erases and frees the members itself": **VERIFIED, with caveat**.  extent.c:737-750 `cxl_rm_tag_group()`: `unregister_tag_group(group); xa_for_each(...) dc_extent_destroy(dc_extent); dc_tag_group_del(group); put_device(&group->dev);`; `dc_extent_destroy()` :712-727 does `xa_erase(&group->dc_extents, dc_extent->seq_num)` then `device_unregister(dev)` / `put_device(dev)` / `kfree(dc_extent)`.  Caveat: for a registered member the memory is freed by the release callback when the last reference drops, not by cxl_rm_tag_group() itself ("erases" is exact, "frees" is one step removed).
- **C17** "nr_extents is a fixed member count": **VERIFIED**.  `git grep nr_extents squashed-r19 -- drivers/cxl drivers/dax`: the only write is extent.c:515 `(*group)->nr_extents++;` in tag_group_insert_extent(); readers in drivers/dax/cxl.c; cxl.h:636-638 "fixed, like @nr_extents, once the group is built".
- **C18** "there is no deferred dc_extent_release()": **INACCURATE**.  `dc_extent_release()` still exists: extent.c:196-201 `static void dc_extent_release(struct device *dev) { ... kfree(dc_extent); }`, installed as `dc_extent_type.release` (:205).  It runs whenever the last reference on the extent device drops, which a sysfs/udev reference can still defer.  What v2 removed is the *accounting* that v1 did there (v1 d2a6e6595c: `xa_erase(...)`, `group->nr_extents--`, `free_tag_group()`, `kfree_rcu`); at the tip it only frees the memory.  Correction in section 3.

### S9 (lines 347-363, v2 pos 5; end state at tip, r19)

- **C19** "In v2 an extent no longer records its decoder": **VERIFIED**.  Tip cxl.h:349-356 `struct cxl_dc_extent { struct device dev; struct cxl_dc_tag_group *group; struct range dpa_range; struct range hpa_range; uuid_t uuid; u16 seq_num; };` — no cxled.  v1 d2a6e6595c extent.c:216 `dc_extent->cxled = cxled;`.
- **C20** "the groups record their dax region": **VERIFIED**.  extent.c:222 `group->cxlr_dax = cxlr_dax;` in alloc_tag_group().
- **C21** "lookups go through the host-wide group list, so nothing dereferences a pointer a concurrent teardown clears": **VERIFIED, with caveat**.  cxl_resolve_extent() extent.c:611-614 `guard(mutex)(&cxl_dc_group_lock); list_for_each_entry(group, &cxl_dc_groups, node) { if (group->cxlr_dax->cxlmd != cxlmd) continue;`; cxl_unlisted_group() :643-645 same; cxlr_dax_first_group() :116-119.  Caveat: `dc_extent_visible()` extent.c:49 reads `cxlr_dax->cxlmd->cxlds` without cxl_memdev_rwsem; it runs from device_add() during online, i.e. under the event path's memdev device lock (device_del of the memdev waits for it) or under the scan's cxl_memdev_rwsem, so it is covered, but not by the mechanism the answer names.
- **C22** "The dax region holds references on its endpoint decoder and on the memdev behind it, taken in cxl_dax_region_alloc() and dropped with the dax region": **VERIFIED**.  region_dax.c:81-86 `if (cxlr->mode == CXL_PARTMODE_DYNAMIC_RAM) { cxlr_dax->cxled = p->targets[0]; get_device(&cxlr_dax->cxled->cxld.dev); cxlr_dax->cxlmd = cxled_to_memdev(cxlr_dax->cxled); get_device(&cxlr_dax->cxlmd->dev); }`; :17-20 `cxl_dax_region_release()` `put_device(&cxlr_dax->cxlmd->dev); put_device(&cxlr_dax->cxled->cxld.dev);`.  Present from pos 5 (d7301e5877 region_dax.c:82-84).  cxl.h:610-617 documents both members.
- **C23** "as a pmem region holds the memdevs it maps": **VERIFIED**.  region_pmem.c:87-88 `m->cxlmd = cxlmd; get_device(&cxlmd->dev);`, :17 `put_device(&cxlmd->dev);` in the release.
- **C24** "the two paths that reach the mailbox after the detach has dropped cxl_rwsem.region, the region teardown's Release DC and the existing-extent scan, take cxl_memdev_rwsem for read and check cxlmd->cxlds first": **VERIFIED**.  Teardown: extent.c:763-786 `cxl_dax_region_release_groups()`: `guard(rwsem_read)(&cxl_memdev_rwsem); guard(rwsem_write)(&cxl_rwsem.region); ... if (cxlmd->cxlds) mds = to_cxl_memdev_state(cxlmd->cxlds);`, Release DC sent by `cxl_send_group_release(mds, group)` only `if (mds)`.  Scan: mbox.c:2540-2544 (C13).  Lock order comment :769.  Same at pos 10 (8b52b9c139 extent.c:601-606).
- **C25** "as the memdev ioctls do": **VERIFIED**.  memdev.c `cxl_memdev_ioctl()`: `guard(rwsem_read)(&cxl_memdev_rwsem); cxlds = cxlmd->cxlds; if (cxlds && cxlds->type == CXL_DEVTYPE_CLASSMEM) return __cxl_memdev_ioctl(...); return -ENXIO;`.
- **C26** "cxl_memdev_shutdown() clears it under that lock when the memdev is deleted": **VERIFIED**.  memdev.c:845-851 `static void cxl_memdev_shutdown(struct device *dev) { ... guard(rwsem_write)(&cxl_memdev_rwsem); cxlmd->cxlds = NULL; }`, called from `cxl_memdev_unregister()` :859 (and on cdev_device_add failure :1333).
- **C27** "A deleted device has nothing to tell, and its groups are dropped": **VERIFIED**.  extent.c:777-784 `if (!mds) dev_dbg(&cxlr_dax->dev, "%s gone; dropping its groups unreleased\n", dev_name(&cxlmd->dev)); ... do { if (mds) cxl_send_group_release(mds, group); cxl_rm_tag_group(group); } while (...)`.
- **C28** "Unbinding cxl_mem alone leaves cxlds in place, so a teardown racing a plain unbind still sends the Release DC": **VERIFIED**.  `cxlmd->cxlds = NULL` is written only in cxl_memdev_shutdown() (callers above); drivers/cxl/mem.c never touches cxlds.  So after a cxl_mem unbind `cxlmd->cxlds` is still set and cxl_dax_region_release_groups() takes the `if (mds)` branch.
- "Both points." / "which is your second point": **N/A**.

### S5 (lines 396-399, v2 pos 5)

- **C29** "The Add response is sent before any group is onlined": **VERIFIED**.  mbox.c:1606-1618 `if (!existing) { rc = cxl_send_dc_response(mds, CXL_MBOX_OP_ADD_DC_RESPONSE, pending); ... } list_for_each_entry_safe(group, tmp, &chain->tag_groups, pending_online) { ... cxl_online_group(mds, group); }`.  Pos 5 d7301e5877 :1505-1513 same.
- **C30** "a group that fails to online is released with a Release DC": **VERIFIED**.  `cxl_online_group()` :1516-1542: `cnt = stage_group_release(group, &acks); rc = cxl_online_tag_group(group); if (rc) { dev_warn(..."Tag %pUb: failed to online tag group (%d)"...); goto release; } ... release: rc = cnt < 0 ? cnt : cxl_send_dc_response(mds, CXL_MBOX_OP_RELEASE_DC, &acks);` (dev_err "Tag %pUb: failed to release (%d); capacity stays assigned to the host" on failure).  Also covers the dax region refusing the group.
- **C31** "if the response itself fails every built group is discarded (nothing was onlined yet)": **VERIFIED**.  :1609-1611 `if (rc) { discard_chain_groups(chain); return rc; }`; `discard_chain_groups()` :1292-1300 `cxl_rm_tag_group()` on each `chain->tag_groups` entry.

### S10 (lines 464-465, v1 10 -> v2 pos 9 9a8205d8f8)

- **C32** "tag_group_insert_extent() refuses an extent whose region differs from its group's": **VERIFIED** (= C15; the check lives in pos 5 and is unchanged through pos 9 and the tip).

### S11 (lines 510-511, v1 11 -> v2 pos 10 8b52b9c139)

- **C33** "In v2 cxl_resolve_extent() refuses a zero-length or wrapped record with -EINVAL": **INACCURATE** (edge case, same shape as A44).  Tip extent.c:602-608 (pos 10 :484-490 identical): `dpa_range = { .start = start_dpa, .end = start_dpa + le64_to_cpu(extent->length) - 1 }; /* A zero-length or wrapped range would pass range_contains() */ if (dpa_range.end < dpa_range.start) return -EINVAL;`.  A wrapped length and a zero length at any DPA > 0 are refused.  A zero length at DPA 0 is not: `end` = 0 + 0 - 1 = ULLONG_MAX, `ULLONG_MAX < 0` is false, and the record then stands for [0, ULLONG_MAX]: `range_overlaps()` is true for every owned extent of the memdev and `range_contains()` false, so it gets -EINVAL only if the memdev holds at least one extent; with none it falls through to `return -ENXIO` and cxl_rm_pending() acknowledges it in the Release DC (first loop :1749-1755).  Contrast cxl_validate_extent(), fixed at r19 for exactly this hole: extent.c:273 `if (!length || start_dpa + length - 1 < start_dpa)`.  fixes-squashed.md section 14 (r19) records that cxl_resolve_extent() deliberately kept only the `end < start` branch.  Correction in section 3.
- **C34** "and it is held for retry, neither resolved nor acknowledged": **VERIFIED** for every record that does get -EINVAL.  mbox.c:1761-1770 `rc = cxl_resolve_extent(...); if (rc == -ENXIO) continue; if (rc) { ... dev_warn_ratelimited(dev, "DC release %pra (%pUb) names no owned extent; holding for retry\n", &r, pos->extent.uuid); continue; }` — the node stays on `pending`, is not moved to `acks`, and is freed by clear_pending_extents() without a response.

### S12 (lines 540-541, v2 pos 10)

- **C35** "the lookup runs range_overlaps() over every group of the memdev, so such a record gets -EINVAL and is held": **VERIFIED**.  extent.c:611-619 `list_for_each_entry(group, &cxl_dc_groups, node) { if (group->cxlr_dax->cxlmd != cxlmd) continue; xa_for_each(&group->dc_extents, idx, dc_extent) { if (!range_overlaps(&dc_extent->dpa_range, &dpa_range)) continue; if (!range_contains(&dc_extent->dpa_range, &dpa_range)) return -EINVAL;` — no decoder lookup, so a start in a gap with an end inside owned capacity overlaps and is -EINVAL; held per C34.

### S13 (lines 580-581, v2 pos 10)

- **C36** "The teardown is synchronous in v2": **VERIFIED**.  cxl_rm_tag_group() removes the group from `cxl_dc_groups` (`unregister_tag_group()`, under cxl_dc_group_lock) and erases every member from both xarrays in place (C16); nothing of the group's bookkeeping is left to a release callback (the group's memory goes with the final `put_device(&group->dev)` once its children are released, cxl.h:626-629).
- **C37** "the lookup runs under cxl_rwsem.region read, teardown under write": **VERIFIED**.  extent.c:598 `lockdep_assert_held(&cxl_rwsem.region);` in cxl_resolve_extent(); mbox.c:1737-1738 `/* Excludes a region teardown, which releases its groups under the write lock */ guard(rwsem_read)(&cxl_rwsem.region);` in cxl_rm_pending(); extent.c:771 `guard(rwsem_write)(&cxl_rwsem.region);` in cxl_dax_region_release_groups().  The kernel-doc :576-579 states the same.

### S14 (lines 624-626, v2 pos 10)

- **C38** "In v2 groups are found on the host-wide list, not through cxlr->cxlr_dax": **VERIFIED**.  cxl_resolve_extent() (C35) never reads `cxlr->cxlr_dax`; `git grep 'cxlr->cxlr_dax' squashed-r19 -- drivers/cxl/core/extent.c` hits only cxl_validate_extent() (the add path) .  "[see the reply to Richard Cheng]": **N/A**.

### S16 (lines 672-676, v1 12 -> v2 pos 11 bac9655504)

- **C39** "unbind returned every group": **VERIFIED**.  drivers/dax/cxl.c:138 `devm_add_action_or_reset(dev, cxl_dax_region_release_extents, ...)` in cxl_dax_region_probe() (before the scan at :150), :104-107 `cxl_dax_region_release_extents()` -> `cxl_dax_region_release_groups(cxlr_dax)`; region_dax.c:119-122 `cxlr_dax_unregister()` releases the driver and then calls it again ("No group outlives its dax_region").
- **C40** "adds are gated until the scan ends": **VERIFIED**.  extent.c:288-293 `if (!existing && !smp_load_acquire(&cxlr->cxlr_dax->extents_scanned)) { dev_warn_ratelimited(dev, "DC extent DPA %pra: dax driver not ready, refusing\n", ...); return -EBUSY; }`; mbox.c:2580 `smp_store_release(&cxlr_dax->extents_scanned, !rc);` at the end of the scan; dax/cxl.c:93-97 remove -> `cxl_region_reset_extent_scan()` (region_dax.c:159-164 clears it under the write lock).
- **C41** "other regions' groups are only reached through a region-spanning tag that no region can hold online": **VERIFIED, with caveat**.  cxlr_dax_classify_extent() skips other regions' groups (`group->cxlr_dax != cxlr_dax`, :395 and :404), so a recovered extent is never classified DUPLICATE/OVERLAP against another region; a tag already online elsewhere is refused at online by register_tag_group() :94-98 (`"Tag %pUb already online on this host; refusing the group"`, -EBUSY) and cxl_online_group() then releases the *recovered* group's own extents, not the online region's.  Caveat (device-bug case, consistent with the "[note: ...]" line): within one scan, if the device lists two groups with overlapping DPA, the second is classified against the first (pending on `chain->tag_groups`) and `cxl_release_recovered()` sends a Release DC for the second group's ranges while the first goes online over the same DPA.
- "[note: the fresh sweep raises a residual case ...]": **N/A**.

### S18 (lines 699-700, v2 pos 11)

- **C42** "Handled by cxl_validate_extent() when the recovered extent is built (released back as invalid)": **VERIFIED**.  extent.c:273-278 `if (!length || start_dpa + length - 1 < start_dpa) { dev_err_ratelimited(dev, "DC extent DPA %#llx length %#llx (%pU): invalid length (firmware bug)\n", ...); return -EINVAL; }` (pos 11 :193-198 same); cxl_build_tag_group() mbox.c:1470-1476 `goto err_discard` -> :1498-1499 `if (existing) cxl_release_recovered(mds, tag, group);` which sends a Release DC for the whole listed group (:1431).  Note the whole group goes back, valid siblings included — that is what the bot's last paragraph objected to, so the answer agrees with the bot's description rather than contradicting it.
- **C43** "extents outside the decoder are not built": **INACCURATE**.  cxl_read_extent_list() mbox.c:2504-2506 sorts by `range_overlaps(dpa_range, &ext_range) ? recovered : outside`, but :2514-2519 then `list_for_each_entry(pos, recovered, list) { import_uuid(&tag, ...); if (!uuid_is_null(&tag)) extract_tag_group(outside, &tag, recovered); }` — every outside extent sharing a tag with a recovered one is moved to `recovered` and *is* built (that is the S15 "recovered whole" mechanism, line 728 of the same file).  Only outside extents with no matching tag are dropped (mbox.c:2569 `drop_extent_group(&outside)`).  Also, where a malformed extent lands depends on its shape: a zero length at DPA > 0 inside the decoder gives `end = start - 1`, still overlaps, goes to `recovered`; a wrapped length (small `end`) usually fails `range_overlaps()` and goes to `outside`, from where a matching tag pulls it back in.  Correction in section 3.

### S15 (lines 728-730, v2 pos 11)

- **C44** "a tag group is recovered whole (the rest of the group is pulled in from outside the decoder range); a partial-overlap extent fails validation and the whole group is released back": **VERIFIED**.  Pull-in: mbox.c:2514-2519 (C43).  Partial overlap: `range_overlaps()` stages it on `recovered`; cxl_validate_extent() then either fails `cxl_dpa_to_region(cxlmd, start_dpa, ...)` (start outside every decoder of this region -> -ENXIO, :280-282) or :311-316 `if (!range_contains(&ed_range, &ext_range)) { dev_err_ratelimited(&cxled->cxld.dev, "DC extent DPA %pra (%pU) is not fully in ED %pra\n", ...); return -ENXIO; }`; -> err_discard -> `cxl_release_recovered()` for the whole group (:1498-1499).

### S17 (lines 784-786, v2 pos 11)

- **C45** "the region and DPA read locks are held from the list read through online; the decoder is the dax region's pinned reference; -ENXIO if it left the region": **VERIFIED**.  mbox.c:2552-2556 `/* Held from the list read on: the decoder cannot change region mid-scan */ guard(rwsem_read)(&cxl_rwsem.region); guard(rwsem_read)(&cxl_rwsem.dpa); if (cxled->cxld.region != cxlr_dax->cxlr || !cxled->dpa_res) return -ENXIO;`, guards scoped over `cxl_read_extent_list()` :2568 and `cxl_add_pending(mds, &recovered, true)` :2577 (which onlines); :2526 `cxled = cxlr_dax->cxled` pinned at region_dax.c:83; region_dax.c:132-136 comment says p->targets[] is not read.  Pos 11 bac9655504 :2490-2493 identical.

## 3. Proposed corrections

### S6, lines 307-309 (C18; C16 wording tightened at the same time)

old:
```
Fixed in v2 by making the teardown synchronous: cxl_rm_tag_group()
erases and frees the members itself, nr_extents is a fixed member
count, and there is no deferred dc_extent_release().
```
new:
```
Fixed in v2 by making the teardown synchronous: cxl_rm_tag_group()
takes the group off the host-wide list and erases and unregisters
every member itself, nr_extents is a fixed member count, and
dc_extent_release() only frees the memory; no accounting is left to
a deferred release.
```

### S11, lines 510-511 (C33)

old:
```
In v2 cxl_resolve_extent() refuses a zero-length or wrapped record with
-EINVAL and it is held for retry, neither resolved nor acknowledged.
```
new (what the r19 code does):
```
In v2 cxl_resolve_extent() refuses a record whose end wraps below its
start with -EINVAL and cxl_rm_pending() holds it for retry, neither
resolved nor acknowledged.  A zero length at DPA 0 does not wrap: it
covers the whole address space, so it is -EINVAL while the memdev
holds any extent and acknowledged as untracked otherwise.
```
Alternative for Anisa: add `!length ||` to the check in cxl_resolve_extent(), as r19 did in
cxl_validate_extent() (extent.c:273), and keep the old answer.  fixes-squashed.md section 14
records the 12 Dec decision to change P05 only; that decision leaves the (0, 0) hole in P10.

### S18, lines 699-700 (C43)

old:
```
Handled by cxl_validate_extent() when the recovered extent is built
(released back as invalid); extents outside the decoder are not built.
```
new:
```
Handled by cxl_validate_extent() when the recovered extent is built:
the zero or wrapped length is refused as -EINVAL and the group it
belongs to is released back whole.  An extent outside the decoder's
range is built only if it shares a tag with one inside it; the rest
are dropped unread.
```

## 4. matrix-verdicts.md lines I disagree with

- **S11, lines 160-166**: "Now a zero-length or wrapped range returns -EINVAL and cxl_rm_pending() holds it".  Not for start_dpa 0 / length 0: `end` = ULLONG_MAX passes `end < start` (C33).  The matrix line should carry the same qualification as the corrected reply, or P10 should get the `!length` check.  (The ndctl test cited, test_zero_length_release, exercises a zero length at an owned extent's start, so it would not see this.)
- **S18, lines 197-198**: "for `outside` extents irrelevant".  Outside extents whose tag matches a recovered extent are pulled into `recovered` by extract_tag_group() and go through cxl_validate_extent() like any other (C43); a malformed one among them releases its whole group.  Not irrelevant, just handled by the same path.
- **S6, lines 93-95** (minor): "no get/put helpers: the group device's final put_device() is the one accounting point" is right, but "Say 'fixed member count, synchronous teardown' in the reply" led to the draft's "no deferred dc_extent_release()", which the code contradicts (C18).  The verdict itself stands.
- S1, S2, S3, S5, S7, S8, S9, S10, S12, S13, S14, S15, S16, S17: agree.

## 5. Other notes for the caller

- Numbering conventions.  No verdict above depended on the number-to-position mapping: each section was matched to its v2 commit by subject (table at the top).  "patch NN" references in the unquoted text, with the convention each uses:
  - L3 "its patch 03 and patch 04 messages": the bot's v1 mail numbers; v1 03/04 = v2 03/04, so unambiguous.
  - L124 "Alison raised on patch 04 (A17)": v1 04 = v2 04 (cxl/mem: Introduce DC event handlers), unambiguous.
  - The section headings "Re: [PATCH v1 NN/14] ..." are the bot's own subjects (v1 numbering, labelled as such); for 06, 10, 11 and 12 the v2 commit is position 5, 9, 10 and 11.
  - Elsewhere the drafts name functions, not patches, so no "patch NN" claim needed re-judging.
  - matrix-verdicts.md headings such as "P06 41afc9c4c0 cxl/extent: Handle DC Add Capacity events" and fixes-squashed.md's "P05/P10/P11/P13/P16" use v1-style numbers for the CXL half (that commit is v2 position 5, d7301e5877); the verdict lines I compared against were matched by item id (S-number), not by heading.
- S8/S9 at r19 specifically: the lock/function names in the draft match the tip exactly — `handle_dcd_chain_event()` holds `guard(device)(&mds->cxlds.cxlmd->dev)`; `cxl_dax_region_release_groups()` and `__cxl_process_extent_list()` hold `cxl_memdev_rwsem` for read and test `cxlmd->cxlds`; `cxl_memdev_shutdown()` clears `cxlmd->cxlds` under `cxl_memdev_rwsem` for write; the Release DC is `cxl_send_group_release(mds, group)` only when `mds` is non-NULL; the dax region records `cxled` and `cxlmd` with references.  r18/r19 changed only cxl_build_tag_group() (U16_MAX) and cxl_validate_extent() (length check), neither of which the S8/S9 text depends on.

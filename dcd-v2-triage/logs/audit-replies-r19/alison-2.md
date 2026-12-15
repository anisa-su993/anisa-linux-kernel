# Audit: dcd-v2-triage/replies/alison-schofield.md, second half (Release-Capacity section to end)

Snapshot audited: /tmp/claude-0/s/907188311055/scratchpad/audit-replies/alison-2/snapshot-alison-schofield.md
(md5 00e7cbf6b42e9420b11170cc7bcb477b, copied 2026-12-12 ~02:12 UTC). The reply file was being edited while
this audit ran (1362 -> 1371 lines; the A59 answer changed from "..., or that a dax device still uses, is held
for the device to retry" to the current text, which is accurate). Line numbers below are SNAPSHOT line numbers;
the audited range is the "[PATCH v1 11/14] Handle DC Release Capacity events" section (snapshot line 666, the
A59 answer at 685) to the end (1371). In the original 1362-line file this range began at line 681.

Tree: tag squashed-r19 (base 6628e7d4c6). Positions by `git rev-list --reverse 6628e7d4c6..squashed-r19`:
05 d7301e58 Add Capacity, 06 25211d9f misaligned, 10 8b52b9c1 Release Capacity, 11 bac96555 Read existing
extents when the dax region probes, 12 359c4eb8 Trace, 13 ddf14dda overflow re-read (new), 14 8179f32b Docs,
15-18 sysfs, 19-20 cxl_test mock, 21-30 DAX half.  v1 branch origin/dcd-dax-v1: v1 11/14 = v2 10, v1 12 = v2 11,
v1 13 = v2 12, v1 14 = v2 14 (v1 05, the watchdog, was dropped).

Numbering convention: the mail sections are headed with v1 numbers ("[PATCH v1 12/14]"), but per the
coordinator's instruction every "patch NN" inside an answer is judged against v2 numbering. Three answers use
the v1 number (A64 "the scan patch, 12"; closing paragraph "patch 07" and "patch 6"); each is flagged below
with both numbers.

## 1. Summary

| Verdict    | Count |
|------------|-------|
| VERIFIED   | 52    |
| INACCURATE | 8     |
| NOT-FOUND  | 0     |
| N/A        | 5     |
| Total      | 65    |

INACCURATE items: A64 (patch number 12 -> 11), A64 (forced-release exception stated without "DAX half"),
A73 (dev_warn -> dev_err), A87 (PMD_SIZE also remains), A95 (-ENXIO also when DCD is disabled),
closing para "sashiko's finding on patch 6" (v2 = 05), closing para "patch 07" (v2 = 06),
A93 "pre-existing extents inside the first half of the partition" (one is at 256M-320M of a 512M partition).

## 2. Claims

Format: lines | item | claim | verdict | evidence.

### [PATCH v1 11/14] Handle DC Release Capacity events -> v2 position 10 (8b52b9c1)

- 685-689 | A59 | changelog says a group whose invalidation fails is left out of the response, device may
  retry; in-use check belongs to the DAX series | VERIFIED | `git log -1 --format=%B 8b52b9c1`: "A group is
  also left out of the response when the region's cached lines cannot be invalidated. ... the host keeps the
  group rather than let it go with stale lines, and the device may retry." and "The DAX series that adds that
  capability also adds the check that an extent is not in use before it is released."

- 701-704 | A60 | cxl_resolve_extent() refuses zero-length/wrapped with -EINVAL; cxl_rm_pending() holds them
  with a warning; not released, not acked | VERIFIED | pos10 drivers/cxl/core/extent.c cxl_resolve_extent():
  `if (dpa_range.end < dpa_range.start) return -EINVAL;` (comment "A zero-length or wrapped range would pass
  range_contains()"); mbox.c cxl_rm_pending(): `if (rc) { ... dev_warn_ratelimited(dev, "DC release %pra (%pUb)
  names no owned extent; holding for retry\n", ...); continue; }` — the entry is neither moved to `acks` nor
  torn down. Changelog item 4 matches.

- 716-720 | A61 | groups found on host-wide list, not via cxlr->cxlr_dax; cxl_rm_pending() holds
  cxl_rwsem.region for read; teardown returns groups under the write lock | VERIFIED | cxl_resolve_extent():
  `lockdep_assert_held(&cxl_rwsem.region); ... list_for_each_entry(group, &cxl_dc_groups, node) { if
  (group->cxlr_dax->cxlmd != cxlmd) continue;`; cxl_rm_pending(): `guard(rwsem_read)(&cxl_rwsem.region);`;
  pos10 extent.c cxl_dax_region_release_groups(): `guard(rwsem_write)(&cxl_rwsem.region);`.

- 730 | A62 | RCU comment gone with the deferred release | VERIFIED | `git grep "RCU keeps entries live"
  squashed-r19 -- drivers/cxl` empty; pos10 extent.c has no rcu. v1 (c06037b0) extent.c:127/564 `kfree_rcu(dc_extent,
  rcu)` and dc_extent_release() doing the xa_erase — the deferred free that the comment referred to; v2
  cxl_rm_tag_group() tears down synchronously ("Every member leaves here, synchronously").

- 744-745 | A63 | lookup walks every group of the memdev, so a group in another region is found | VERIFIED |
  cxl_resolve_extent() iterates `cxl_dc_groups` filtered only by `group->cxlr_dax->cxlmd != cxlmd`.

- 761-763 | A64 | device releases held when invalidation fails; region teardown releases regardless |
  VERIFIED | pos10 cxl_flush_rm_tag_group(): `rc = cxl_region_invalidate_memregion(...); if (rc) return rc;`
  -> cxl_queue_group_release() returns rc, cxl_rm_pending() `continue`s (dev_dbg "deferred"). pos11
  cxl_dax_region_release_groups(): `cxl_region_invalidate_memregion(cxlr_dax->cxlr);` return value ignored, then
  `cxl_send_group_release(mds, group); cxl_rm_tag_group(group);` ("a failed invalidation is reported and the
  release goes on"; cxl_region_invalidate_memregion() itself dev_WARNs).

- 763-766 | A64 | "cxl_dax_region_probe() (the scan patch, 12) refuses to bring up a DC dax region ... except
  under CXL_REGION_INVALIDATION_TEST" | INACCURATE (patch number) | The check exists:
  pos11 drivers/cxl/core/region_dax.c cxl_region_add_existing_extents(): `if
  (!cpu_cache_has_invalidate_memregion() && !IS_ENABLED(CONFIG_CXL_REGION_INVALIDATION_TEST)) return -ENXIO;`
  called from cxl_dax_region_probe() (drivers/dax/cxl.c) with `goto err_remove`. But the scan patch is v2
  position 11 ("cxl/region: Read existing extents when the dax region probes"); 12 is its v1 number (v2 patch 12
  is the trace patch). Correction below.

- 766-767 | A64 | "held forever" only on hosts that never had DC capacity in use | N/A | inference from the
  two facts above, not a separate code claim.

- 767-770 | A64 | forced release and post-overflow missing capacity: failed invalidation reported and group
  given up regardless | INACCURATE (unqualified) | True only in the DAX half: tip extent.c
  cxl_flush_rm_tag_group(group, forced): `if (rc) { if (!forced) return rc; dev_err(..., "Tag %pUb: cache
  invalidation failed (%d); the device took the capacity back regardless\n", ...); }`, called with `true` from
  __cxl_dc_resync(). In the CXL half (positions 1-14, what this reply is about) a forced release and an
  unlisted extent after overflow `panic("%s: DC capacity forcibly released\n", ...)` (pos13 mbox.c; doc "The host
  can neither agree to it nor refuse it, and panics") — no invalidation is attempted. A75 (line 963) says this
  correctly; this sentence does not. Correction below.

- 787-788 | A65 | renames cxl_send_group_release(), cxl_queue_group_release(), cxl_flush_rm_tag_group(),
  cxl_rm_tag_group() | VERIFIED | pos5 extent.c `void cxl_rm_tag_group(...)`, `void cxl_send_group_release(...)`;
  pos10 extent.c `int cxl_flush_rm_tag_group(...)`, mbox.c `static int cxl_queue_group_release(...)`.
  Changelog item 3 of pos10 matches.

- 807-812 | A66 | one Release DC per chain kept | VERIFIED | cxl_rm_pending(): single
  `send_dc_response(cxl_mbox, CXL_MBOX_OP_RELEASE_DC, &acks, response, max_extents)` after the loop. (The
  "N+1 commands" argument is reasoning, not code.)

- 814-826 | A66 | response allocated before the first teardown; -ENOMEM drops the chain untouched; a refused
  command reported at error level with the count | VERIFIED | cxl_rm_pending(): `/* Allocated before any
  teardown: a torn-down group cannot be put back */ pl_size = dc_response_size(cxl_mbox,
  count_release_acks(mds, pending), &max_extents); ... if (!response) return -ENOMEM;` (before any
  cxl_queue_group_release); `dev_err(dev, "Failed to release %zu extents (%d); capacity stays assigned to the
  host\n", list_count_nodes(&acks), rc);`. Changelog item 5 matches.

- 826-829 | A66 | recovery: FM's next release acked (host holds nothing), next bind re-reads the list |
  VERIFIED | untracked -> cxl_resolve_extent() -ENXIO -> `list_move_tail(&pos->list, &acks)`; pos11
  cxl_dax_region_probe() -> cxl_region_add_existing_extents() on every bind.

### [PATCH v1 12/14] Read existing extents -> v2 position 11 (bac96555)

- 851-852 | A67 | subject "Read existing extents when the dax region probes"; scan from cxl_dax_region probe on
  every bind | VERIFIED | `git log -1 --format=%s bac96555` = "cxl/region: Read existing extents when the dax
  region probes"; drivers/dax/cxl.c cxl_dax_region_probe() calls cxl_region_add_existing_extents().

- 876-878 | A69 (also answers A68) | region and DPA locks held from list read through online; decoder is the
  dax region's pinned reference; -ENXIO if it left the region | VERIFIED | __cxl_process_extent_list():
  `guard(rwsem_read)(&cxl_rwsem.region); guard(rwsem_read)(&cxl_rwsem.dpa); if (cxled->cxld.region !=
  cxlr_dax->cxlr || !cxled->dpa_res) return -ENXIO;` then cxl_read_extent_list() and cxl_add_pending() under
  the same guards; pos5 region_dax.c `cxlr_dax->cxled = p->targets[0]; get_device(&cxlr_dax->cxled->cxld.dev);`.

- 894-898 | A70 | recovered extent that fails is released, not dropped; cannot be online capacity (unbind
  returned everything, adds refused until scan done) | VERIFIED | cxl_build_tag_group(): `if (existing)
  cxl_release_recovered(mds, tag, group);` (and changelog item 1: online failure released by
  cxl_online_group()); drivers/dax/cxl.c devres `cxl_dax_region_release_extents` registered in probe;
  cxl_validate_extent(): `if (!existing && !smp_load_acquire(&cxlr->cxlr_dax->extents_scanned)) ... return -EBUSY;`
  cxl_dax_region_remove() -> cxl_region_reset_extent_scan().

- 909 | A71 | %u for the u32 counters | VERIFIED | `dev_dbg(dev, "Got extent list %u-%u of %u generation Num:%u\n",`.

- 917 | A72 | stray space removed | VERIFIED | `for (int i = 0; i < nr_returned; i++) {`.

- 934-937 | A73 | group recovered whole; rest of each tag group pulled from the remainder; partial overlap
  fails validation and whole group released | VERIFIED | cxl_read_extent_list(): `stage_pending_extent(
  range_overlaps(dpa_range, &ext_range) ? recovered : outside, extent)` then `extract_tag_group(outside, &tag,
  recovered)`; cxl_validate_extent(): `if (!range_contains(&ed_range, &ext_range)) ... return -ENXIO;` ->
  cxl_build_tag_group() fails -> cxl_release_recovered().

- 937 | A73 | "with a dev_warn if that release fails" | INACCURATE | cxl_release_recovered():
  `dev_err(mds->cxlds.dev, "Tag %pUb: failed to release recovered extents (%d); capacity stays assigned to the
  host\n", tag, rc);` — error level, and changelog item 6 says "reported at error level". Correction below.

- 950 | A74 | LIST_HEAD(recovered) | VERIFIED | __cxl_process_extent_list(): `LIST_HEAD(recovered); LIST_HEAD(outside);`
  and `cxl_add_pending(mds, &recovered, true)`.

- 960-965 | A75 | separate patch with that subject; drops open chain first, then re-reads; this half panics for
  unlisted held capacity like a forced release; DAX half releases what is not in use and returns still-listed
  members with a Release DC | VERIFIED | pos13 subject "cxl/mem: Read the extent list when the DC event log
  overflows"; its diff: `/* The lost records may be the rest of an open chain: drop it too */ ...
  cxl_dc_chain_abort(mds);` and `panic("%s: DC capacity forcibly released\n", dev_name(dev));`; tip mbox.c
  __cxl_dc_resync(): `cnt = stage_listed_members(group, &listed, &acks); if (cxl_flush_rm_tag_group(group,
  true)) panic(...)` (-EBUSY = in use) then `cxl_send_dc_response(mds, CXL_MBOX_OP_RELEASE_DC, &acks)`.

- 984 | A76 | if-block simplified as proposed | VERIFIED (hunk moved) | The hunk now lives in position 05
  (Add Capacity), region_dax.c: `if (cxlr->mode == CXL_PARTMODE_DYNAMIC_RAM) { cxlr_dax->cxled =
  p->targets[0]; get_device(&cxlr_dax->cxled->cxld.dev); cxlr_dax->cxlmd = ...; get_device(...); }` — no
  separate `if (cxlr_dax->cxled)`. Pos11 changelog item 2 notes the move. Consider saying "Done, in the Add
  Capacity patch now (05)".

- 1004-1006 | A77/A78 | probe fails; devres action registered before the scan returns recovered groups |
  VERIFIED | drivers/dax/cxl.c: `rc = devm_add_action_or_reset(dev, cxl_dax_region_release_extents, cxlr_dax);
  if (rc) goto err_remove; rc = cxl_region_add_existing_extents(cxlr_dax); if (rc) goto err_remove;` ->
  `return rc;` (devres runs on probe failure).

### [PATCH v1 13/14] Trace -> v2 position 12 (359c4eb8)

- 1025 | A79 | "dynamic capacity changes" | VERIFIED | commit body: "User space can use trace events for
  debugging dynamic capacity changes."
- 1035 | A80 | DCER | VERIFIED | trace.h: ` * Dynamic Capacity Event Record - DCER`.
- 1045 | A81 | "Region configuration updated" | VERIFIED | `{ DCD_REGION_CONFIGURATION_UPDATED, "Region configuration updated" }`.
- 1055 | A82 | host_id dropped | VERIFIED | no `hostid`/`host_id` field in TRACE_EVENT(cxl_dynamic_capacity); changelog item 1.
- 1065 | A83 | flags byte traced | VERIFIED | `__field(u8, flags)`, `__entry->flags = rec->flags;`, printk `flags='%#x'`.
- 1074 | A84 | field is shared_extn_seq everywhere | VERIFIED | trace entry `__field(u16, shared_extn_seq)`,
  printk `shared_extn_seq=%d`, struct cxl_extent `shared_extn_seq` (extent.c), sysfs attr
  `DEVICE_ATTR_RO(shared_extn_seq)` (pos16); `git grep shared_extent_seq squashed-r19` empty.

### [PATCH v1 14/14] Documentation -> v2 position 14 (8179f32b), Documentation/driver-api/cxl/linux/cxl-driver.rst

- 1097 | A85 | validation described per tag group | VERIFIED | "The host holds the offered extents until the
  chain closes, then goes through them one tag group at a time. ... A tag group is accepted whole or not at
  all ... So a group is dropped if any of its extents breaks one of these rules:".
- 1104 | A86 | watchdog text gone | VERIFIED | grep -i "watchdog\|20 seconds" in the file: none; v1 05 (watchdog) dropped.
- 1126-1127 | A87 | only cxl_region, dax_region, tag_groupX.Y, extentX.Y remain in :code: | INACCURATE
  (minor) | No helper names/paths remain (grep cxl_validate_group, drivers/cxl, cxl_tag_register,
  dc_tag_group_teardown: none in the DCD section), but `:code:`PMD_SIZE`` (line 703) also remains, a kernel
  macro rather than a user-visible name. Correction below.
- 1139 | A88 | no "Recovery" reference | VERIFIED | grep "Recovery" in the section: none.
- 1153 | A89 | "Release Dynamic Capacity command, 4803h" | VERIFIED | "A host may issue a Release Dynamic
  Capacity command (Section 8.2.10.9.9.4, opcode 4803h)"; "Release Dynamic Capacity Response" no longer appears.
- 1168-1169 | A90 | policy stated for device release, teardown, bind | VERIFIED | device: "If the invalidation
  fails the group is left out of the response, so the host keeps the capacity and the device may retry";
  teardown: "This teardown cannot be refused: if the invalidation fails, the failure is reported and the groups
  are returned all the same"; bind: "A host that cannot invalidate CPU caches for the region could never give
  capacity back (see below), so the dax_region driver does not bind to a dynamic capacity region there."
- 1182 | A91 | reclaimed | VERIFIED | "left over from a host crash that has not yet been reclaimed".

### Cover letter reply

- 1203-1204 | A92 | blurb for v2 | N/A (will do).
- 1214 | A94 | dynamic_ram | N/A (cover-letter text to be written; the ABI selector is `dynamic_ram` at pos2 cxl_dc_modes[]).
- 1224-1226 | A95 | -EINVAL when no matching partition; "-ENXIO only when the partition exists but has no
  capacity" | INACCURATE | pos2 hdm.c cxl_dpa_set_part(): `if (part >= cxlds->nr_partitions) { ... return
  -EINVAL; } if (!resource_size(&cxlds->part[part].res)) { ... return -ENXIO; }` — but pos2
  drivers/cxl/core/port.c mode_store(): `if (mode == CXL_PARTMODE_DYNAMIC_RAM && !cxled_dcd_enabled(cxled))
  return -ENXIO;` before cxl_dpa_set_part() is reached, and `if (cxl_dc_mode_parse(buf, ...)) return -EINVAL;`
  for an unknown string. Alison's own mail names the DCD-disabled -ENXIO; "only" is wrong. Correction below.
- 1235 | A96 | directory layout in cover letter | N/A (will do).
- 1248-1250 | A97 | attribute shared_extn_seq like struct, trace, docs; libcxl reads it | VERIFIED | pos16
  Documentation/ABI/testing/sysfs-bus-cxl `What: /sys/bus/cxl/devices/dax_regionX/tag_groupX.Y/extentX.Y/shared_extn_seq`,
  extent.c `static DEVICE_ATTR_RO(shared_extn_seq);`; ndctl-extents (ndctl-part-1) cxl/lib/libcxl.c:1320
  `sprintf(path, "%s/shared_extn_seq", extent_path);` (the libcxl accessor is still named
  cxl_extent_get_shared_extent_seq(), which is API not sysfs).
- 1258-1261 | A98 | every patch authored by Ira or anisa.su@samsung.com; S-o-b chains match | VERIFIED |
  `git log --format='%an <%ae>'` over the 30 commits: 17 Ira Weiny <iweiny@kernel.org>, 13 Anisa Su
  <anisa.su@samsung.com>; all 30 carry `Signed-off-by: Anisa Su <anisa.su@samsung.com>`; the only gmail
  addresses are Fan Ni's R-b/T-b tags (pos1, pos16).
- 1269-1270 | A99 | sharable -> shareable throughout; selectors dynamic_ram_shareable[_ro] | VERIFIED |
  `git grep -i sharable squashed-r19 -- drivers/cxl drivers/dax Documentation/ABI Documentation/driver-api/cxl
  tools/testing/cxl include/cxl` empty; pos2 cxl_dc_modes[]: `{ "dynamic_ram_shareable", true, false }`,
  `{ "dynamic_ram_shareable_ro", true, true }`.

- 1272-1283 closing para 1:
  - same-chain duplicate/overlap dropped | VERIFIED | pos5 extent.c cxlr_dax_classify_extent() checks
    `chain->group` and `chain->tag_groups` before the online list; cxl_add_extent(): `case CXL_EXT_DUPLICATE:
    dev_warn_ratelimited(..., "Extent %pra already accepted; dropping group\n", ...); return -EEXIST; case
    CXL_EXT_OVERLAP: return -ENXIO;` (the group is dropped by cxl_build_tag_group()).
  - "sashiko's finding on patch 6" | INACCURATE (numbering) | S7 is filed under matrix P06 = v1 06 "Handle DC
    Add Capacity events" = v2 position 05; v2 patch 06 is the alignment patch. Correction below.
  - zero-length Release refused | VERIFIED | see A60.
  - patch 1 habanalabs hunk gone | VERIFIED (current state) | `git show --stat 11cf855c` lists only
    drivers/cxl/core/{core.h,mbox.c,memdev.c,region.c}. (That it "had picked up" the hunk earlier is history, not checkable here.)
  - mock refuses an Add response overlapping accepted capacity | VERIFIED | pos20 tools/testing/cxl/test/mem.c
    dc_accept_extent(): `/* Invalid Physical Address: a range already added (CXL r4.0 8.2.10.9.9.3) */
    xa_for_each(&mdata->dc_accepted_exts, ...) { if (start < acc->dpa_start + acc->length && acc->dpa_start <
    start + length) { dev_err(dev, "Extent %#llx-%#llx overlaps accepted extent ..."); return -EINVAL; } }`.
  - ndctl tests for both | VERIFIED | ndctl-extents/test/cxl-dcd.sh: test_reject_chain_duplicate() (l.435),
    test_zero_length_release() (l.488), both in the run list (l.930-931).

- 1284-1298 closing para 2:
  - alignment judged on HPA "(patch 07, see there)" | INACCURATE (numbering) | code VERIFIED at pos6
    (25211d9f) extent.c: `hpa = cxled->cxld.hpa_range.start + (start_dpa - cxled->dpa_res->start); if
    (!IS_ALIGNED(hpa, PMD_SIZE) || !IS_ALIGNED(length, PMD_SIZE))`, changelog item 1 "Alignment is judged on
    the host physical address". But that is v2 position 06; 07 is its v1 number (v2 07 is "Validate DC extents
    against their partition"). Correction below.
  - DC event log drained after the four standard logs | VERIFIED | pos20 mbox.c cxl_mem_get_event_records():
    FATAL, FAIL, WARN, INFO then `if (cxl_dcd_supported(mds) && (status & CXLDEV_EVENT_STATUS_DCD))
    cxl_mem_get_records_log(mds, CXL_EVENT_TYPE_DCD);`.
  - devres dropping an open chain registered late in cxl_mem_probe() | VERIFIED | pos20 drivers/cxl/mem.c:
    after devm_cxl_add_endpoint()/attach->probe(): `/* An open DC event chain goes with the driver. Registered
    this late so that a probe that fails and is retried does not drop a chain. */ ...
    devm_add_action_or_reset(dev, cxl_drop_dc_chain, mds);`.
  - after overflow the chain is dropped first | VERIFIED | pos13 (see A75); tip cxl_dc_resync(): `if
    (!list_empty(&mds->dc_chain.pending_extents) || mds->dc_chain.discard) cxl_dc_chain_abort(mds); __cxl_dc_resync(mds);`.
  - DAX half: forced release handled by re-reading the list; still-listed members returned with a Release DC |
    VERIFIED | tip mbox.c handle_dcd_chain_event(): `else { /* Forced: ... Its extent list, not these records,
    says what the host lost. */ __cxl_dc_resync(mds); rc = 0; }`; __cxl_dc_resync() as under A75.
  - dynamic_ram_1 re-evaluated when cxl_event_config() turns DCD off after the memdev registered; shareable/
    read_only visible once DSMAS applied, like qos_class | VERIFIED | pos20 drivers/cxl/pci.c:
    `cxlmd = devm_cxl_add_classdev(cxlds); ... dcd_supported = cxl_dcd_supported(mds); rc =
    cxl_event_config(host_bridge, mds, irq_avail); ... /* cxl_event_config() may have disabled DCD;
    dynamic_ram_1 is keyed on it */ if (dcd_supported && !cxl_dcd_supported(mds)) cxl_memdev_update_perf(cxlmd);`
    (cxl_memdev_update_perf() does sysfs_update_group() on cxl_memdev_dynamic_ram_1_attribute_group);
    memdev.c cxl_dynamic_ram_1_visible(): `if ((a == &dev_attr_dynamic_ram_1_shareable.attr || a ==
    &dev_attr_dynamic_ram_1_read_only.attr) && !part->dsmas_applied) return 0;` next to the qos_class test.

### Testing reply (A93)

- 1328-1337 | A93 | series ends with 4 sysfs commits + 2 mock commits; nothing dax in them; cxl_walk_cel()
  forces DCD off for real devices; mock enables it | VERIFIED | positions 15 "Expose dynamic ram 1 partition in
  sysfs", 16 "Expose dc_extent information in sysfs", 17 "Expose tag group uuid and size in sysfs", 18 "Add
  create_dynamic_ram*_region to root decoders", 19 "Make event logs dynamic", 20 "Add DC Regions to mock mem
  data"; none touches drivers/dax (stat: ABI doc, cdat.c, memdev.c, pci.c, extent.c, cxl.h, core.h, port.c,
  region.c, tools/testing/cxl/*). pos20 mbox.c cxl_walk_cel(): `/* Disabled until event handling implemented.
  */ ... mds->dcd_supported = false;`; pos20 tools/testing/cxl/test/mem.c: `/* cxl_walk_cel() forces DCD off
  until the dax plumbing lands; the mock devices are the one place ... */ mds->dcd_supported = true;`.
- 1339-1341 | A93 | ndctl-part-1 in github.com/anisa-su993/anisa-ndctl, 18 tests, nothing needing a DAX
  device | VERIFIED | clone .../src/ndctl-extents on branch ndctl-part-1, origin
  https://github.com/anisa-su993/anisa-ndctl; test/cxl-dcd.sh run list (l.920-938) has exactly 18 calls:
  pre_existing_extents, untagged_extents_not_grouped, shared_extent_inject, seq_integrity_gap,
  cross_more_uniqueness, alignment_rejection, destroy_region_without_extent_removal, reject_overlapping,
  reject_duplicate, reject_chain_duplicate, zero_length_release, group_all_or_nothing,
  shared_group_all_or_nothing, two_regions, group_spanning_regions, more_bit, driver_reload, event_reporting.
  No forced/overflow test in that file.
- 1341-1350 | A93 | the enumerated scenarios | VERIFIED | mapping: pre-existing -> test_pre_existing_extents;
  untagged independent -> test_untagged_extents_not_grouped; More bit -> test_more_bit; tag spanning two
  regions -> test_group_spanning_regions; tag reused in a second Add -> test_cross_more_uniqueness;
  re-offered/overlapping/duplicate in chain -> test_reject_duplicate, test_reject_overlapping,
  test_reject_chain_duplicate; misaligned -> test_alignment_rejection; shareable sequence gap ->
  test_seq_integrity_gap; zero-length Release -> test_zero_length_release; release as a More-chain ->
  test_shared_extent_inject (`remove_extent ... "$test_tag_b" 1 0` then `... "" 1`, l.759-760); Add refused
  before bind / accepted after -> test_driver_bring_up (via test_driver_reload); extents returned on unbind ->
  test_driver_tear_down; region destroyed with extents -> test_destroy_region_without_extent_removal.
- 1350 | A93 | recovered extents crossing a decoder not covered | VERIFIED | no such test in the run list.
- 1350-1351 | A93 | "the mock places its pre-existing extents inside the first half of the partition" |
  INACCURATE | pos20 tools/testing/cxl/test/mem.c pre_ext_info[]: `{ .offset = SZ_128M, .length = SZ_64M,
  .tag = "" }, { .offset = SZ_256M, .length = SZ_64M, .tag = "deadbeef-..." }` on a DC partition of
  `decode_length = SZ_512M` / `length = SZ_512M`. The second pre-extent occupies 256M-320M, the start of the
  second half. Correction below.
- 1351-1352 | A93 | forced-release and log-overflow tests stay with the DAX half | VERIFIED |
  .../src/anisa-ndctl (branch dcd-v2-tests) test/cxl-dcd.sh has test_log_overflow(), test_log_overflow_group(),
  test_forced_release(); ndctl-part-1's file has none.
- 1364-1367 | A93 | kunit help welcome | N/A.

## 3. Proposed corrections (old -> new, snapshot line numbers)

### A64, lines 763-764 (patch number)
old:
    regardless, because it cannot be refused; and cxl_dax_region_probe()
    (the scan patch, 12) refuses to bring up a DC dax region at all on a
new:
    regardless, because it cannot be refused; and cxl_dax_region_probe()
    (the scan patch, 11 in v2) refuses to bring up a DC dax region at all on a

### A64, lines 767-770 (forced-release exception is DAX-half behaviour)
old:
    only exists on hosts that never had DC capacity in use.  A forced
    release, and capacity found missing after a log overflow, are the
    exception: the device has already taken the capacity back, so a failed
    invalidation is reported and the group is given up regardless.
new:
    only exists on hosts that never had DC capacity in use.  A forced
    release, and capacity found missing after a log overflow, are the
    exception: the device has already taken the capacity back.  In this
    half the host panics; in the DAX half a failed invalidation is
    reported and the group is given up regardless.

### A73, lines 936-937 (log level)
old:
    the remainder; a partial overlap fails validation and the whole group is
    released, with a dev_warn if that release fails.
new:
    the remainder; a partial overlap fails validation and the whole group is
    released, with a dev_err if that release fails.

### A87, lines 1126-1127 (PMD_SIZE also remains)
old:
    Static helper names and file paths are out and only the user-visible
    names (cxl_region, dax_region, tag_groupX.Y, extentX.Y) remain.
new:
    Static helper names and file paths are out; what remains in code font
    is the user-visible names (cxl_region, dax_region, tag_groupX.Y,
    extentX.Y) and PMD_SIZE, which the alignment rule is stated in terms of.

### A95, lines 1224-1226 (-ENXIO also when DCD is disabled)
old:
    The error from a mode write for a decoder whose device has no matching
    partition is -EINVAL, with -ENXIO only when the partition exists but has
    no capacity.
new:
    The error from a mode write for a decoder whose device has no matching
    partition is -EINVAL, as for an unknown string; -ENXIO is returned when
    DCD is disabled on the memdev, and when the partition exists but has
    no capacity.  The cover letter will say so.

### Closing paragraph, line 1276 (v1 number for the Add patch)
old:
    dropped by the host (your point [A30] and sashiko's finding on patch 6
new:
    dropped by the host (your point [A30] and sashiko's finding on patch 05
(v1 06 "Handle DC Add Capacity events" is v2 position 05; the classify code is in that commit.)

### Closing paragraph, line 1286 (v1 number for the alignment patch)
old:
    the DPA (patch 07, see there); the DC event log is drained after the
new:
    the DPA (patch 06, see there); the DC event log is drained after the
(v1 07 "Drop misaligned DCD extent groups" is v2 position 06.)

### A93, lines 1350-1351 (mock pre-extent placement)
old:
    covered yet; the mock places its pre-existing extents inside the first
    half of the partition.  The forced-release and log-overflow recovery
new:
    covered yet; the mock's two pre-existing extents (64M at 128M and at
    256M of a 512M partition) both sit inside one decoder's range.  The
    forced-release and log-overflow recovery

## 4. matrix-verdicts.md lines I disagree with

- Line 190: "Failed release is dev_warn now (A73 second half): VERIFIED." — Wrong. pos11
  cxl_release_recovered() uses dev_err(); the pos11 changelog item 6 says "reported at error level". Should
  read "dev_err now".
- Line 174: "A59 changelog mentions held groups on cache-inval failure: VERIFIED." — Correct for the current
  reply text. The earlier reply text (visible at the start of this audit) additionally claimed the changelog
  says a group "that a dax device still uses" is held; the pos10 changelog does not say that (it says the DAX
  series adds the in-use check). The reply has since been fixed; the matrix line is fine.
- Lines 28-29 (P02) correctly record "mode_store returns -ENXIO when DCD disabled ... cover letter must say
  -EINVAL/-ENXIO accordingly (A95)"; the reply's A95 answer contradicts the matrix by saying -ENXIO "only" for
  no capacity. Matrix right, reply wrong.
- Lines 212-213: "A87 ... VERIFIED (only cxl_region, dax_region, tag_groupX.Y, extentX.Y, PMD_SIZE)" — the
  matrix lists PMD_SIZE; the reply omits it and says "only" the four user-visible names remain. Matrix right,
  reply incomplete.
- Line 177-179 (A64): the matrix states the policy for probe/teardown but says nothing about the
  forced-release / overflow "exception" sentence the reply adds; that sentence describes DAX-half behaviour
  (tip) and is false for the CXL half, where the host panics. Not a matrix error, but the matrix did not
  catch it.
- Lines 221-223 (A93): the matrix does not cover the reply's "first half of the partition" statement, which is
  wrong (second pre-extent at 256M-320M of 512M).
- No disagreement on A60-A63, A65-A72, A74-A86, A88-A91, A97-A99.

## 5. Notes

- Mapping note for the caller: the brief's "v1 patch N = v2 position N" holds only for 01-04 and 14; v1 05
  (watchdog) was dropped, so v1 06..13 = v2 05..12, and v2 13 (overflow re-read) is new. All three "patch NN"
  references in this range use v1 numbers.
- The A76 hunk moved from the scan patch to position 05 (Add Capacity); "Done." is accurate but the reader of
  the v1 12/14 thread will not find it in the v2 11 diff.
- A64's "cxl_dax_region_probe() ... refuses" is literally implemented in cxl_region_add_existing_extents()
  (drivers/cxl/core/region_dax.c), which the probe calls and whose -ENXIO fails the probe; close enough, not flagged.

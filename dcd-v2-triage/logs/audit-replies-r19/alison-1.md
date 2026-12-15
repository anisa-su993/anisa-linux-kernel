# Audit: dcd-v2-triage/replies/alison-schofield.md, lines 1-680

Tree: /home/user/anisa-linux-kernel, tag `squashed-r19` (v2), branch `origin/dcd-dax-v1` (v1).
Every claim was checked against `git show <sha>:<path>` / `git log -1 --format=%B <sha>`; report files were not trusted.

## 0. Series numbering: the task premise is wrong for v1 patches 06-14

`git rev-list --reverse 6628e7d4c6..squashed-r19` vs `..origin/dcd-dax-v1`:

| v1 # | v1 subject | v2 position | v2 sha |
|---|---|---|---|
| 05 | cxl/mem: Add 20 second timeout for stalled DC event chains | dropped | - |
| 06 | cxl/extent: Handle DC Add Capacity events | 05 | d7301e5877c4 |
| 07 | cxl/mem: Drop misaligned DCD extent groups | 06 | 25211d9f7427 |
| 08 | cxl/extent: Validate DC extent partition | 07 | e98439b51f5f (subject now "Validate DC extents against their partition") |
| 09 | cxl/mem: Enforce tag-group semantics | 08 | 07a1b531b431 |
| 10 | cxl/extent: Enforce cross-region tag uniqueness | 09 | 9a8205d8f86e |
| 11 | cxl/extent: Handle DC Release Capacity events | 10 | 8b52b9c1395d |
| 12 | cxl/region: Read existing extents ... | 11 | bac9655504d1 |
| 13 | cxl/mem: Trace Dynamic capacity Event Record | 12 | 359c4eb859d4 |
| 14 | Documentation/cxl: Document DCD extent handling | 14 | 8179f32bde52 (13 is the new overflow patch ddf14dda6131) |

So "patch 06" in Alison's mail is v2 position 05, not 06. All verification below uses the v2 position that
actually carries the subject of the mail section. The reply itself mixes the two numberings (A44 says
"patch 05" = v2; A34 says "scan patch (12)" = v1), see A34 below.

## 1. Summary

| Verdict | Count |
|---|---|
| Claims checked | 46 |
| VERIFIED | 37 |
| INACCURATE | 5 (A28 minor wording, A34 patch number, A39, A47, A59) |
| NOT-FOUND | 0 |
| N/A | 4 |

## 2. Per-claim entries

Line numbers refer to dcd-v2-triage/replies/alison-schofield.md.

### Header, L1-9 — N/A
Statements about what was answered on list and when; not checkable in the tree.

### A15, L31-41 (follow-up on v1 04; end state = tip 991ec730908f)
1. "one chain is answered at a time under the memdev's chain lock" — VERIFIED. tip drivers/cxl/core/mbox.c:1806-1807 in handle_dcd_chain_event(): `guard(device)(&mds->cxlds.cxlmd->dev);` then `guard(mutex)(&chain->lock);`; cxlmem.h `struct mutex lock; /* chain state: event path vs existing-extent scan */`.
2. "a region teardown sends its Release DC chain under the region lock, so the empty response of an aborted chain cannot land inside it" — VERIFIED. tip extent.c:771 cxl_dax_region_release_groups(): `guard(rwsem_write)(&cxl_rwsem.region);` and mbox.c cxl_dc_chain_abort(): `/* A region teardown sends its Release DC chain under the write lock and not the chain lock: keep this response out of it. */ guard(rwsem_read)(&cxl_rwsem.region);` (present from P05 d7301e5877c4 on).
3. "Unrelated commands ... can still run between two payloads of one response" — VERIFIED. send_one_response() builds one `struct cxl_mbox_cmd` and calls `cxl_internal_send_cmd(cxl_mbox, &mbox_cmd)` per payload; cxl_send_dc_response() loops over payloads with CXL_DCD_EVENT_MORE; no mailbox-wide lock is held across the loop.
4. "worth settling on the list ... for v3" — N/A.

### A24, L53-58 (v1 05, dropped)
1. "v2 drops this patch" — VERIFIED. No commit with that subject in 6628e7d4c6..squashed-r19; `git grep 'timeout_work\|watchdog\|20 s' squashed-r19 -- drivers/cxl drivers/dax Documentation/driver-api/cxl tools/testing/cxl` returns nothing.
2. "The chain mutex this patch introduced" (v1 claim) — VERIFIED. v1 eda57d1df423 adds to cxlmem.h `struct mutex lock; /* chain state, against the watchdog */` and `mutex_init(&mds->dc_chain.lock);`.
3. "now arrives with the existing-extent scan (the second user of the chain state) in the patch that reads the extent list at dax region probe" — VERIFIED. First v2 commit touching `dc_chain.lock` is P11 bac9655504d1 "cxl/region: Read existing extents when the dax region probes": cxlmem.h `+ struct mutex lock; /* chain state: event path vs existing-extent scan */`; its Changes 3: "The chain mutex is introduced here, where the existing-extent scan becomes the second user of mds->dc_chain".
4. "The FM API add and release are each a single command" — N/A (spec statement).

### A25, L89 — VERIFIED
P05 d7301e5877c4 body (above `---`): only "previously accepted extent" matches /previous|this commit|subsequent/; no "previous commit"/"This commit"/"subsequent commits". Note: Changes item 6 (below the `---` cut line, not part of the committed message) says "since the previous patch".

### A26, L99 — VERIFIED
P05 body: "reported accepted in the Add Dynamic Capacity Response."

### A27, L113-115 — VERIFIED
P05 extent.c: `int cxl_online_tag_group(...)` (l.467), `void cxl_rm_tag_group(...)` (l.416), `bool is_cxl_dc_extent(struct device *dev)` + EXPORT_SYMBOL_NS_GPL (l.105-109), `struct cxl_dc_extent` (cxl.h l.349); mbox.c:1245 `void cxl_send_group_release(struct cxl_memdev_state *mds, struct cxl_dc_tag_group *group)`. `git grep discard_tag_group d7301e5877c4 -- drivers/cxl` and at tip: nothing.

### A28, L136-139 — INACCURATE (minor wording)
Behaviour matches: cxl_rm_tag_group() (P05 extent.c:416-429) walks `xa_for_each(&group->dc_extents, ...)` calling dc_extent_destroy(), which does `xa_erase(&group->dc_extents, dc_extent->seq_num)` and device_unregister()/put_device()/kfree(); ends with `put_device(&group->dev)`; `nr_extents--` appears nowhere in the tree (only `(*group)->nr_extents++` in tag_group_insert_extent()); dc_extent_release() is `kfree(dc_extent);` only.
Discrepancy: "erases the members from the xarrays" (plural) — there is one xarray now, `group->dc_extents`; the per-region `cxlr_dax->dc_extents` xarray Alison quoted is gone (P05 Changes 8: "one host-wide list instead of a per-region xarray").

### A29, L150 — VERIFIED
P05 extent.c:166-171 cxl_validate_extent(): `if (!length || start_dpa + length - 1 < start_dpa) { dev_err_ratelimited(..."DC extent DPA %#llx length %#llx (%pU): invalid length (firmware bug)\n"...); return -EINVAL; }`, before cxl_dpa_to_region().

### A30, L169-173 — VERIFIED
P05 extent.c:223-255 cxlr_dax_classify_extent(): checks `chain->group` (group being assembled), then `list_for_each_entry(group, &chain->tag_groups, pending_online)` (groups built earlier in this chain), then `cxl_dc_groups` (online). cxl_add_extent() returns -EEXIST (DUPLICATE, "Extent %pra already accepted; dropping group") / -ENXIO (OVERLAP); cxl_build_tag_group() `goto err_discard` -> cxl_rm_tag_group(); cxl_add_pending() drops the group before `cxl_send_dc_response(mds, CXL_MBOX_OP_ADD_DC_RESPONSE, pending)`.

### A31, L180-181 — VERIFIED
P05 extent.c:292 `static int tag_group_insert_extent(...)`; `int cxl_add_extent(...)` (l.343) runs validate -> classify -> build -> insert.

### A32, L190-192 — VERIFIED
P05 extent.c:299-304: `/* Several decoders may map one DC region (r4.0 9.13.3) */ if (*group && (!uuid_equal(...) || (*group)->cxlr_dax != cxlr_dax)) { kfree(dc_extent); return -EINVAL; }`.

### A33, L229-230 — VERIFIED
P10 8b52b9c1395d extent.c:521 `int cxl_flush_rm_tag_group(struct cxl_dc_tag_group *group)`; `git grep -i flush 8b52b9c1395d -- drivers/cxl/core/extent.c` finds only that function's name/kernel-doc, the "Exclude a release flush" comment is gone. P10 Changes 3 credits the renames to Alison.

### A34, L239-246
1. "Still ignored, on purpose, and now documented in the code, the changelog and cxl-driver.rst: a region teardown cannot be refused" — VERIFIED. P05 extent.c:459 `cxl_region_invalidate_memregion(cxlr_dax->cxlr);` return unused; comment l.431-434 "a failed invalidation is reported and the release goes on" (cxl_region_invalidate_memregion() itself does `dev_WARN(&cxlr->dev, "Failed to synchronize CPU cache state\n")`); P05 body "A teardown cannot be refused, so a failed invalidation is reported and the groups are returned all the same."; P14 cxl-driver.rst:772-774 "This teardown cannot be refused: if the invalidation fails, the failure is reported and the groups are returned all the same."
2. "in the scan patch (12) of this series" — INACCURATE. In v2 the scan patch "cxl/region: Read existing extents when the dax region probes" is position 11/14 (bac9655504d1); 12 is the trace patch. (12 is the v1 number; the same reply file uses v2 numbering at A44 "patch 05".)
3. "cxl_dax_region_probe() refuses a DC region on a host without cpu_cache_has_invalidate_memregion() (except under CXL_REGION_INVALIDATION_TEST for cxl_test)" — VERIFIED (behaviour). P11 region_dax.c cxl_region_add_existing_extents(): `/* Capacity that cannot be invalidated could never be given back */ if (!cpu_cache_has_invalidate_memregion() && !IS_ENABLED(CONFIG_CXL_REGION_INVALIDATION_TEST)) return -ENXIO;`, called from cxl_dax_region_probe() in drivers/dax/cxl.c (`rc = cxl_region_add_existing_extents(cxlr_dax); if (rc) goto err_remove;`). Note the test lives in cxl_region_add_existing_extents(), not in the probe function itself.

### A35, L257-259 — VERIFIED
Same evidence as A28: no nr_extents--, no get/put helpers, single `put_device(&group->dev)` in cxl_rm_tag_group().

### A36, L271-275 — VERIFIED
P05 mbox.c:1378-1416 cxl_build_tag_group(): `int group_cnt = 0;` ... `rc = cxl_add_extent(mds, &pos->extent, group_cnt);` ... `group_cnt++;`; before the loop `if (list_count_nodes(group) > U16_MAX + 1) { dev_err(dev, "Tag %pUb: more than %d extents; dropping group\n", tag, U16_MAX + 1); rc = -E2BIG; goto err_discard; }`. No `seq_num = -1`.

### A37, L290-295 — VERIFIED
P05 cxl_add_pending(): `rc = cxl_send_dc_response(mds, CXL_MBOX_OP_ADD_DC_RESPONSE, pending);` then `cxl_online_group(mds, group)` per group; cxl_online_group(): on cxl_online_tag_group() failure `cxl_send_dc_response(mds, CXL_MBOX_OP_RELEASE_DC, &acks)`. Duplicate: CXL_EXT_DUPLICATE -> `/* Never re-reported ... */ return -EEXIST;`. Repeated tag: P09 9a8205d8f86e register_tag_group(): `if (tag_online(&group->uuid)) { dev_warn_ratelimited(... "Tag %pUb already online on this host; refusing the group\n" ...); return -EBUSY; }`, reached from cxl_online_tag_group() after the response (P09 body: "The Add response has gone out by then, so the group is given back with a Release DC").

### A38, L308-314 — VERIFIED (+ N/A offer)
Gate is in P11 bac9655504d1 extent.c cxl_validate_extent(): `if (!existing && !smp_load_acquire(&cxlr->cxlr_dax->extents_scanned)) { dev_warn_ratelimited(dev, "DC extent DPA %pra: dax driver not ready, refusing\n", ...); return -EBUSY; }`; `extents_scanned` does not exist before P11. "nothing can claim an extent" in P05-P10: `git grep -i extent 8b52b9c1395d -- drivers/dax/` finds only the delete_store() comment in bus.c; drivers/dax/cxl.c first touches extents in P11. "If you would rather see a placeholder gate ..." — N/A.

### A39, L326 — INACCURATE
Claim: "Moved with the code into the scan patch." The quoted comment ("The dax_region's driver may probe, and its extent scan run, before devm_cxl_add_dax_region() returns, so the untagged device is registered on first use instead...") exists in v1 (origin/dcd-dax-v1 region_dax.c:155-158) and in no v2 commit: `git grep 'devm_cxl_add_dax_region() returns\|registered on first use\|untagged device' bac9655504d1 squashed-r19 -- drivers` returns nothing. The code it described, the per-region untagged device, was dropped (P05 Changes 5: "Drop the per-region 'untagged' device: untagged extents are direct children of the dax_region"; cxl.h: "Never registered for an untagged group, whose extent is a direct child of the dax_region"). The comment is gone, not moved.

### A40, L351-352 — VERIFIED
P05 cxl.h:331-348 `struct cxl_dc_extent -` brief, then @dev..@seq_num, blank, description; cxl.h:619-642 `struct cxl_dc_tag_group -` brief, @dev..@node, blank, description.

### A41, L376-385 (v1 07 = v2 06 25211d9f7427)
1. "The check moved into cxl_validate_extent() ... the separate gate went away and the comment you quote with it" — VERIFIED. P06 diff adds to cxl_validate_extent(): `hpa = cxled->cxld.hpa_range.start + (start_dpa - cxled->dpa_res->start); if (!IS_ALIGNED(hpa, PMD_SIZE) || !IS_ALIGNED(length, PMD_SIZE)) { dev_warn_ratelimited(... "DC extent DPA %pra (%pU): HPA %#llx or length not %#llx-aligned\n" ...); return -EINVAL; }`; no cxl_validate_group()/cxl_extent_dcd_aligned(); `git grep alloc_dax_region 25211d9f7427 -- drivers/cxl/core/extent.c` empty.
2. "alignment is now judged on the host physical address" — VERIFIED (above; Changes 1).
3. "the DPA check [v1] refused mappable extents and passed unmappable ones" — VERIFIED as a description of v1: v1 a6ee83f43722 mbox.c cxl_extent_dcd_aligned(): `return IS_ALIGNED(start, PMD_SIZE) && IS_ALIGNED(len, PMD_SIZE);` on `start = le64_to_cpu(extent->start_dpa)`.
Note: P06's commit message carries no `Reviewed-by: Alison Schofield` (the reply does not claim it does; the matrix does, see section 4).

### A42, L401 — VERIFIED
P07 e98439b51f5f body: "The dense 0..n-1 check for shareable groups needs the whole tag group in order, so it is not done here." No "next commit".

### A43, L411 — VERIFIED
P07 diff: `+ struct device *dev = mds->cxlds.dev;` in cxl_validate_extent(); the function has no `cxlds` local, so Alison's `cxlds->dev` does not apply. (Wording is vague but not wrong; a sharper form is offered in section 3 as optional.)

### A44, L424-432 — VERIFIED
P05 d7301e5877c4 (subject "cxl/extent: Handle DC Add Capacity events") extent.c:166-171: `if (!length || start_dpa + length - 1 < start_dpa)` -> `dev_err_ratelimited(... "DC extent DPA %#llx length %#llx (%pU): invalid length (firmware bug)\n" ...); return -EINVAL;` placed before `cxl_dpa_to_region()`; the group is dropped via cxl_build_tag_group() err_discard. Message string, errno, function and position all match.

### A45, L449-451 — VERIFIED
P07 diff: `if (mds->cxlds.part[cxled->part].shareable)`; `git grep cxl_extent_dc_partition e98439b51f5f -- drivers/cxl` empty; subject "cxl/extent: Validate DC extents against their partition".

### A46, L478 — VERIFIED
P08 07a1b531b431 body opens "Individual extents are validated as they are added, but some rules apply to a tag group as a whole."

### A47, L490-491 — INACCURATE
Claim: 'Table 8-230 is quoted as shared_extn_seq "shall be 0" for a non-shareable partition.' P08 body says: "A non-shareable extent carries 0 there (CXL r4.0 Table 8-230)"; P07 body says "must carry 0 in shared_extn_seq (CXL r4.0 Table 8-230)". Neither changelog contains "shall be 0" (nor "reserved"). The phrase "shall be 0" exists only in the cxl.h kernel-doc of @seq_num ("where shared_extn_seq shall be 0"). The changelog Alison commented on says "carries 0".

### A48, L500 — VERIFIED
P08 body names only `cxl_validate_extent()` (with parens); cxl_check_group_partition/cxl_check_group_seq are not named.

### A49, L510 — VERIFIED
P08 body: "Tag uniqueness is enforced separately."

### A50-A52, L545-548 — VERIFIED
`git grep 'cxl_check_group_partition\|cxl_check_group_seq\|cxl_group_is_shareable' 07a1b531b431 -- drivers/cxl` empty. P07: non-shareable `else if (le16_to_cpu(extent->shared_extn_seq)) { ... "non-shareable partition but shared_extn_seq=%u (firmware bug)" ... return -ENXIO; }`; P08 adds in the shareable branch `if (le16_to_cpu(extent->shared_extn_seq) != seq_num) { ... "shareable shared_extn_seq must be dense 0..n-1: expected %u got %u (firmware bug)" ... return -EINVAL; }`; sort: P08 mbox.c cxl_add_pending() `list_sort(NULL, &group, extent_seq_compare);` before cxl_build_tag_group().

### A53, L562-563 — VERIFIED
P05 onward cxl_build_tag_group() passes `group_cnt`; no shareable branch (P05 Changes 12).

### A54, L584 — VERIFIED
P09 9a8205d8f86e body: "Check the tag as the group registers on the host-wide list of online groups, under the list lock ... a non-null tag already on the list refuses the group with -EBUSY." No "via cxl_tag_already_committed()".

### A55, L594 — VERIFIED
`git grep '\bgrp\b' 9a8205d8f86e -- drivers/cxl` empty.

### A56/A57, L629-635 — VERIFIED
`cxl_tag_already_committed` absent from P09 tree. register_tag_group(): `guard(mutex)(&cxl_dc_group_lock); if (tag_online(&group->uuid)) {... return -EBUSY;}`, called from cxl_online_tag_group(). unregister_tag_group() called at cxl_rm_tag_group() top (extent.c:421), not in dc_tag_group_release() (which does xa_destroy/put_device/kfree only). Second paragraph: see A37.

### A58, L647 — VERIFIED
P09 body: "The spec does not require a tag to be unique across the memdevs of a host (CXL r4.0 Table 8-230 ...), so this is host policy"; extent.c comment "That is host policy, not a spec rule".

### A59, L677-678 — INACCURATE
Claim: "The changelog now says a group whose cache invalidation fails, or that a dax device still uses, is held for the device to retry." P10 8b52b9c1395d body says only the first half: "A group is also left out of the response when the region's cached lines cannot be invalidated. ... the host keeps the group ... and the device may retry." On the dax side it says the opposite of "now": "Extents are not usable until exposed through DAX. The DAX series that adds that capability also adds the check that an extent is not in use before it is released." The -EBUSY hold for in-use capacity is stated in P22 0560a7f2a20e ("If any extent in the group is still mapped by a dev_dax, the release is refused with -EBUSY ... the cxl side then leaves the tag group intact and the device retries"); P10 mbox.c has no such path.

## 3. Proposed corrections (old -> new)

### A28 (L136-139)
OLD:
```
I made the teardown synchronous.  cxl_rm_tag_group() erases the members
from the xarrays itself and frees them, nr_extents is a fixed member
count, and the group device's final put_device() is the single
accounting point.  dc_extent_release() only frees.
```
NEW:
```
I made the teardown synchronous.  cxl_rm_tag_group() erases the members
from the group's xarray itself and frees them (the per-region xarray is
gone, online groups sit on one host-wide list), nr_extents is a fixed
member count, and the group device's final put_device() is the single
accounting point.  dc_extent_release() only frees.
```

### A34 (L242-243)
OLD:
```
policy that goes with it is in the scan patch (12) of this series:
cxl_dax_region_probe() refuses a DC region on a host without
```
NEW:
```
policy that goes with it is in the scan patch (12 here, 11 in v2 since
the watchdog patch is gone): the dax_region probe fails for a DC region
on a host without
```
(Optionally, for exactness: "cxl_region_add_existing_extents(), called from cxl_dax_region_probe(), returns -ENXIO on a host without cpu_cache_has_invalidate_memregion() (except under CXL_REGION_INVALIDATION_TEST for cxl_test), so the probe fails and there is no DC capacity in use on such a host to begin with.")

### A39 (L326)
OLD:
```
Moved with the code into the scan patch.
```
NEW:
```
Gone with the code it described: v2 drops the per-region untagged
device, untagged extents are direct children of the dax_region, so
nothing is registered on first use any more and the comment went with
it.
```

### A47 (L490-491)
OLD:
```
Table 8-230 is quoted as shared_extn_seq "shall be 0" for a
non-shareable partition.
```
NEW:
```
The changelog now says a non-shareable extent carries 0 in
shared_extn_seq (CXL r4.0 Table 8-230); "reserved" is gone.
```

### A59 (L677-678)
OLD:
```
The changelog now says a group whose cache invalidation fails, or that a
dax device still uses, is held for the device to retry.
```
NEW:
```
The changelog now says a group whose cache invalidation fails is left
out of the response, so the host keeps it and the device may retry.
The in-use (-EBUSY) case is not in this patch: nothing consumes an
extent until the DAX half, and the changelog says that series adds the
check that an extent is not in use before it is released.
```

### A43 (L411) — optional sharpening, not an error
OLD:
```
The device pointer is a local.
```
NEW:
```
cxl_validate_extent() no longer has a cxlds local; it takes
`struct device *dev = mds->cxlds.dev;` once at the top.
```

## 4. matrix-verdicts.md lines I disagree with

- L140 `A41 Reviewed-by Alison present; "alloc_dax_region() with PMD_SIZE" wording: VERIFIED.` — Wrong on both counts: P06 25211d9f7427's commit message carries no `Reviewed-by: Alison Schofield` tag (trailers are Signed-off-by/Co-developed-by/Tested-by only), and the "alloc_dax_region ... PMD_SIZE" comment no longer exists anywhere in v2 (`git grep alloc_dax_region 25211d9f7427 -- drivers/cxl/core/extent.c` is empty; the whole cxl_extent_dcd_aligned()/cxl_validate_group() gate is gone). The reply (asking whether the R-b still stands) is consistent with the tree; the matrix is not.
- L135 `A39 comment ahead of code: n/a (scan code now in P12 with its comment).` — The comment is not in P12 (359c4eb859d4, trace) nor P11 (bac9655504d1) nor anywhere in v2; the untagged device and its comment were removed (P05 Changes 5). Also "P12" is the v1 number.
- L147 `A46-A49 changelog (... Table 8-230 "carries 0" ...): VERIFIED.` — The matrix correctly records "carries 0", but the reply says 'quoted as "shall be 0"'; the matrix did not catch that the reply contradicts the changelog.
- L174 `A59 changelog mentions held groups on cache-inval failure: VERIFIED.` — Only half of the reply's claim; the "dax device still uses" half is not in P10's changelog (it defers that check to the DAX series). The matrix line should say the reply overstates.
- L143 A44 — agree with the current line (fixed in r19; verified against d7301e5877c4 above).
- General: the matrix uses v1 numbering ("P06 41afc9c4c0 ... Add Capacity", "P12 ... scan") for v2 commits, and its shas (41afc9c4c0, db86e459cf, de2bc6f0bd, 23d0997523, 07891867cd, 84ca060427, 566501830c) are not the shas of squashed-r19; they appear to be from an earlier rebuild. Everything above was checked against squashed-r19's shas.

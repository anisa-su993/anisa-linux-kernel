# Sashiko v2 findings, patch 11 ("cxl/region: Read existing extents on cxl_dax region probe"): triage

Read against the posted tip (20 commits on v7.4-rc7, HEAD = patch 20; patch 11 = d338ab3b83b),
in /tmp/claude-0/s/907188311055/scratchpad/src/linux-review.  Line numbers are HEAD's; patch 13
changes the extent-list read, so every claim was judged on the final code.  Source of the
findings: /tmp/claude-0/s/907188311055/scratchpad/lore-v2/sashiko-p11.txt (10 findings).  Prior
decisions respected: dcd-v2-triage/sashiko-triage-r21f.md, sashiko-triage-r19.md,
sashiko-sweep.md, open-items.md.

| # | Finding (tool's title) | Severity | Verdict |
|---|---|---|---|
| 1 | `__cxl_process_extent_list()` misses `cxlr->cxlr_dax` check on unpublish | Medium | DISAGREE (the race exists, the outcome is the teardown's own: recovered groups go back to the device; nothing mapped, no add can slip through) |
| 2 | `cxl_read_extent_list()` skips length validation before `range_overlaps()` | Medium | NIT (hardening; the claimed consequence, releasing another region's live extents, does not happen: `cxl_tag_online()` drops such a group) |
| 3 | `cxl_read_extent_list()` lacks `nr_returned` bound and u32 overflow check | Medium | ALREADY-DECIDED / NIT (sweep #19, open robustness group; the loop cannot spin, allocation fails first) |
| 4 | `cxl_build_tag_group()` may release live extents on non-conflict errors | Medium | DESIGN (correct about the code order; reachable only with a device list that overlaps itself; r21/A70 policy; optional small hardening) |
| 5 | quadratic tag scan and untagged staging in `cxl_read_extent_list()` | Medium | ALREADY-DECIDED (r21f CXL #18: perf nit) |
| 6 | quadratic bulk extent recovery under global CXL locks | Medium | ALREADY-DECIDED (r21f: quadratic scans "idc, no change"; no lock hazard) |
| 7 | global CXL rwsems held across mailbox I/O and `device_add()` | Medium | ALREADY-DECIDED (r17 #10, r19 CXL #22, r21f CXL 8); no deadlock, bounded writer stall |
| 8 | missing cache invalidation before Release DC on recovered extents | Medium | ALREADY-DECIDED (r21f CXL #16); a recovered-and-released group was never mapped by this host |
| 9 | dax/cxl: probe recovers extents before `devm_create_dev_dax()` | Medium | ALREADY-DECIDED / DESIGN (r21f CXL #19); nothing in this half consumes the groups, order is immaterial |
| 10 | `cxl_build_tag_group()` skips release on intra-group extent overlap | Low | ALREADY-DECIDED (r21f CXL #15, sweep row 20: dropping is safer than freeing the live copy) |

REAL: none.  Three optional one-liners are noted (findings 2, 3, 4) for the v3 hardening group.

---

## 1. `__cxl_process_extent_list()` misses `cxlr->cxlr_dax` check on unpublish  [Medium]

**Verdict: DISAGREE** on the consequence; the interleaving the tool draws is possible.

**Evidence.**
- `cxlr_dax_unregister()` (drivers/cxl/core/region_dax.c:114-123) runs `cxlr_dax_unpublish()`
  (:108-112, write `cxl_rwsem.region`, `cxlr->cxlr_dax = NULL`) and only then
  `device_release_driver(&cxlr_dax->dev)`, which waits on the device lock the async probe
  holds.  So a probe that has not yet taken `cxl_rwsem.region` can run its scan after the
  unpublish.  Confirmed.
- The scan's own gate (drivers/cxl/core/mbox.c:2556) tests `cxled->cxld.region != cxlr_dax->cxlr
  || !cxled->dpa_res`; the decoder is still attached at that point in `commit_store()` (region.c:
  `queue_reset()` :433, `device_release_driver(&cxlr->dev)` :441, decode reset after), so the
  gate passes.  Confirmed.
- Then `cxl_add_pending(mds, &recovered, true)` (:2578) -> `cxl_build_tag_group()` ->
  `cxl_add_extent()` -> `cxl_validate_extent()` returns -ENXIO at extent.c:281 (`!cxlr->cxlr_dax`)
  -> `err_discard` with `existing` and rc not -EEXIST/-EBUSY -> `cxl_release_recovered()`
  (mbox.c:1520, :1433-1442).  `cxl_add_pending()` skips the failed group (:1598-1601) and returns 0
  (:1627); `extents_scanned` is set (:2581).  Confirmed.

Why this is not a defect:
- The end state is exactly what the non-racing order produces.  Had the probe finished first, the
  groups would have onlined and the unbind that follows would have returned every one of them
  with a Release DC via the devres action (drivers/dax/cxl.c:46, `cxl_dax_region_release_groups()`
  extent.c:705-729; policy "No group outlives its dax_region", region_dax.c:120).  The race
  only moves the Release DC earlier, with a dev_dbg instead of the teardown's path.
- "Release DC without flush": these extents were never onlined (no dc_extent device, no dax
  device) in this boot; the region's HPA is not mapped anywhere, so there is no cached line to
  invalidate.  Same reasoning as finding 8.
- "`extents_scanned = true` on an unpublished cxlr_dax": the only reader is
  `cxl_validate_extent()` extent.c:288, which is reached only after the `!cxlr->cxlr_dax` test at
  :281 refuses every add; the flag is reset in `cxl_dax_region_remove()` (dax/cxl.c:9-13,
  region_dax.c:163-168) when the waiting `device_release_driver()` proceeds.
- "probe proceeds to `devm_create_dev_dax()` on an unpublished cxlr_dax": the probe completing
  and the remove unwinding it is the pre-existing cxl_dax_region behaviour for any probe/unbind
  race; devres tears the seed down.

An early `if (cxlr_dax->cxlr->cxlr_dax != cxlr_dax) return -ENXIO;` under the read lock would
only save the list read and the dbg lines; it would leave the capacity on the device for the
next bind instead of releasing it, which is equally fine.  Not needed.

**Draft reply.**
> The interleaving is possible, but it ends where the normal order ends.  Had the scan won, the
> groups would have onlined and the unbind right behind it would have returned them all with a
> Release DC (the devres action in cxl_dax_region_probe()); losing the race just returns them from
> cxl_build_tag_group()'s recovered path instead.  Nothing is mapped yet in either case, so there
> is no cached line to invalidate, and extents_scanned being true for that instant is harmless:
> cxl_validate_extent() refuses every add on the NULL cxlr->cxlr_dax before it reads the flag,
> and remove resets it.  I'd rather not add a second ownership test for a path whose outcome is
> already the teardown's.

## 2. `cxl_read_extent_list()` skips length validation before `range_overlaps()`  [Medium]

**Verdict: NIT (hardening).**  The arithmetic observation is right; the consequence claimed is
not.

**Evidence.**
- mbox.c:2495-2497: `ext_range.end = ext_range.start + le64_to_cpu(extent->length) - 1` with no
  length check; `start_dpa == 0, length == 0` gives `[0, U64_MAX]`, which `range_overlaps()` every
  decoder range, so the entry is staged on `recovered` (:2506-2508).  The completion loop
  (:2516-2520) then pulls every same-tag extent from `outside`.  Confirmed.
- In `cxl_add_pending()` the group reaches `cxl_build_tag_group()`, where `cxl_tag_online(tag)`
  (:1473) runs first: a tag the host holds online anywhere is -EBUSY and *dropped*, not released
  (:1515-1518).  Only then does the zero-length member hit `cxl_validate_extent()` extent.c:273
  (-EINVAL) and the group go to `cxl_release_recovered()` (:1520).
- So the "other regions' extents" that are released are extents of a tag *nobody on this host
  holds*: that is the documented whole-group release of a recovered group with a malformed or
  out-of-decoder member (cxl-driver.rst:757-762).  A tag another bound region recovered is online
  and is dropped.  The Release DC also carries the zero-length entry itself, which a device will
  likely refuse (Table 8-352), in which case nothing is released and the failure is logged at
  error level, standing decision (b).

Hardening (optional, one line, consistent with open-items.md item 22 where the same `!length`
guard went into `cxl_validate_extent()` and `cxl_resolve_extent()`): in the staging loop, log and
skip (or stage on `outside`) an extent with `!length || start + length - 1 < start`, so a bogus
entry neither pulls a tag group into this region nor appears in a Release DC.

**Draft reply.**
> Right that a zero length at DPA 0 computes [0, U64_MAX] and lands in the recovered list.  It
> cannot release capacity another region holds, though: cxl_build_tag_group() checks
> cxl_tag_online() before any extent is validated, and a group whose tag is online anywhere on
> the host is dropped, not released.  What is left is a group nobody here holds with a member the
> validator refuses, which is released whole by design, and a device will refuse the zero-length
> entry in that command anyway.  I'll add the same zero-length/wrap guard the validator and the
> release path already have to the list read in v3, so a bogus entry is logged and skipped
> rather than pulling a tag group along.

## 3. `cxl_read_extent_list()` lacks `nr_returned` bound and u32 overflow check  [Medium]

**Verdict: ALREADY-DECIDED / NIT.**  Repeat of sweep #19 ("no host-side cap on
total_extent_count", VALID hardening, still open with the robustness group #3/#4/#12/#19).

**Evidence.**
- mbox.c:2460-2466 bounds `nr_returned` by `max_extent_count` (payload-derived, :2437-2438) and
  by `size_out`; :2469 `total_read += nr_returned`; :2513 `while (total_expected > total_read)`;
  :2485-2489 refuses zero progress.
- A device returning more than it announced in one response (total 5, returned 10) ends the loop
  with the excess staged; the excess then goes through the same validation as everything else.
  Harmless.
- The wrap scenario needs `total_expected` within `max_extent_count` of U32_MAX and roughly
  U32_MAX / max_extent_count mailbox round trips, each staging `nr_returned` kmalloc'd nodes
  (:2506 `stage_pending_extent()`, ~56 bytes each); the allocation fails with -ENOMEM
  (:2509-2510 returns) tens of gigabytes before `total_read` can wrap.  "Runs indefinitely" is not
  reachable.  The locks are held for that long only in the sense that the memory runs out first,
  which is the same bound sweep #19 wanted a cap for.

The one-line `if (nr_returned > total_expected - total_read) return -EIO;` is cheap and belongs
with the sweep #19 cap if that group is taken for v3.

**Draft reply.**
> The loop cannot spin: every response stages nr_returned list nodes, so the allocation fails
> long before a u32 counter could wrap, and a device that returns more than it announced simply
> ends the read with the extra entries going through the same validation.  I agree the bound is
> cheap; I'll add the remaining-count check together with the total_extent_count cap in the v3
> hardening of the list read.

## 4. `cxl_build_tag_group()` may release live extents on non-conflict errors  [Medium]

**Verdict: DESIGN**, with an optional hardening.  The tool reads the code order correctly; the
premise it needs is a device extent list that overlaps itself.

**Evidence.**
- Order in `cxl_build_tag_group()` (mbox.c:1452-1522): size check :1465 (-E2BIG), tag check
  :1473 `cxl_tag_online()` (-EBUSY), then the per-extent loop :1482-1491 which exits at the first
  failure; `err_discard` :1506-1521 drops on -EEXIST/-EBUSY and releases otherwise.  So a group
  whose first failing member is -EINVAL/-ENXIO (validation, extent.c:273/281/301/311) is released
  whole without the later members ever reaching `cxlr_dax_classify_extent()` (extent.c:530-541).
  Confirmed.
- For the release to name capacity the host holds, a later member B must overlap a range the
  host holds online or pending on this memdev under a different tag (same tag is caught at :1473
  before the loop; a pending group of the same scan or an online group of another region of this
  memdev is what the classifier compares against, extent.c:378-412).  Everything the host holds on
  a memdev came from that memdev's extent list or its Add events, which the device lists once
  accepted; the host never holds what the device does not list (a device release the host accepts
  removes it host-side first, a forced release panics in this half, mbox.c:1880, and the overflow
  resync panics on an unlisted group, :2644-2645).  So B overlapping host-held capacity means the
  device's list contains two overlapping ranges, which the device itself forbids when it rejects
  an Add response for a range already added (cxl-driver.rst's and extent.c:386's reading of
  8.2.10.9.9.3).
- The r21 drop-instead-of-release rule (sweep row 20/21, r21f CXL #15/#17, Alison A70 in
  replies/alison-schofield.md) was added for exactly that firmware-bug class, when it is detected;
  the tool points out that detection depends on which member fails first.  The one ordering gap
  that needs no overlapping list is -E2BIG at :1465 running before the tag check at :1473: a group
  of more than 65536 extents whose tag is online elsewhere is released rather than dropped; the
  Release DC goes to the memdev that listed it, so it can only name host-held capacity if that
  memdev also lists the online group's extents under the same tag, which the add path refuses
  (tag online -> left out of the response).  Academic, but swapping the two checks costs nothing.

Hardening sketch (optional, ~10 lines at :1482-1491): on a recovered group (`existing`), do not
break at the first failure; keep the first rc, continue validating+classifying the remaining
members (a classify-only helper, no insert), and if any member returns -EEXIST, drop the group
instead of releasing it.  Plus: move the `cxl_tag_online()` test above the size check.

**Draft reply.**
> The order is as you describe: the loop stops at the first failure, so a member after it is not
> classified before the group is released.  For that release to name capacity the host holds, the
> device's list would have to contain two ranges that overlap each other: everything the host
> holds on a memdev is in that memdev's list (an accepted add is listed, a release the host agrees
> to is gone host-side first, and a forced release panics here), and the device keeps that list
> non-overlapping.  The drop-not-release rule is there for the case where the device does list the
> same range twice, and I agree it should not depend on which member fails first.  In v3 the
> recovered path will finish classifying the group before choosing between drop and release, and
> the tag check will move ahead of the size check.

## 5. quadratic tag scan and untagged staging in `cxl_read_extent_list()`  [Medium]

**Verdict: ALREADY-DECIDED** (r21f CXL #18 "outside-list rescan per recovered extent: perf nit").

**Evidence.**  mbox.c:2506-2508 stages every out-of-range extent, tagged or not, on `outside`;
:2516-2520 walks `recovered`, including nodes `extract_tag_group()` just moved to its tail, and
rescans `outside` for each non-null tag.  O(R*O) under the four read-side locks, as stated.  R is
the extents of one region's decoder, O the rest of one device's list; neither grows with the
system.  No lock-hold hazard beyond finding 7.  Two trivial reductions exist (skip null-tag
extents outside the range at staging time; skip a tag already extracted) and change nothing
observable.

**Draft reply.**
> It is quadratic in the size of one device's extent list, and that list is bounded by the
> device's own max extents, so I've left it linear-per-tag rather than hashing.  Untagged extents
> outside the decoder could be skipped at staging; I'll do that if the read is reworked for the
> total-count cap, otherwise it stays as is.

## 6. quadratic bulk extent recovery under global CXL locks  [Medium]

**Verdict: ALREADY-DECIDED** (r21f: quadratic-scan findings "idc, no change"; sweep #10/#6 perf
nits).

**Evidence.**  mbox.c:2578 hands the region's whole recovered list to `cxl_add_pending()`;
`extract_tag_group()` per group (:1588), `cxlr_dax_classify_extent()` per extent over
`chain->tag_groups` and `cxl_dc_groups` (extent.c:378-412), `register_tag_group()` per group
(extent.c:95-101).  All linear scans of host-side lists of groups, whose length is the number of
tag groups on the host, not of extents.  The same work runs for every Add chain in the event
thread under the same locks (mbox.c:1811-1812, :1845-1853), so the scan adds nothing in kind; a
group is capped at U16_MAX+1 extents (:1465).  Same lock-hold question as finding 7.

**Draft reply.**
> The scans are over the host's list of tag groups, not of extents, and the add path does the
> same work per chain under the same locks, so the recovery pass is the event path run once over
> the device's list.  Group counts are small in practice; I don't plan to index them for v3.

## 7. global CXL rwsems held across mailbox I/O and `device_add()`  [Medium]

**Verdict: ALREADY-DECIDED** (r17 #10, r19 CXL #22 "only writers wait", r21f CXL 8 "repeat,
declined").  Judged here on hazard, not taste: there is no deadlock and no unbounded hold.

**Evidence.**
- Held across the scan (mbox.c:2541, :2552, :2554-2555): `cxl_memdev_rwsem` read, `dc_chain.lock`,
  `cxl_rwsem.region` read, `cxl_rwsem.dpa` read; across up to CXL_READ_EXTENT_LIST_RETRY list
  reads, the Release DCs of refused groups and `cxl_online_tag_group()`'s `device_add()`
  (extent.c:773).
- Deadlock: the dc_extent device has a type and no bus (extent.c:203-207), so `device_add()`
  probes nothing and takes no CXL lock; uevents are asynchronous.  Writers of
  `cxl_memdev_rwsem` (memdev.c:823, :839, :849) hold no CXL rwsem when they take it;
  `cxl_dax_region_release_groups()` takes `cxl_memdev_rwsem` then `cxl_rwsem.region` write
  (extent.c:711-713), the same order as the scan; `cxlr_dax_unpublish()` takes region write and
  waits for the scan without holding anything the scan needs (region_dax.c:108-112); the event
  thread's order is device lock -> chain lock -> region/dpa read (mbox.c:1811-1812, :1850-1851),
  and the scan never takes the memdev device lock.  No cycle.
- Bound: each mailbox command is bounded by the mailbox timeout (drivers/cxl/pci.c:43,
  CXL_MAILBOX_TIMEOUT_MS) and the list read by the retry count (:2585); a writer such as
  `cxl_dax_region_alloc()` (region_dax.c:60) and the readers queued behind it wait that long at
  worst.  Latency, not a hang; the event path already imposes the same per chain.

**Draft reply.**
> The scan holds the same locks the Add event path holds for every chain, in the same order, and
> the extent device has no bus, so device_add() takes nothing back.  A writer, say another
> region's cxl_dax_region_alloc(), waits for the scan, bounded by the mailbox timeout times the
> retry count; that is latency during a region bind, not a deadlock or an unbounded hold, and
> cxl_trigger_poison_list() already holds the region lock across its list read.  I'm keeping it.

## 8. missing cache invalidation before Release DC on recovered extents  [Medium]

**Verdict: ALREADY-DECIDED** (r21f CXL #16: "the host never mapped them in this boot; nothing to
flush. Decline.").  Checked again on the question posed: can a recovered-and-released group have
been mapped by this host?

**Evidence.**
- A recovered group is released from two places: `cxl_build_tag_group()`'s `err_discard`
  (mbox.c:1520) before any dc_extent device exists, and `cxl_online_group()` (:1528-1551) when
  `cxl_online_tag_group()` fails, whose unwind destroys the half-registered extent devices
  (extent.c:784-790).  In neither case was the group online, so no dax device was ever built over
  it and its HPA range was never mapped in this boot (the DAX half consumes groups only after
  online).  A tag online elsewhere is -EBUSY and dropped (:1473-1478, :1515-1518), so a released
  group never shares a range with a mapped one short of a self-overlapping device list (finding
  4).  Pre-crash cache contents do not survive a reset.
- "extract_tag_group() can pull extents from another active region": those extents arrive with
  the same tag; if that region holds them they are online and the group is dropped; if that
  region has not yet bound (nothing mapped) the group is released whole by the documented rule.
- The CXL_REGION_F_AUTO remark concerns the region's own commit, which is the standing A64
  discussion (open-items.md item 7), not these extents.
- The teardown path invalidates once per region before releasing onlined groups (extent.c:722),
  which is the path for capacity that may have been mapped.

**Draft reply.**
> A recovered group is released from cxl_build_tag_group() before it has any device, or from
> cxl_online_group() when onlining failed and the unwind removed what it had registered.  Either
> way the group was never online, so no dax device was ever built over it and its HPA was never
> mapped in this boot; there is no cached line to invalidate.  Capacity another region holds
> under the same tag is online and is dropped, not released.  The invalidation stays where
> mapped capacity is returned, in the teardown and release paths.

## 9. dax/cxl: probe recovers extents before `devm_create_dev_dax()`  [Medium]

**Verdict: ALREADY-DECIDED / DESIGN** (r21f CXL #19: "a dax_region that cannot host devices
returns what it recovered; devres order comment in cxl_dax_region_probe()").

**Evidence.**
- drivers/dax/cxl.c:44-56: devres release action, then `cxl_region_add_existing_extents()`, then
  :66-69 `devm_create_dev_dax()`; failure -> `err_remove` -> `cxl_dax_region_remove()` (resets the
  gate), and devres releases the groups with a Release DC (`cxl_dax_region_release_groups()`).
- What consumes the recovered groups in this half: nothing.  They are sysfs objects
  (`cxl_online_tag_group()`, extent.c:731-795) under the cxl_dax_region; the DAX half adds the
  notify that hands them to the dax_region.  The seed dev_dax is a size-0 device; the groups are
  not attached to it, so the relative order of the two steps is immaterial here, and in the DAX
  half the dax_region (alloc_dax_region(), :39) exists before both.
- A failed `devm_create_dev_dax()` means the region can host no dax device; keeping capacity on
  a host that cannot expose it, while refusing new adds, is strictly worse than returning it: the
  FM sees it back and the next bind can recover anything that stays.  Moving the scan after the
  seed changes only which step's failure returns the capacity; a scan failure would then undo the
  seed through devres instead.  Same for an add accepted in the window: it is released on unbind
  like any add accepted before an unbind.

**Draft reply.**
> In this half the recovered groups are not handed to anything the seed device provides; they are
> the extent devices under the cxl_dax_region, and the DAX half attaches them to the dax_region,
> which exists before either step.  If the seed cannot be created the region cannot host dax
> devices at all, and a dax_region that cannot host devices returns what it recovered: the FM
> sees the capacity back and the next bind reads the list again.  That is the deliberate devres
> order, so I'm leaving it.

## 10. `cxl_build_tag_group()` skips release on intra-group extent overlap  [Low]

**Verdict: ALREADY-DECIDED** (r21f CXL #15 "self-overlapping recovered group dropped without
Release DC: r21 design, sweep row 20: dropping is safer than freeing the live copy").

**Evidence.**  `cxlr_dax_classify_extent()` compares against `chain->group` first (extent.c:
388-392), so a member overlapping an earlier member of the same recovered group is
CXL_EXT_DUPLICATE/OVERLAP -> -EEXIST (:536-541) -> dropped at mbox.c:1515-1518.  The tool is right
that at that point the host holds none of it.  But a list that overlaps itself is the device
listing the same DPA twice, and a Release DC naming that range frees whichever copy the device
considers live; the r21 decision was that the FM sorts that out rather than the host guessing.
Same firmware-bug premise as finding 4, where the drop rule is the defence.

**Draft reply.**
> Correct that the host holds none of a group refused for overlapping itself.  A list that
> overlaps itself is the device listing the same DPA twice, though, and a Release DC for that
> range frees whichever copy the device counts as live, so the group is dropped with an error and
> left to the fabric manager instead of the host guessing.  That is the same rule as for a tag or
> range the host already holds.

---

## Summary

**REAL items: none.**

Optional hardening noted for the v3 list-read/robustness group (not defects, each a few lines):
- Finding 2: zero-length/wrap guard in `cxl_read_extent_list()`'s staging loop (matches the
  guards already in `cxl_validate_extent()` and `cxl_resolve_extent()`, open-items.md item 22).
- Finding 3: `nr_returned > total_expected - total_read` -> -EIO, with the sweep #19
  total_extent_count cap.
- Finding 4: for a recovered group, classify the remaining members after the first failure and
  drop instead of release if any conflicts; move `cxl_tag_online()` ahead of the size check.

Everything else is a repeat of a decided finding (r21f CXL #15/#16/#18/#19, r17 #10 / r19 CXL
#22, sweep #19 / row 20) or a claim the code refutes (finding 1).  No standing decision (a)-(f)
is reopened.

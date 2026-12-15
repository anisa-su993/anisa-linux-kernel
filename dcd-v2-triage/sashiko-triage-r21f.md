# Sashiko r21f run: triage against squashed-r21g (15 Dec)

Run: `pipeline/sashiko-r21f.sh` (claude-cli, opus, effort high) on `6628e7d4c6..cxl-half-r21f`
(20 patches) and `cxl-half-r21f..squashed-r21f` (9 patches); logs in logs/sashiko-cxl-r21f.log and
logs/sashiko-dax-r21f.log, the tool's own wording in logs/sashiko-findings-r21f.md.  r21g changed
only the rst and one commit message, so the findings read against squashed-r21g unchanged.

| Half | Critical | High | Medium | Low | Findings |
|---|---|---|---|---|---|
| CXL | 0 | 0 | 15 | 26 | 41 |
| DAX | 0 | 0 | 5 | 8 | 13 |

Every Medium is either a repeat of a finding already decided in an earlier round (sashiko-sweep.md,
sashiko-triage-r19.md) or one of the five below (the fourth, a build break, is applied; the others wait
for Anisa).  The code was read at squashed-r21g for each
"valid" verdict; the compile check for CXL #13 ran separately (build-and-tests.md, r21g).

## Decisions needed (new, valid)

Anisa's answers (15 Dec) follow each item in bold.

1. **CXL #7 + #11, P05/P06, Medium: HPA arithmetic in `dc_extent_build()` under PRM normalized
   addressing.**  `hpa = cxled->cxld.hpa_range.start + dpa_offset` is an endpoint-decoder HPA,
   which the base tree normalizes on platforms with the PRM address translation
   (drivers/cxl/core/atl.c), while `cxlr_dax->hpa_range.start` is the region's SPA; the region
   offset `hpa - cxlr_dax->hpa_range.start` is wrong by the normalization delta there, and
   `cxl_validate_extent()` repeats the sum.  Fix: the region offset is `dpa_offset` (an endpoint
   decoder maps its DPA range contiguously onto the region), and the alignment check uses
   `cxlr_dax->hpa_range.start + dpa_offset`; drop the duplicate in `cxl_validate_extent()`.
   Small, position 5 and 6.
   **Anisa: deferred; "no idea what this means", leave it until someone asks for it on the list.**
2. **DAX #2 + CXL #14 context, P22, Medium: a group the dax layer consented to can still be
   deferred.**  `cxl_rm_pending()` asks the dax layer per group (resources removed on consent),
   then `invalidate_group_regions()` once per region; an invalidation failure NULLs the group and
   logs "deferred", but its dax_resources are already gone, so the device's retry finds nothing to
   remove and the group is never released.  Fix: once the dax layer consented, report the
   invalidation failure and release the group anyway (what the teardown path does), or
   invalidate before asking.  Position 22.
   **Anisa: declined.  Invalidating before asking the dax layer is wrong (a refusal would have
   invalidated the whole memregion for nothing), and the failure is not real: as of squashed-r21k
   cxl_region_invalidate_memregion() (region.c) fails only when the CPU has no
   cpu_cache_has_invalidate_memregion() support with CONFIG_CXL_REGION_INVALIDATION_TEST off, or
   when the region has no resource, and the region commit path (region.c, the call before
   cxl_region_decode_commit()) already requires the same call to succeed, so a committed region
   holding DC extents cannot fail it.  The dax-first order stays.**
3. **DAX #5 + #12 + #11, P22/P28, Medium: `__cxl_dc_resync()` panics on any
   `cxlr_notify_extent()` error, but `cxl_dax_group_rm()` can return -ENOMEM before it looks at
   `use_cnt`.**  The comment ("The dax layer refuses only capacity in use, which is gone") and
   dax-driver.rst lines 146-150 say the refusal means the capacity was in use; cxl-driver.rst's
   "a group the bridge cannot remove panics" is the accurate one.  Either make the dax side
   infallible past the use check (take the use_cnt decision before allocating, or preallocate),
   or make the comment and dax-driver.rst say an allocation failure panics too.  Her call.
   **Anisa: no change ("idc").**
4. **CXL #13, P10, Medium: `cxl_region_invalidate_memregion()` has no CONFIG_CXL_REGION=n stub**
   in core.h (the #else block stubs cxl_add_extent, cxl_tag_online, cxl_rm_tag_group,
   cxlr_notify_extent and cxl_dpa_to_region but not this one) while mbox.o is built either way.
   Confirmed by a compile check (build-and-tests.md, r21g: mbox.o fails with an implicit
   declaration).  **Applied in r21h**: a `return 0` stub in the #else block, position 10, Changes
   item 8.
   **Anisa: confirmed already fixed.**
5. **CXL #17, P11, Medium: a recovered group whose tag is online elsewhere is dropped, not
   released** (`cxl_build_tag_group()` err_discard for -EBUSY/-EEXIST).  This is r21's own
   decision (sashiko-sweep.md row 21: releasing could return capacity another region holds), so
   the capacity stays with the device until it reclaims it; the tool reads it as stranded.  Keep,
   unless she wants a dev_warn naming the tag.
   **Anisa asked why a recovered group whose tag is online elsewhere is held rather than released
   when its range overlaps nothing.  Answer (from the code at squashed-r21k): cxl_build_tag_group()
   runs cxl_tag_online() before cxl_add_extent(), so at the -EBUSY exit the group's ranges have
   not been classified against what the host holds; err_discard cannot tell a reused tag on
   fresh DPA from a re-listing of the online capacity itself, and r21 chose the conservative
   drop for both.  Releasing is safe when every extent classifies CXL_EXT_NEW
   (cxlr_dax_classify_extent()); the change is to classify the -EBUSY group's extents and call
   cxl_release_recovered() when none overlaps, about 15 lines at position 11 plus the Changes
   item and an rst sentence.  Offered.  Anisa: "nah safer to keep as is."  Kept.**

## Small items worth applying

**All five applied in r21l (15 Dec), at Anisa's request without Changes items; see fixes-squashed.md r21l.**

- CXL #24 (P15, Low): the pci.c comment "The memdev lock serializes the refresh with the endpoint
  probe's" overstates it; a manual bind of the endpoint port holds only the port lock.  Reword to
  what the lock does serialize (the refresh with the memdev's own unbind).
- CXL #12 (P09, Low): the "already online on this host; refusing the group" warning is issued in
  `cxl_build_tag_group()` and again by `register_tag_group()` for the online-time race; keep both
  but make the second say it is the late check, or drop one.
- CXL #29 (P20, Low): `pre_ext_info` and `dcd_event_rec_template` in mem.c lack `static` (sparse
  will flag them).
- CXL #34 (P20, Low): the mock's probe ignores `cxl_configure_dcd()`'s return while cxl_pci
  disables DCD on failure; mirror it.
- CXL #33 (P20, Low): position 20's message does not mention the memdev 0 serial change and the
  shareable fixture; one sentence.

## Everything else

| # | P | Sev | Finding (tool's title, shortened) | Disposition |
|---|---|---|---|---|
| CXL 1 | 1 | Low | cxled out-param lifetime/locking undocumented | nit; the caller holds cxl_rwsem.region, as the kerneldoc of cxl_dpa_to_region() says. Decline. |
| CXL 2 | 4 | Low | cxl_drop_dc_chain() splits an in-flight chain on unbind | by design: the device no longer knows the chain; comment above the function. |
| CXL 3 | 4 | Med | records staged while cxl_mem is unbound | repeat (r17 #2): an add with no region is refused in the response; the device lock serializes with the unbind. |
| CXL 4 | 4 | Low | no cap on More-chained record count | a group is capped at U16_MAX+1 at build; a device can always flood its event log. Decline. |
| CXL 5 | 4 | Med | forced release record panics | repeat (#7/#42), by design (data loss). |
| CXL 6 | 5 | Low | quadratic overlap scan | perf nit, extents per region are few. Decline. |
| CXL 8 | 5 | Med | release_groups holds cxl_rwsem.region write across mailbox I/O | repeat (r17 #10), declined. |
| CXL 9 | 5 | Low | host-wide group rescan per group | perf nit. |
| CXL 10 | 5 | Med | later response chunk failure discards accepted chunks | repeat (#3/#12), v3 (needs an undo release). |
| CXL 15 | 11 | Low | self-overlapping recovered group dropped without Release DC | r21 design (sweep row 20): dropping is safer than freeing the live copy. |
| CXL 16 | 11 | Med | recovered extents released without invalidate | the host never mapped them in this boot; nothing to flush. Decline. |
| CXL 18 | 11 | Low | outside-list rescan per recovered extent | perf nit. |
| CXL 19 | 11 | Med | probe failure after the scan returns recovered capacity | by design: a dax_region that cannot host devices returns what it recovered (devres order comment in cxl_dax_region_probe()). Decline. |
| CXL 20 | 13 | Low | O(E*L) scan in cxl_unlisted_group() | perf nit. |
| CXL 21 | 13 | Med | overflow abort deferred to the resync | repeat (#19/#20), declined. |
| CXL 22 | 13 | Med | resync lost when the read fails | repeat (#23 / D6), v3. |
| CXL 23 | 15 | Low | two refresh paths | nit. |
| CXL 25, 27 | 19 | Med | mock clear handles unchecked | dropped on her call (D23/D25). |
| CXL 26 | 19 | Low | over-clear no longer rejected | with the above. |
| CXL 28 | 20 | Low | dc_accept_extent() -ENOMEM for an unoffered extent | mock error code nit. |
| CXL 30-32, 35-39, 41 | 20 | Low | mock internals (size_in, ordering, partial commit, offer_seq, xa_insert, races, write-only `shared`) | mock; none changes a test outcome. Decline. |
| CXL 40 | 20 | Med | dc_force_del_extent panics the host | by design (it is the forced-release test knob). |
| DAX 1, 9 | 21, 26 | Low | high-order kmalloc_array() for temporaries | kvmalloc nit; groups are small. |
| DAX 3 | 22 | Med | forced release lost when the list read fails | repeat (D6), v3. |
| DAX 4, 6 | 22 | Low | per-removal rescans / per-group invalidate in resync | perf nits. |
| DAX 7, 8 | 22, 26 | Low | duplicated helpers | nit. |
| DAX 10 | 27 | Low | fsdax holders can still write read-only DC | fsdax over DC is not a v2 target; note for the read-only follow-up. |
| DAX 13 | 29 | Med | CDAT probe disables DCD after the event config armed it | a device with a DC partition and no DSMAS keeps its DCD events armed; they are ignored (`cxl_dcd_supported()` gate). Harmless; v3 could disable the interrupt. |

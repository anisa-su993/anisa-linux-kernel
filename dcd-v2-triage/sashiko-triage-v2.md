# Sashiko replies on the posted v2 CXL series: triage

Thread: https://lore.kernel.org/linux-cxl/20261216014157.17959-1-anisa.su887@gmail.com/T/#t
Posted tip: dcd-cxl-v2 = cxl-half-r23 (bc0bf0abbf5).  Code read at that tip in a detached
read-only worktree.  Prior rounds: sashiko-sweep.md, sashiko-triage-r19.md,
sashiko-triage-r21f.md, open-items.md.  Per-patch detail, with file:line evidence, fix
sketches and a draft reply for every finding, is in sashiko-v2/triage-*.md:

| File | Covers |
|---|---|
| sashiko-v2/triage-small.md | patches 02, 03, 06, 07, 12, 14, 18 |
| sashiko-v2/triage-p04.md | patch 04 |
| sashiko-v2/triage-p05.md | patch 05 |
| sashiko-v2/triage-p10.md | patch 10 |
| sashiko-v2/triage-p11.md | patch 11 |
| sashiko-v2/triage-p13-p15.md | patches 13, 15 |
| sashiko-v2/triage-mock.md | patches 19, 20 |

Sashiko replied on 15 of 20 patches: 77 findings, 54 Medium, 1 High, 22 Low.  22 of them
are on the cxl_test mock.  Verdicts: REAL 16 (counting duplicates once: 13 distinct defects,
3 of them low-severity mock or doc items), ALREADY-DECIDED 33, NIT 15, DESIGN 8, DISAGREE 5.
Nothing changes the posted series' behaviour on real hardware in this half: DCD is forced off
in cxl_walk_cel() until the DAX half's enable commit, so the DCD-path items below are v3
material for both halves, not emergencies.

## Real items, sorted by what they are worth

### A. Fix in v3 (host side)

1. **Event thread livelock when DCD is disabled with a DCD record pending** (p04 #1, High).
   cxl_event_thread() (pci.c:536) computes the drain mask once, including the DCD status
   bit while cxl_dcd_supported(); cxl_mem_get_event_records() (mbox.c:1986) re-tests the
   flag and returns without a Get.  cxl_dcd_dsmas_missing() (cdat.c:292) or the irq-setup
   failure path (pci.c:703) clearing the flag while the DCD status bit is set leaves the
   status never cleared and the IRQ thread spinning.  Verified by hand.  Fix: recompute the
   mask inside the loop, or let cxl_mem_get_event_records() drain the DCD log regardless and
   only gate the handling; READ_ONCE/WRITE_ONCE on dcd_supported (cxlmem.h:956-964).

2. **DCD support is finalized after the memdev is published** (p02 #2, p03 #1, p15 #2 and #4:
   one issue).  devm_cxl_add_classdev() (pci.c:1019) precedes cxl_event_config() (pci.c:1032).
   cxl_mem and cxl_port are PROBE_FORCE_SYNCHRONOUS, so with a firmware-committed decoder in
   the DC partition construct_region() (region.c:3873-3877) passes the cxled_dcd_enabled() gate,
   the region and its dax region are created and the existing-extent scan onlines extents,
   all before cxl_event_config() can clear dcd_supported.  Only the dynamic_ram_1 sysfs group
   follows the disable (pci.c:1038-1045); the region stays with no DCD log service.  Fix:
   evaluate the memdev-independent gates (no vectors, interrupt policy too short, policy read
   failure) before devm_cxl_add_classdev(); fail the probe if the DCD vector request fails,
   as for the other event vectors; have the existing-extent scan refuse to online when
   !cxl_dcd_supported(mds).  The pci.c:1042 refresh hook then becomes dead code.

3. **DC records handled before the batch is cleared** (p04 #3, Medium).  mbox.c:1935-1939
   handles the records, :1946 clears; a failed Clear Event Records leaves the batch on the
   device and the next drain re-fetches and re-handles it (double staging, a second response
   for a closed chain).  Fix: handle the DC records of a batch after its clear succeeded
   (cxl_clear_event_record() only reads the Get payload).

4. **Normalized Addressing** (p05 #1, p06 #2, p06 #3: one issue).  This was r21f item 1,
   deferred "until someone asks on the list".  It has now been asked three times.  A DC
   region can carry CXL_REGION_F_NORMALIZED_ADDRESSING (auto-assembly, ways == 1, PRM root);
   the auto path returns from cxl_region_attach() before the hpa_range assignment, so
   cxled->cxld.hpa_range stays normalized (DPA-equal) while cxlr_dax->hpa_range is SPA.
   dc_extent_build() (extent.c:423-432) subtracts one from the other and cxl_validate_extent()
   (extent.c:303) aligns on the decoder sum.  Fix (3 lines, simpler than the current code):
   region offset = DPA offset into the decoder (DC regions are 1-way), alignment check on
   cxlr_dax->hpa_range.start + that offset, u64 locals.  Patches 05, 06, 07.

5. **count_release_acks() int overflow** (p10 #3, Medium, narrow).  mbox.c:1635-1657 counts
   in int; a chain of >= 46341 records naming one 65536-member group wraps it,
   dc_response_size() (mbox.c:1135) clamps to max_extents = 1 and send_dc_response() issues
   one mailbox command per extent under cxl_rwsem.region.  Fix: resolve once into groups[]
   before allocating, size from sum(nr_extents) + untracked in a size_t, stop at payload
   capacity.

6. **cxl_validate_extent() reads cxled->part shareability, mutable until commit** (p07,
   Medium, low impact).  cxl_dpa_set_part() (hdm.c:637) checks only F_ENABLE, so
   `echo ram > mode` between attach and commit flips the shareability rules applied at
   extent.c:320.  Fix: use cxlr->shareable, as r20 already did for dc_extent_visible().

7. **Alignment check uses PMD_SIZE where the dax layer uses max(align, memremap_compat_align())**
   (p06 #1, Medium; s390 and powerpc only).  extent.c:304-305 and dax/cxl.c:40; dax bus.c:974-981
   is the consumer.  Fix: max_t(unsigned long, PMD_SIZE, memremap_compat_align()).  Also closes
   r19 DAX #13.

8. **Poison -EFAULT not forgiven for the dynamic ram partition** (p03 #2, Medium, low impact).
   region.c:2987 and memdev.c:250 forgive -EFAULT for RAM only; a DC partition resource is
   decode_length * 256M with only extents backed, so a poison walk over a DC decoder can abort.
   Fix: `|| mode == CXL_PARTMODE_DYNAMIC_RAM` in both.

9. **Open DC chain survives an FLR/SBR** (p04 #2, Medium, narrow; the AER half of the claim
   is wrong).  cxl_error_detected() (ras.c) calls device_release_driver() on the memdev before
   NEED_RESET, so the devres cxl_drop_dc_chain action does run on AER recovery.  It does not
   run for cxl_reset_done() (pci.c:1123), where the driver stays bound and an SBR wiped the
   device's chain.  Fix: cxl_drop_dc_chain(mds) from cxl_reset_done().

10. **params.res can be freed between detach and release_groups** (p05 #2, Medium, low impact).
    cxl_decoder_detach() drops the write lock (region.c:2390-2393) before cxl_dax_region_release_groups()
    re-takes it (extent.c:713); a concurrent `size_store(0)` can NULL p->res so
    cxl_region_invalidate_memregion() (region.c:240-241) silently skips.  Matters only for
    CXL_REGION_F_LOCK regions, where the detach-time invalidation is skipped too.  Fix:
    invalidate the immutable cxlr_dax->hpa_range and report a skipped invalidation at error
    level (closes r19 CXL #25).  Standing decision (e) is untouched: this changes which range,
    not the dax-first order.

### B. Fix in v3 (mock and docs)

11. **Mock runtime event records are devres nodes younger than the memdev's** (p19 #3 = p20 #5,
    low).  Reachable only by a raw Get/Clear Event Records ioctl racing an unbind.  Fix:
    kmemdup()/kfree() plus a devm action registered before the classdev, as release_dc_ext()
    does for extents (D26).

12. **Mock dc_response_out_of_order() checks offer order, the host answers a shareable group
    sorted by shared_extn_seq** (p20 #1, latent).  The suite always injects seq ascending, so
    nothing fails today.  Fix: compare shared_extn_seq on the shareable partition, offer_seq
    otherwise; fix the comment at mem.c:2028-2032.

13. **RAW-path refusal of ADD_DC_RESPONSE / RELEASE_DC is undisclosed** (p04 #8, Low, doc only).
    Standing decision (d) stands; add a sentence to the patch 04 commit message and to the
    rationale comment above cxl_disabled_raw_commands[] (mbox.c:74-99).

### C. Nits worth applying while there (no defect, one line each)

- kvcalloc for the groups[] array in cxl_rm_pending() (p10 #4).
- Print raw start/length instead of %pra for an invalid extent in the "holding for retry"
  warning (p10 #7).
- Early return in cxl_dax_region_release_groups() for a non-DC dax_region (p05 #4).
- `if (mds)` guard on the teardown invalidation when the memdev is gone (p05 #5).
- Add validity_flags to the cxl_dynamic_capacity tracepoint (p12).
- Hide create_dynamic_ram*_region on root decoders with interleave_ways != 1 (p18).
- rst "Releasing Extents" line 740-742: "overflows while a chain is open" overstates; the
  code refuses a chain still open when the drain ends (p14).
- Mock: validate-first in mock_add_dc_response() (D36), -EINVAL in dc_accept_extent() (D28),
  %zu (D32), drop the dead `shared` field but keep the attribute (D27), parse the tag before
  mutating in __dc_del_extent_store() (p20 #9), zero-length early return (p20 #10).
- Three-line fix in handle_dcd_chain_event() to drop staged extents after an ENOMEM discard
  (p04 #9); optional zero-length/wrap guard and `nr_returned > total_expected - total_read`
  -> -EIO in cxl_read_extent_list() (p11 #2, #3).

### D. Needs a spec answer, not code

- **Coalesced extents** (p10 #2, p13 #1).  cxl_resolve_extent() and cxl_unlisted_group()
  match accepted extents by exact start+length; a device that merges or splits accepted
  extents in a Release record or in Get DC Extent List would be refused (release) or would
  panic the resync (list).  The host's model everywhere treats the accepted extent as the
  unit and the rst documents the straddle rule.  Whether the spec lets a device coalesce
  could not be settled from the tree.  If it does, both matchers need a coverage match.

## Already decided, no change

Every other Medium repeats a recorded decision.  By topic, with where it was decided:

| Topic | Findings | Decision |
|---|---|---|
| Chain split across per-record device_lock / detach | p04 #4 | r19 CXL #3/#5, r21f CXL #2/#3 (design) |
| More-chained payload serialization | p04 #6 | A15, cover letter "still open" (standing decision c); the suggested mbox_mutex fix would self-deadlock |
| log_lock held across DCD handling | p04 #5, p13 #5 | base-tree serialisation; r19 CXL #20 |
| DSMAS-missing leaves DCD IRQ armed | p04 #7 | r19 DAX #19, r21f DAX 13: v3 candidate |
| Deferred chain abort on log overflow | p13 #4, p14 | r19 CXL #19/#20 declined 14 Dec; r21f CXL #21 |
| Resync skips forced-release check on read error | p13 #3 | sweep #23, r19 D6, r21f CXL #22: v3 |
| Unterminated More=1 chain on mid-chain response error | p05 #6 | sweep #3/#12, r21f CXL #10: v3 "needs an undo release" |
| Untracked extents batched with torn-down groups | p10 #1 | A66, open-items B.6, fixes-squashed 9 |
| Over-broad wbinvd / once per region | p10 #5, p05 #5 | A64, applied in r21 |
| Quadratic scans under global locks | p05 #3/#4, p11 #5/#6/#7, p13 #2/#7 | r17 #10, r19 CXL #22, r21f CXL #6/#8/#9/#18/#20: perf nit, declined |
| Extent-list bound / u32 overflow | p11 #3, p13 #6 | sweep #19, open hardening |
| No invalidation before Release DC on recovered extents | p11 #8 | r21f CXL #16: never mapped by this host |
| Probe recovers extents before devm_create_dev_dax() | p11 #9 | r21f CXL #19 |
| Release skipped on intra-group overlap / recovered group online elsewhere | p11 #10 | r21f CXL #15, standing decision (f) |
| Concurrent sysfs_update_group() | p15 #3 | r21f CXL #24 |
| dcd_supported data race in visible() | p15 #4 | r19 CXL #8 (folds into item 2 above) |
| Mock: OOB/invalid free in clear, size_in checks, rollback, -ENOMEM, %zu, dead field, injection races | p19 #2, p20 #2/#4/#6/#7/#8/#11/#14 | sweep D23-D36, r19 CXL #38-#41, r21f CXL #25-#39 |

## Disagree

- p11 #1 (unpublish race): the window exists; recovered groups go back to the device, nothing
  mapped, no add slips through.
- p05 #7 (async dax probe vs release_groups): a probe landing in the window has never bound,
  so no groups of that region exist; every extent resolves -ENXIO after unpublish.
- p15 #1 (ram/pmem sysfs on Type 2): the base tree already calls cxl_memdev_update_perf()
  unconditionally (v7.4-rc7 cdat.c:504); dynamic_ram_1 is SYSFS_GROUP_INVISIBLE for NULL mds.
- p19 #1 (event log capacity "breaks existing tests"): the arithmetic (15 slots, 18 FAIL
  insertions, 3 overflows) is right; cxl-events.sh counts per-log trace lines and one overflow
  line, unchanged at 3/16/2/1.  Not verified by a run, only by arithmetic.
- p02 #1 (mode_show/alloc with DCD disabled): CDAT is parsed before the endpoint's decoders
  exist, so the DSMAS path never lets mode_store bind a DC partition.

## Design choices stated as such

p20 #3 (one static UUID across mock regions: one non-shareable memdev under test at a time),
p20 #13 (DCD on for cxl_rcd mock devices), p11 #4 (release on non-conflict build errors,
r21/A70 policy), p05 #3 and p04 #5 as above.

## Suggested handling on the list

Reply once per patch, grouping duplicates.  Say which items are taken for v3 (A and B above),
point the repeats at the v1 thread or the cover letter's "still open" section, and ask the
spec question in D on patch 13 or 10.  Draft replies for every finding, in the author's voice
and derived from the code, are in the per-patch files.

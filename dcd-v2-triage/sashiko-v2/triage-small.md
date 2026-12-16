# Sashiko v2 (posted series) triage: patches 02, 03, 06, 07, 12, 14, 18

Code read at the posted tip, worktree `/tmp/claude-0/s/907188311055/scratchpad/src/linux-review`
(20 commits on v7.4-rc7; 01 = 291db700b5c ... 20 = bc0bf0abbf5).  Patch numbers below are the
posted positions.  Nothing was changed, built or sent.  Prior decisions respected:
dcd-v2-triage/sashiko-triage-r21f.md, sashiko-triage-r19.md, sashiko-sweep.md, open-items.md.

| Patch | Finding (tool's title) | Sev | Verdict |
|---|---|---|---|
| 02 | mode_show() and __cxl_dpa_alloc() ignore disabled DCD state | Medium | NIT (mode_show half: DESIGN; alloc half folds into the next row) |
| 02 | unsynchronized TOCTOU race on dcd_supported in mode_store() | Medium | REAL (low impact here; one issue with 03#1 and p15#2) |
| 03 | cxled_dcd_enabled() races with and precedes cxl_event_config() | Medium | REAL (the consequential form of the same issue: auto-assembled DC region built before DCD is final) |
| 03 | poison_efault_forgiven() omits CXL_PARTMODE_DYNAMIC_RAM | Medium | REAL (low; two one-line changes) |
| 06 | cxl_validate_extent() checks PMD_SIZE not memremap alignment | Medium | REAL (arch-specific; same root as r19 DAX #13; one max_t()) |
| 06 | cxl_validate_extent() ignores CXL_REGION_F_NORMALIZED_ADDRESSING | Medium | ALREADY-DECIDED (r21f #1, deferred by the author; same as p05#1) |
| 06 | dc_extent_build() underflows HPA under Normalized Addressing | Medium | ALREADY-DECIDED (r21f #1; same as p05#1 and the row above) |
| 07 | cxl_validate_extent() reads mutable cxled->part shareability | Medium | REAL (low; use cxlr->shareable, as r20 did for dc_extent_visible()) |
| 12 | cxl_dynamic_capacity tracepoint omits validity_flags | Low | NIT (Alison's v1 A83 was answered only for the flags byte) |
| 14 | cxl_mem_get_records_log() defers DC chain abort on log overflow | Medium | ALREADY-DECIDED (r19 CXL #19/#20 declined 14 Dec; r21f CXL #21); one rst clause overstates |
| 18 | cxl_root_decoder_visible() ignores interleave_ways for DC | Medium | NIT (UX; a region that can never be configured can be created) |

Groupings:
- p02#2, p03#1 and p15#2 ("probe order leaves active DC regions after cxl_event_config()
  disables DCD") plus p15#4 (KCSAN data race on dcd_supported) are one issue: `dcd_supported`
  is finalized at the end of `cxl_event_config()`, after the memdev, endpoint port and decoders
  are published.  r19 CXL #8 (unannotated read in the IRQ thread) is the annotation half of it.
- p06#2 and p06#3 are the two halves of p05#1 (the Normalized Addressing arithmetic): one
  sum in `cxl_validate_extent()`, the same sum plus the subtraction in `dc_extent_build()`.
- p02#1's `__cxl_dpa_alloc()` half only matters inside the p02#2 window (see below).

---

## 02#1 mode_show() / __cxl_dpa_alloc() ignore disabled DCD  [Medium]  -> NIT / DESIGN

Evidence.
- `drivers/cxl/core/port.c:240-258` mode_show() prints `cxl_dc_mode_name(part.shareable,
  part.read_only)` for a decoder whose `cxled->part` is the DC partition, with no DCD check;
  `:279-281` mode_store() refuses `dynamic_ram*` with -ENXIO when `!cxled_dcd_enabled()`.
- `drivers/cxl/port.c:134,141`: the endpoint port probe runs `cxl_endpoint_parse_cdat()` (which
  calls `cxl_dcd_dsmas_missing()`, cdat.c:278-295) BEFORE `devm_cxl_endpoint_decoders_setup()`.
  So on the DSMAS path DCD is already off when the decoders appear; `mode_store()` then never
  binds a DC partition, and the only decoders showing `dynamic_ram` are pre-programmed ones
  that `__cxl_dpa_reserve()` (hdm.c:428-433) bound by DPA containment.  Those already have
  `dpa_res`, so `__cxl_dpa_alloc()` returns -EBUSY for them (hdm.c:388-392 via `__cxl_dpa_reserve`,
  and `:681-684` F_ENABLE).  `discover_region()` -> `construct_region()` refuses them at
  region.c:3873-3877 ("DCD not enabled").
- `hdm.c:665-733` `__cxl_dpa_alloc()` indeed has no `cxled_dcd_enabled()` check; the path "part
  assigned to DC, then DCD disabled, then dpa_size written" exists only in the probe window of
  02#2, and the allocation is harmless (attach refuses at region.c:2099-2102; `dpa_size=0` frees it).

Verdict: mode_show() reporting the partition the decoder's DPA sits in is a fact of the HDM
programming, not a claim that DCD works; DCD state is the memdev's (`dynamic_ram_1` is hidden
when DCD is off, memdev.c:604).  With DSMAS missing the flags are false, so the name is the
plainest selector; cosmetic.  The alloc half is covered by the fix for 02#2.

Draft reply:
> mode reports which partition the decoder's DPA is in; DCD being usable is a memdev property
> and the memdev's dynamic_ram_1 group is hidden when it is off.  On the no-DSMAS path the CDAT
> is parsed before the endpoint's decoders are set up (cxl_endpoint_port_probe()), so the only
> decoders that read dynamic_ram there are pre-programmed ones, which already hold their DPA
> (__cxl_dpa_alloc() returns -EBUSY) and which construct_region() refuses.  The dpa_size window
> you describe is the probe-order window of your second point; see there.

## 02#2 TOCTOU on dcd_supported in mode_store()  [Medium]  -> REAL (low impact; same issue as 03#1)

See 03#1 for the full analysis; this is the harmless half.  `mode_store()` reads
`mds->dcd_supported` (port.c:280 -> core.h:31-36 -> cxlmem.h:956-959, plain load) while
`cxl_event_config()` may clear it with a plain store (cxlmem.h:961-964, called from pci.c:755,
773, 815 and 703).  A decoder bound to the DC partition after the disable cannot join a region:
`cxl_region_attach()` re-checks at region.c:2099-2102 and `construct_region()` at :3873-3877.
So this path ends in a decoder with a useless partition selection, which `mode`/`dpa_size`
writes undo.  The tool's proposed fix (check inside `cxl_dpa_set_part()` under `cxl_rwsem.dpa`
and take that lock in `cxl_disable_dcd()`) narrows the window but does not close it for the
attach/construct readers, which hold `cxl_rwsem.region`, not `.dpa`; the fix is in 03#1.

## 03#1 cxled_dcd_enabled() races with and precedes cxl_event_config()  [Medium]  -> REAL

Evidence (the ordering claim is right and needs no race for the auto-assembly path).
- `drivers/cxl/pci.c:1013` `devm_cxl_add_classdev()` precedes `:1032-1033`
  `cxl_event_config()`.  `drivers/cxl/mem.c:324` `.probe_type = PROBE_FORCE_SYNCHRONOUS`, so
  when the port topology is already up, `cxl_mem_probe()` -> `devm_cxl_add_endpoint()` ->
  `cxl_endpoint_port_probe()` (port.c:126-170) -> `discover_region()` -> `construct_region()`
  (region.c:3863-3900) runs INSIDE `devm_cxl_add_classdev()`, i.e. before `cxl_event_config()`.
- `construct_region()` checks `cxled_dcd_enabled()` at region.c:3873-3877 and builds the region;
  `cxl_event_config()` can then clear `dcd_supported` at pci.c:755 (`!irq_avail`), :773 (policy
  shorter than `sizeof(policy)`), :815 (BIOS-owned logs and the policy read failed) or :703
  (DCD vector request failed).  Nothing walks back a region built in between; the memdev hook
  at pci.c:1042-1045 only refreshes the sysfs group.
- Consequence: a committed DC region (and, once the DAX half binds, a dax_region that reads the
  extent list, mbox.c `cxl_process_extent_list()`, which does not consult `dcd_supported`)
  on a memdev whose DCD log is never read again: `cxl_mem_get_event_records()` gates the DCD
  log on `cxl_dcd_supported(mds)` (mbox.c:1986).  A later device-initiated release, or a forced
  release, is never seen by the host.  Needs a BIOS-committed DC decoder on a platform where
  one of the four conditions holds, so rare, but deterministic on such a platform, not a race.
- The sysfs variant (user writes `mode`, `dpa_size`, creates and commits a region in the few ms
  between classdev and event config) is the same hole reached by a udev-driven tool.
- The KCSAN point (p15#4, r19 CXL #8): `cxl_dcd_supported()`/`cxl_disable_dcd()` are plain
  accesses (cxlmem.h:956-964); r19 called it a valid nit; fixes-squashed.md has no READ_ONCE
  entry, so it was not applied.

Fix sketch (v3).
1. Decide DCD before the memdev is published.  Three of the four disabling conditions need only
   the mailbox and `irq_avail` (computed at pci.c:~965, before classdev): `!irq_avail`, the
   `cxl_event_get_int_policy()` result/`policy_size < sizeof(policy)`, and the BIOS-owned-logs
   policy-read failure.  Move them into a small `cxl_dcd_event_precheck(mds, irq_avail)` called
   right after `cxl_configure_dcd()` (pci.c:1002-1006), so `dcd_supported` is final when
   `devm_cxl_add_classdev()` runs; `cxl_event_config()` keeps re-reading the policy as today.
2. The one condition that must stay after publication, `cxl_event_req_irq()` failing for the DCD
   vector (pci.c:699-712), is a kernel resource failure during probe: fail the probe (`return rc`,
   as `cxl_event_irqsetup()` failures already do at :695) instead of disabling DCD under a
   published memdev.  With 1 and 2 the pci.c:1042-1045 refresh hook becomes dead and can go.
3. `READ_ONCE()`/`WRITE_ONCE()` in the two cxlmem.h accessors for the DSMAS-path write, which is
   legitimately concurrent with IRQ-thread reads.
The attach/construct checks stay as the backstop for the DSMAS path (which already runs before
the decoders exist, port.c:134/141).

Draft reply (covers 02#2, 03#1, p15#2/#4):
> Right: cxl_event_config() is where DCD support becomes final, and it runs after
> devm_cxl_add_classdev() has published the memdev; cxl_mem probes synchronously, so with the
> topology up an auto-assembled DC region can be built before that decision.  The sysfs checks
> catch a region created after the disable, not one created before it.  In v3 the conditions that
> only need the mailbox and the interrupt-vector count (no interrupts, short interrupt policy,
> policy read failed) are evaluated before the memdev is registered, so dcd_supported is final
> when the endpoint comes up; a failure to request the DCD vector then fails the probe like the
> other event-log vectors do, instead of disabling DCD under a published memdev.  I will also
> annotate the two accessors since the CDAT path writes the flag while the IRQ thread reads it.

## 03#2 poison_efault_forgiven() omits CXL_PARTMODE_DYNAMIC_RAM  [Medium]  -> REAL (low)

Evidence.
- `drivers/cxl/core/region.c:2985-2988` forgives -EFAULT for `CXL_PARTMODE_RAM` only; used at
  :3018 (`cxl_get_poison_unmapped()`, which `continue`s past a forgiven partition) and
  :3058/:3065 (`poison_by_decoder()`, which returns the error and aborts the walk otherwise).
- `drivers/cxl/core/memdev.c:250` same, RAM only; the loop runs on and returns the last `rc`.
- `cxlmem.h:179` maps `PADDR` to -EFAULT.  The DC partition resource is `decode_length * 256M`
  (mbox.c:2200-2208, `cxl_dc_check()`), while only accepted extents are backed, so a Get Poison
  List over a DC decoder's whole `dpa_res` or over the unmapped tail of the partition is exactly
  the request a device may answer with "physical address specified is invalid".
- Whether the spec mandates poison-list support for DC capacity: unverified here (the tree does
  not carry that text).  Harmless either way: forgiving lets the walk reach the other partitions,
  which is the reason the base tree forgives volatile capacity.
- The mock (tools/testing/cxl/test/mem.c:1516-1533) never returns PADDR, so cxl_test cannot show it.

Fix sketch: `mode == CXL_PARTMODE_RAM || mode == CXL_PARTMODE_DYNAMIC_RAM` in both helpers
(region.c:2987, memdev.c:250), patch 03; one sentence in the Changes.

Draft reply:
> Yes.  The DC partition resource spans the decode length while only accepted extents are
> backed, so a device may well answer the walk over a DC decoder or the partition's unmapped
> tail with Invalid Physical Address, and today that aborts trigger_poison_list.  v3 forgives
> -EFAULT for dynamic ram capacity in poison_efault_forgiven() and cxl_get_poison_by_memdev(),
> the same as for ram.

## 06#1 PMD_SIZE vs memremap_compat_align()  [Medium]  -> REAL (arch-specific, low; same root as r19 DAX #13)

Evidence.
- `drivers/cxl/core/extent.c:303-310` requires HPA and length aligned to `PMD_SIZE`.
- `drivers/dax/cxl.c:39-40` creates the dax_region with `PMD_SIZE`; `drivers/dax/bus.c:974-981`
  `alloc_is_aligned()` requires `max(dev_dax->align, memremap_compat_align())`, and the generic
  `memremap_compat_align()` (mm/memremap.c:34) is SUBSECTION_SIZE, 2 MiB; powerpc overrides it
  (arch/powerpc/mm/book3s64/pgtable.c:619).  On x86 and arm64 PMD_SIZE >= 2 MiB, so nothing
  changes there; on s390 (1 MiB PMD) or powerpc the validator accepts what the dax layer refuses.
- r19 DAX #13 (sashiko-triage-r19.md:72, :457-466) recorded the same gap from the dax side
  (`find_uuid_extent()` keeps returning the misaligned extent); it was neither applied nor
  declined.

Fix sketch: in `cxl_validate_extent()` align against
`max_t(unsigned long, PMD_SIZE, memremap_compat_align())` (and the same value for the region
align in drivers/dax/cxl.c:40 so the message and the dax check agree).  One expression, patch 06;
closes r19 DAX #13 too, since no unmappable extent is ever stored.

Draft reply:
> On x86 and arm64 PMD_SIZE is already at least the memremap compat alignment, which is why the
> check reads PMD_SIZE, but the dax layer's rule is max(align, memremap_compat_align()), and
> refusing in the validator what the dax layer cannot map is the point of the check.  v3 aligns
> against that maximum.

## 06#2 + 06#3 Normalized Addressing (sum in validator, underflow in dc_extent_build())  [Medium]  -> ALREADY-DECIDED (r21f #1)

Evidence (the claim is correct).
- `drivers/cxl/core/atl.c:99-102,175-178` translate `ctx->hpa_range` to SPA and set
  `CXL_DECODER_F_NORMALIZED_ADDRESSING` on the endpoint decoder, but leave the decoder's own
  `cxld->hpa_range` at the programmed (normalized, == DPA) value; region.c:1178-1179 lifts the
  flag to the region; `cxl_dpa_to_hpa()` (region.c:3481-3482) refuses the linear conversion.
- `extent.c:303` and `:424,432` compute `cxled->cxld.hpa_range.start + dpa_offset` and subtract
  `cxlr_dax->hpa_range.start` (SPA): wrong by the normalization delta, underflowing when the SPA
  base is above the DPA.  Reachable only on an auto-assembled 1-way DC region on a PRM platform
  (atl.c:81-85 refuses ways != 1).
- sashiko-triage-r21f.md "Decisions needed" item 1: Anisa deferred ("leave it until someone
  asks for it on the list"); the fix recorded there is the region offset = `dpa_offset` (a 1-way
  endpoint decoder maps its DPA range contiguously onto the region, so the sum and the subtraction
  cancel) and the alignment check on `cxlr_dax->hpa_range.start + dpa_offset`.  Three lines,
  patches 05 and 06.  Same finding as p05#1.

Note for the author: the deferral condition is now met, the tool asked on the list twice.  The
fix is smaller than the code it replaces; recommended for v3, her call.  The draft below assumes
she takes it; if not, reply that normalized-address platforms are out of scope for this series
and that `construct_region()` could refuse a DC region carrying the flag (one `test_bit` there).

Draft reply (if taken):
> Correct, on a PRM-translated region the decoder's hpa_range is still the normalized one while
> the region's is the SPA, so the sum and the subtraction do not cancel.  A DC region is 1-way,
> so the endpoint decoder maps its DPA range contiguously onto the region: in v3 the extent's
> region offset is simply the DPA offset, and the alignment check uses the region's HPA base plus
> that offset.  That drops the decoder hpa_range from both places.

## 07 cxl_validate_extent() reads mutable cxled->part  [Medium]  -> REAL (low)

Evidence.
- `drivers/cxl/core/hdm.c:627-662` `cxl_dpa_set_part()` refuses only `CXL_DECODER_F_ENABLE`
  (:637-638); it checks neither `cxled->dpa_res` nor `cxled->cxld.region`.  (`cxl_dpa_free()`,
  hdm.c:600-612, does check the region, so the asymmetry is upstream's.)
- `cxl_region_attach()` (region.c:2084-2110) verifies `part[cxled->part]` against the region's
  mode and flavor at attach; `__commit()` (region.c:377-410) and `cxl_region_decode_commit()`
  program from `dpa_res` and never look at `cxled->part` again; F_ENABLE is only set at commit.
  So `echo ram > decoderX.Y/mode` between attach and commit is accepted and leaves `cxled->part`
  on a RAM partition while `dpa_res` and the region are DC.
- `extent.c:320` then reads `mds->cxlds.part[cxled->part].shareable` (false for the RAM
  partition): on a shareable region the null-tag and dense-seq checks are skipped and every
  shareable extent is refused at :335-340 ("non-shareable partition but shared_extn_seq");
  on a non-shareable region, if the device also had a shareable partition, the inverse.  A
  device with one DC partition and a ram partition is enough to hit the first case.
- r20 already switched `dc_extent_visible()` to `cxlr->shareable` for the same reason
  (r19 CXL #28, extent.c:49-50); the region's flavor is fixed at creation and checked against
  the partition at attach, so it is the stable source.

Fix sketch: `cxlr->shareable` at extent.c:320 (pass `cxlr` or read `cxlr_dax->cxlr`), patch 07.
Separately, `cxl_dpa_set_part()` refusing a decoder with `dpa_res` set (mirroring
`cxl_dpa_free()`'s region check) is an upstream fix worth its own patch, outside this series.

Draft reply:
> The region's flavor is fixed at creation and checked against the partition when the decoder
> attaches, and nothing re-checks cxled->part after that, so a mode write between attach and
> commit does leave the two apart.  v3 reads cxlr->shareable here, as dc_extent_visible()
> already does.  cxl_dpa_set_part() accepting a mode change while the decoder holds DPA is
> pre-existing; I would rather fix that separately than fold it into this series.

## 12 cxl_dynamic_capacity omits validity_flags  [Low]  -> NIT

Evidence.
- `drivers/cxl/core/trace.h:1129-1185`: the entry has `event_type`, `updated_region_index`,
  `flags`, extent fields; no `validity_flags`.  `include/cxl/event.h:166-181` carries
  `u8 validity_flags` right after `event_type`.  The other record tracepoints record it
  (trace.h:480, 617, 846, 949).
- replies/alison-schofield.md A83: Alison's v1 remark had two sentences (flags byte missing;
  other tracepoints record validity_flags); the v1 reply answered the first only.
- What the byte qualifies in Table 8-229 is not in the tree: unverified.  The dropped `host_id`
  (A82) is the FM-only field; if the validity byte only qualifies it, tracing it is of little
  use, but it costs one byte and keeps the record whole.

Draft reply:
> Alison raised this on v1 and I only answered the flags-byte half.  It is one byte and the other
> record tracepoints carry theirs; v3 adds validity_flags to the entry and the format.

## 14 cxl_mem_get_records_log() defers the chain abort on overflow  [Medium]  -> ALREADY-DECIDED

Evidence (the mechanism described is right).
- `drivers/cxl/core/mbox.c:1936-1943` handles a payload's records before `:1943-1946` tests
  `CXL_GET_EVENT_FLAG_OVERFLOW` (sets `resync`), `:1948` clears, loop continues; the abort is in
  `cxl_dc_resync()` (:2633-2636) after `mutex_unlock(log_lock)` (:1957-1959).
  `handle_dcd_chain_event()` (:1814-1822) appends a same-type record to the open chain, so a chain
  logged after the clear and read in the same drain closes the stale head; `cxl_add_pending()`
  then answers with what arrived (a shareable group with its tail lost passes the dense check,
  seqs 0..k are present).  The device treats extents absent from the response as not accepted
  (the Add response semantics already relied on in `cxl_dc_chain_abort()`), so the outcome is a
  partial accept the device is told about, not a desync.
- Decision: sashiko-triage-r19.md header ("Declined for v2: CXL #19/#20 ... the abort stays
  after the drain; P13's design stands", Anisa 14 Dec), rows :61-62 and :386-399;
  sashiko-triage-r21f.md CXL #21 "repeat, declined".  The tool's suggested fix is r19 #19's.
- The rst clause the tool quotes (cxl-driver.rst:740-742 "when the Dynamic Capacity Event Log
  overflows while a chain is open (see the end of this section)") is broader than the code: the
  code refuses a chain still open WHEN THE DRAIN ENDS.  Doc nit, author's call: either the
  five-line move the finding asks for (abort right after an overflow-flagged DCD payload, under
  log_lock) which makes the sentence true, or "still open when the log has been drained" in the rst.

Draft reply:
> The abort is deliberately in one place, after the drain: that is where the host knows whether
> a chain is still open with its tail possibly among the lost records.  A same-type chain the
> device logs after the clear and that the same drain reads does join the open head; the response
> then lists what arrived and the device reclaims the rest of the offer, as for any partial
> accept, so host and device do not disagree about what is accepted.  I will tighten the rst to
> say a chain still open when the drain ends is refused.

## 18 cxl_root_decoder_visible() ignores interleave_ways for DC  [Medium]  -> NIT (UX)

Evidence.
- `drivers/cxl/core/port.c:424-429` shows the four create files whenever `can_create_ram()`.
- `region.c:498-501` refuses `val != 1` for DC; `:511-514` refuses `val == 1` when
  `cxld->interleave_ways > 1` (`1 / 2 == 0`, `is_power_of_2(0)` is false).  `alloc_hpa()` (:682)
  then fails for want of ways.  The auto path already refuses at `construct_region()`
  (:3878-3882) and `cxl_prm_setup_root()`.  No default `interleave_ways` is preset for DC
  regions.  So on a host-bridge-interleaved root decoder the files create a region that can only
  be deleted.  Nothing leaks; `delete_region` is visible (:431-433).

Fix sketch (if wanted): add `cxlrd->cxlsd.cxld.interleave_ways == 1` to the visibility condition
at port.c:424-429 and refuse `CXL_PARTMODE_DYNAMIC_RAM` in `__create_region()` (region.c:2844-2852)
when the root decoder interleaves; three lines, patch 18, plus one ABI sentence ("present when
the root decoder does not interleave").

Draft reply:
> True, on an interleaved root decoder a dynamic region can be created but interleave_ways can
> never be set, so it is only ever deleted.  Interleaving DC is refused for now, so v3 hides the
> four files when the root decoder's interleave_ways is not 1 and refuses the mode in
> __create_region() for the auto path's sake too.

---

## Summary: REAL items

1. **03#1 (with 02#2, p15#2/#4): DCD support is finalized after the memdev is published.**
   `construct_region()`/`cxl_region_attach()` read `dcd_supported` before `cxl_event_config()`
   can clear it; an auto-assembled DC region can outlive the disable with no DCD log service.
   Fix: evaluate the mailbox/irq-count conditions before `devm_cxl_add_classdev()`, fail the probe
   on a DCD vector request failure, READ_ONCE/WRITE_ONCE in the accessors.  Patch 02/03 + pci.c.
2. **03#2: poison -EFAULT not forgiven for dynamic ram.**  region.c:2987 and memdev.c:250, one
   `||` each.  Patch 03.
3. **06#1: validator aligns to PMD_SIZE, dax layer to max(PMD_SIZE, memremap_compat_align()).**
   s390/powerpc only.  `max_t()` at extent.c:304-305 (and dax/cxl.c:40).  Patch 06; closes r19 DAX #13.
4. **07: `cxl_validate_extent()` reads `part[cxled->part].shareable`, mutable until commit.**
   Use `cxlr->shareable` at extent.c:320.  Patch 07.  (`cxl_dpa_set_part()` not checking
   `dpa_res` is upstream; separate patch.)

Pending the author's call: 06#2/#3 (Normalized Addressing; deferred in r21f "until someone asks
on the list", which has now happened; 3-line fix), 12 (add validity_flags, 1 byte), 14 (rst
clause vs code; declined code change stands), 18 (hide the create files on interleaved root
decoders, 3 lines).  02#1 needs no change.

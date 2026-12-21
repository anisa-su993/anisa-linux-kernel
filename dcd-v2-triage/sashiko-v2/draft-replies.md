# Draft replies to the Sashiko findings on the posted v2 CXL series

Extracted from the per-patch triage files in this directory (16 Dec), one block per finding,
in the order of the per-patch files.  Each block: the finding, the verdict line from the
triage where it has one, then the draft reply as a quote.  Drafts are in the author's voice
and were derived from the code at the posted tip (dcd-cxl-v2 = bc0bf0abbf5).  Evidence and
fix sketches stay in the per-patch files.  Review here; edit there.

# Sashiko v2 (posted series) triage: patches 02, 03, 06, 07, 12, 14, 18

## 02#1 mode_show() / __cxl_dpa_alloc() ignore disabled DCD  [Medium]  -> NIT / DESIGN

_Verdict: mode_show() reporting the partition the decoder's DPA sits in is a fact of the HDM_

> mode reports which partition the decoder's DPA is in; DCD being usable is a memdev property
> and the memdev's dynamic_ram_1 group is hidden when it is off.  On the no-DSMAS path the CDAT
> is parsed before the endpoint's decoders are set up (cxl_endpoint_port_probe()), so the only
> decoders that read dynamic_ram there are pre-programmed ones, which already hold their DPA
> (__cxl_dpa_alloc() returns -EBUSY) and which construct_region() refuses.  The dpa_size window
> you describe is the probe-order window of your second point; see there.

## 02#2 TOCTOU on dcd_supported in mode_store()  [Medium]  -> REAL (low impact; same issue as 03#1)

_(covered by the 03#1 draft below)_

## 03#1 cxled_dcd_enabled() races with and precedes cxl_event_config()  [Medium]  -> REAL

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

> Yes.  The DC partition resource spans the decode length while only accepted extents are
> backed, so a device may well answer the walk over a DC decoder or the partition's unmapped
> tail with Invalid Physical Address, and today that aborts trigger_poison_list.  v3 forgives
> -EFAULT for dynamic ram capacity in poison_efault_forgiven() and cxl_get_poison_by_memdev(),
> the same as for ram.

## 06#1 PMD_SIZE vs memremap_compat_align()  [Medium]  -> REAL (arch-specific, low; same root as r19 DAX #13)

> On x86 and arm64 PMD_SIZE is already at least the memremap compat alignment, which is why the
> check reads PMD_SIZE, but the dax layer's rule is max(align, memremap_compat_align()), and
> refusing in the validator what the dax layer cannot map is the point of the check.  v3 aligns
> against that maximum.

## 06#2 + 06#3 Normalized Addressing (sum in validator, underflow in dc_extent_build())  [Medium]  -> ALREADY-DECIDED (r21f #1)

> Correct, on a PRM-translated region the decoder's hpa_range is still the normalized one while
> the region's is the SPA, so the sum and the subtraction do not cancel.  A DC region is 1-way,
> so the endpoint decoder maps its DPA range contiguously onto the region: in v3 the extent's
> region offset is simply the DPA offset, and the alignment check uses the region's HPA base plus
> that offset.  That drops the decoder hpa_range from both places.

## 07 cxl_validate_extent() reads mutable cxled->part  [Medium]  -> REAL (low)

> The region's flavor is fixed at creation and checked against the partition when the decoder
> attaches, and nothing re-checks cxled->part after that, so a mode write between attach and
> commit does leave the two apart.  v3 reads cxlr->shareable here, as dc_extent_visible()
> already does.  cxl_dpa_set_part() accepting a mode change while the decoder holds DPA is
> pre-existing; I would rather fix that separately than fold it into this series.

## 12 cxl_dynamic_capacity omits validity_flags  [Low]  -> NIT

> Alison raised this on v1 and I only answered the flags-byte half.  It is one byte and the other
> record tracepoints carry theirs; v3 adds validity_flags to the entry and the format.

## 14 cxl_mem_get_records_log() defers the chain abort on overflow  [Medium]  -> ALREADY-DECIDED

> The abort is deliberately in one place, after the drain: that is where the host knows whether
> a chain is still open with its tail possibly among the lost records.  A same-type chain the
> device logs after the clear and that the same drain reads does join the open head; the response
> then lists what arrived and the device reclaims the rest of the offer, as for any partial
> accept, so host and device do not disagree about what is accepted.  I will tighten the rst to
> say a chain still open when the drain ends is refused.

## 18 cxl_root_decoder_visible() ignores interleave_ways for DC  [Medium]  -> NIT (UX)

> True, on an interleaved root decoder a dynamic region can be created but interleave_ways can
> never be set, so it is only ever deleted.  Interleaving DC is refused for now, so v3 hides the
> four files when the root decoder's interleave_ways is not 1 and refuses the mode in
> __create_region() for the auto path's sake too.


# Sashiko v2 findings, patch 04 "cxl/mem: Introduce DC event handlers": triage

## 1. Data race and livelock in cxl_event_thread() on mds->dcd_supported (High)

_Verdict: REAL.  The window is small, the consequence is a kernel thread that never returns._

> Right, the mask is taken once at the top of cxl_event_thread() and cxl_mem_get_event_records()
> tests mds->dcd_supported again, so a cxl_disable_dcd() from the endpoint port probe (no DSMAS
> for the DC partition) between the two leaves the DCD status bit set with nobody reading that
> log, and the `while (status)` loop never exits.  It needs a DCD record pending at that exact
> moment, but once it happens the IRQ thread spins forever.  For v3 I will recompute the mask
> on every pass of the loop so a late disable masks the DCD bit off on the next iteration, and
> annotate the flag accesses.

## 2. Open DC event chains survive AER reset recovery and SBR (Medium)

_Verdict: REAL, narrow.  The v2 devres action covers what its comment says, the detach; it_

> The devres action drops the chain that is open when cxl_mem detaches, which is what AER's
> error_detected() does before the reset.  You are right that it does not cover a More=1 record
> fetched between that detach and slot_reset(), nor an SBR, which does not detach cxl_mem at all:
> both leave pre-reset extents staged in mds->dc_chain for the next chain of the same type to
> pick up, and the device no longer knows them.  For v3 I will drop the chain from
> cxl_slot_reset() before the re-attach and from cxl_reset_done(), using the same
> cxl_drop_dc_chain().

## 3. DCD records processed before cxl_clear_event_record(); replay on failure (Medium)

_Verdict: REAL.  Needs Clear Event Records to fail (kvzalloc at mbox.c:1061, or the device), so_

> Agreed.  If Clear Event Records fails the thread re-fetches the batch and, as written, stages
> the same extents again and answers an already-answered chain a second time (the device refuses
> that response, and for a release the host then logs a failure for capacity that was released).
> cxl_clear_event_record() only reads the Get payload, so for v3 I will handle the DC records of
> a batch after its clear has succeeded; a batch whose clear fails is handled when it is
> re-fetched and cleared.

## 4. Per-record device_lock lets cxl_drop_dc_chain() split an active chain (Medium)

_Verdict: ALREADY-DECIDED.  r19 CXL #3/#5 ("aborted chain's tail becomes a new chain",_

> That split is the documented behaviour when the memdev driver goes away mid-chain: the drop
> on detach refuses what was staged, and the tail is handled on its own, with nothing to accept
> (no endpoint, no region) for an add and nothing owned for a release, so the host never ends up
> holding capacity from it; the device does see two responses.  Making the tail skip to its
> closing record needs a chain state that survives the rebind; I would rather keep that for a
> follow-up than grow this patch.

## 5. Holding log_lock across DCD handling blocks Fatal event logs (Medium)

_Verdict: DESIGN.  The observation is correct; the serialisation is the base tree's single event_

> Correct: the ordering only applies within one pass of the thread, and a Fatal interrupt on
> another vector waits on log_lock for the DCD batch in progress, as it already waits for a long
> Informational drain today, because the logs share one buffer.  The wait is one batch and its
> responses, and a Fatal record is only traced.  Giving the DC log its own buffer and lock is a
> reasonable follow-up; I will reword the changelog item to say the ordering is within a pass.

## 6. cxl_send_dc_response() does not serialize More-chained payloads (Medium)

_Verdict: ALREADY-DECIDED, open on the list (open-items.md B.5 / A15; cover letter "Not changed in_

> This is the question Alison raised on v1 and the cover letter lists as still open: the DC
> responses never interleave among themselves (chain lock, and the teardown's Release DC under
> the region lock), unrelated commands can run between two payloads of one response.  Holding
> mbox_mutex from the core is not possible as is, the pci mailbox takes it per command, so it
> would mean a new multi-command entry point; I would like the reading of Table 8-352 settled on
> the list first and then do that in v3 if it is required.

## 7. cxl_dcd_dsmas_missing() disables DCD while leaving the DCD IRQ armed (Medium)

_Verdict: ALREADY-DECIDED (r19 DAX #19 "valid design gap, base-tree code"; r21f DAX 13 "harmless;_

> Known gap, in the base tree's cxl_dcd_dsmas_missing(): it turns DCD off in software and the
> device keeps its DCD interrupt policy, so those interrupts are ignored and the log is left to
> the device.  Clearing the policy needs the Get/Set Event Interrupt Policy helpers moved from
> cxl_pci into the core; I plan that as its own patch for v3 rather than inside this one.

## 8. Undisclosed RAW mailbox blocking of DCD response opcodes (Low)

_Verdict: REAL, documentation only.  The code change is intentional (standing decision d) and is_

> Fair: the reason is in the changelog below the fold and in the cover letter but not in the
> commit message or in the rationale comment above the array.  v3 adds both: a raw Release DC
> hands DPA back under a live mapping and a raw Add DC Response accepts an offer the host never
> tracked, the same class of host/device desynchronisation Set Partition Info is blocked for.

## 9. handle_dcd_chain_event() retains staged extents after ENOMEM discard (Low)

_Verdict: NIT.  True and harmless; freeing early is safe and tiny._

> True, the nodes staged before the failure are only freed at the closing record; nothing looks
> at them once discard is set, so freeing them at that point is safe.  It is a few lines, I will
> fold it in.


# Sashiko v2 findings, patch 05 ("cxl/extent: Handle DC Add Capacity events"): triage

## 1. dc_extent_build() underflows hpa_range with Normalized Addressing

_Verdict: REAL.  This is r21f "Decisions needed" item 1 (CXL #7 + #11, P05/P06), where the_

> You're right, and this is the one I had not reasoned through.  On an auto-assembled DC
> region with the PRM translation, cxled->cxld.hpa_range keeps the decoder's normalized base
> (cxl_region_attach() returns before the assignment from p->res for auto regions), while
> cxlr_dax->hpa_range is the translated SPA from cxl_prm_setup_root(), so the subtraction in
> dc_extent_build() mixes the two spaces and wraps.  Nothing in the test setups has the PRM
> handler, so it never showed.  v3 will stop deriving the offset from the decoder HPA at all:
> a DC region is 1-way, so the region-relative offset is just the extent's offset into the
> decoder's DPA range, and the alignment check in cxl_validate_extent() will use the region's
> start plus that offset.  I'll make the two locals u64 while there.

## 2. cxl_dax_region_release_groups() invalidates mutable params.res

_Verdict: REAL, low severity.  The tool's interleaving is possible in the code as it_

> Agreed that the lookup through params.res is the wrong indirection here: once the detach
> has dropped the write lock, a concurrent size=0 can free the resource before
> cxl_dax_region_release_groups() takes the lock, and the invalidation is then silently
> skipped (or, after a size=N, aimed at the new range).  The detach already invalidated the
> region in cxl_region_decode_reset() unless the region is locked, so the exposure is the
> locked auto-assembled case with two admin operations racing, but the fix is small: v3
> invalidates cxlr_dax->hpa_range directly, which is fixed for the dax_region's lifetime,
> and reports a skipped invalidation at error level instead of ignoring the return.

## 3. Quadratic extent scan and tag extraction under global locks

_Verdict: NIT / ALREADY-DECIDED.  Repeat of r21f CXL #6 ("quadratic overlap scan: perf_

> The scans are linear per extent, yes.  The locks held for the walk are the chain mutex,
> the memdev device lock and the region/DPA rwsems for read, which the add path needs
> regardless of the data structure, because an add must not race a detach of the decoder
> it resolves through.  Groups and extents per region are small in every configuration we
> have, and 65536 is the seq_num bound, not a size target.  I'd rather not add an interval
> tree for a cost nobody has measured; if a workload shows the event thread stalling on
> this I'll revisit.

## 4. O(N*M) rescans and unbatched Release DC under region write lock

_Verdict: ALREADY-DECIDED (two parts) + NIT (one part)._

> The per-group Release DC at teardown is deliberate: it keeps a refused release
> attributable to one tag in the error message, and the teardown runs once per region, so
> the number of commands is the number of groups the host was holding.  The rescan from the
> list head is the same order of work.  I don't plan to batch or restructure this for v3.
> The call on a RAM dax_region is harmless (it finds no group and returns before it looks
> at the memdev) but pointless; I'll add the early return.

## 5. Redundant wbinvd_on_all_cpus() IPI on DC region teardown

_Verdict: NIT.  The observation is correct; it is a teardown-only cost with no_

> Yes, a DC region teardown invalidates twice: once in the release path before the Release
> DC, and once in cxl_region_decode_reset() as for every region.  The first is what makes
> the release safe when the region is locked (decode_reset() skips it then), the second is
> the existing region code, and the devres action cannot tell which path it is on.  It is a
> one-off cost at teardown, so I'm leaving it.  I'll skip the invalidation when the memdev is
> already gone, since no Release DC follows then.

## 6. Unterminated More=1 chain on mid-chain error in cxl_send_dc_response()

_Verdict: ALREADY-DECIDED (v3).  Repeat of sweep #3 and #12 (P04/P06) and r21f CXL #10_

> Known gap, already on my v3 list: a failure on a later part of a chunked Add response
> leaves the extents the earlier parts accepted assigned to the host with nothing tracking
> them, and today they are only dropped.  In v3 the host will release them (a Release DC
> built from the parts that did reach the device) before the groups are discarded, and
> report the failure at error level with the number of extents involved.  What the device
> expects of the response chain itself after a failed part is the same open question as
> the payload-interleaving one from patch 04, and I'd like the list's reading on it.

## 7. Async probe races cxl_dax_region_release_groups() on teardown

_Verdict: DISAGREE.  The window the tool describes exists; the harm it attributes to it_

> The async probe can indeed land between device_release_driver() and device_unregister();
> I looked at what it can do there.  A probe that runs in that window has never bound (a
> bound driver was unbound synchronously just before, and nothing reschedules a probe), and
> groups exist only after a probe's extent scan has run, so there is no group of this region
> for the teardown to race with.  The scan itself takes cxl_rwsem.region for read, so it is
> serialized against cxl_dax_region_release_groups(), and since the region was unpublished
> first every extent it reads resolves to -ENXIO and is returned to the device rather than
> onlined; the only DAX device it creates is the empty seed.  device_unregister() then waits
> for the probe under the device lock and unbinds it.  No DAX device can be built over a
> group being released, so I'm leaving this as is.


# Sashiko v2 findings, patch 10 "cxl/extent: Handle DC Release Capacity events": triage

## 1. cxl_rm_pending() batches untracked extents with torn-down groups  [Medium]

_Verdict: ALREADY-DECIDED (A66).  This is Alison's v1 question verbatim ("Should the owned_

> This is the same point Alison raised on v1 (the thread on patch 11 there).  v2 keeps one
> command per chain: the payload is now allocated before any group is torn down, so the only
> failure left after the host has let go is the device refusing the command, and that is
> reported at error level with the count instead of the generic event failure; recovery is
> described under "Recovering Extents" in cxl-driver.rst (the FM's next release of the range
> is acknowledged, or the next dax_region bind reads the extent list).  Splitting the
> untracked acknowledgements into a command of their own would isolate the one entry type the
> host cannot vouch for at the cost of one extra command; I can do that in v3 if people prefer
> it over the single command.

## 2. cxl_resolve_extent() rejects coalesced multi-extent release records  [Medium]

_Verdict: DESIGN, against the documented rule; the premise (a device may coalesce two_

> The straddle rule is deliberate and documented in cxl-driver.rst ("Releasing Extents"): a
> record is matched against the extent the host holds that contains it, because the host cannot
> split an extent, and a record that overlaps held capacity without matching one extent is held
> for retry.  The case that worries me is a device releasing two extents it offered separately
> as one merged range.  I don't read 9.13.3 as allowing the device to merge extents the host
> accepted individually, but if someone can point me at text that does, relaxing
> cxl_resolve_extent() to accept a record covered by whole same-tag extents is a few lines and
> I'll do it in v3.

## 3. signed int overflow and O(M^2) double-pass scan in count_release_acks()  [Medium]

_Verdict: REAL for the overflow (narrow preconditions, real consequence, trivial fix).  The_

> Right: the count is an upper bound and a chain that names all members of one group counts
> the group once per record, so a 46k-record chain naming a 46k-extent group overflows the int
> and the clamp then turns it into one extent per command.  Not a chain a fabric manager would
> send, but the device controls it, so v3 resolves each record once, into the groups array,
> before the payload is allocated, and sizes the response from the distinct groups' nr_extents
> plus the untracked entries, in a size_t.  The payload cap already bounds the allocation to the
> mailbox size, so the over-allocation below the overflow is only wasted bytes.

## 4. cxl_rm_pending() uses contiguous kcalloc() for unbounded groups array  [Medium]

_Verdict: NIT (apply).  Same disposition as r21f DAX #1/#9 ("high-order kmalloc_array() for_

> Agreed, it should be kvcalloc()/kvfree like the response buffer next to it; the array is sized
> by the chain, which the device controls.  Changed for v3.  A failed allocation already returns
> before any group is touched, so the chain is dropped and the device may retry.

## 5. over-broad flush and redundant wbinvd in invalidate_group_regions()  [Medium]

_Verdict: ALREADY-DECIDED / DESIGN.  Cache-invalidation policy is A64 (open-items.md B.7,_

> The once-per-region invalidation is what v2 settled on (v1 flushed once per group, before the
> dax layer had agreed to the release): the groups are resolved first, the dax layer is asked,
> then each region named by the chain is invalidated once.  cxl_region_invalidate_memregion() is
> the helper the region teardown uses as well, and on x86 the range is ignored anyway, so a
> chain naming groups in N regions costs N wbinvd there; N is bounded by the memdev's DC
> partitions and is normally 1.  A range-narrowed variant for range-based cache maintenance
> hardware would be a separate change to the region core; I'd rather do it when a platform
> needs it than in this series.

## 6. CONFIG_CXL_REGION=n cxl_resolve_extent() stub accepts malformed extents  [Low]

_Verdict: NIT.  Harmless; optionally mirror the two-line check for symmetry._

> With CONFIG_CXL_REGION=n the host never accepts dynamic capacity (the add stub refuses every
> extent), so every release record overlaps nothing the host holds and is acknowledged as the
> documentation describes; a malformed one is refused by the device and logged.  Nothing is held
> on the host side in that configuration.  I can make the stub refuse zero-length and wrapped
> records too so the two builds log the same thing; it is two lines, I'll fold it into v3.

## 7. cxl_rm_pending() logs underflowed range with %pra on invalid extent  [Low]

_Verdict: NIT (apply).  Cosmetic: the warning for a malformed record prints a wrapped range._

> True, a zero-length record lands in the same "holding for retry" branch as a straddling one
> and the computed end wraps.  v3 prints the raw start and length there, as cxl_validate_extent()
> does on the add side.


# Sashiko v2 findings, patch 11 ("cxl/region: Read existing extents on cxl_dax region probe"): triage

## 1. `__cxl_process_extent_list()` misses `cxlr->cxlr_dax` check on unpublish  [Medium]

_Verdict: DISAGREE on the consequence; the interleaving the tool draws is possible._

> The interleaving is possible, but it ends where the normal order ends.  Had the scan won, the
> groups would have onlined and the unbind right behind it would have returned them all with a
> Release DC (the devres action in cxl_dax_region_probe()); losing the race just returns them from
> cxl_build_tag_group()'s recovered path instead.  Nothing is mapped yet in either case, so there
> is no cached line to invalidate, and extents_scanned being true for that instant is harmless:
> cxl_validate_extent() refuses every add on the NULL cxlr->cxlr_dax before it reads the flag,
> and remove resets it.  I'd rather not add a second ownership test for a path whose outcome is
> already the teardown's.

## 2. `cxl_read_extent_list()` skips length validation before `range_overlaps()`  [Medium]

_Verdict: NIT (hardening).  The arithmetic observation is right; the consequence claimed is_

> Right that a zero length at DPA 0 computes [0, U64_MAX] and lands in the recovered list.  It
> cannot release capacity another region holds, though: cxl_build_tag_group() checks
> cxl_tag_online() before any extent is validated, and a group whose tag is online anywhere on
> the host is dropped, not released.  What is left is a group nobody here holds with a member the
> validator refuses, which is released whole by design, and a device will refuse the zero-length
> entry in that command anyway.  I'll add the same zero-length/wrap guard the validator and the
> release path already have to the list read in v3, so a bogus entry is logged and skipped
> rather than pulling a tag group along.

## 3. `cxl_read_extent_list()` lacks `nr_returned` bound and u32 overflow check  [Medium]

_Verdict: ALREADY-DECIDED / NIT.  Repeat of sweep #19 ("no host-side cap on_

> The loop cannot spin: every response stages nr_returned list nodes, so the allocation fails
> long before a u32 counter could wrap, and a device that returns more than it announced simply
> ends the read with the extra entries going through the same validation.  I agree the bound is
> cheap; I'll add the remaining-count check together with the total_extent_count cap in the v3
> hardening of the list read.

## 4. `cxl_build_tag_group()` may release live extents on non-conflict errors  [Medium]

_Verdict: DESIGN, with an optional hardening.  The tool reads the code order correctly; the_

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

_Verdict: ALREADY-DECIDED (r21f CXL #18 "outside-list rescan per recovered extent: perf nit")._

> It is quadratic in the size of one device's extent list, and that list is bounded by the
> device's own max extents, so I've left it linear-per-tag rather than hashing.  Untagged extents
> outside the decoder could be skipped at staging; I'll do that if the read is reworked for the
> total-count cap, otherwise it stays as is.

## 6. quadratic bulk extent recovery under global CXL locks  [Medium]

_Verdict: ALREADY-DECIDED (r21f: quadratic-scan findings "idc, no change"; sweep #10/#6 perf_

> The scans are over the host's list of tag groups, not of extents, and the add path does the
> same work per chain under the same locks, so the recovery pass is the event path run once over
> the device's list.  Group counts are small in practice; I don't plan to index them for v3.

## 7. global CXL rwsems held across mailbox I/O and `device_add()`  [Medium]

_Verdict: ALREADY-DECIDED (r17 #10, r19 CXL #22 "only writers wait", r21f CXL 8 "repeat,_

> The scan holds the same locks the Add event path holds for every chain, in the same order, and
> the extent device has no bus, so device_add() takes nothing back.  A writer, say another
> region's cxl_dax_region_alloc(), waits for the scan, bounded by the mailbox timeout times the
> retry count; that is latency during a region bind, not a deadlock or an unbounded hold, and
> cxl_trigger_poison_list() already holds the region lock across its list read.  I'm keeping it.

## 8. missing cache invalidation before Release DC on recovered extents  [Medium]

_Verdict: ALREADY-DECIDED (r21f CXL #16: "the host never mapped them in this boot; nothing to_

> A recovered group is released from cxl_build_tag_group() before it has any device, or from
> cxl_online_group() when onlining failed and the unwind removed what it had registered.  Either
> way the group was never online, so no dax device was ever built over it and its HPA was never
> mapped in this boot; there is no cached line to invalidate.  Capacity another region holds
> under the same tag is online and is dropped, not released.  The invalidation stays where
> mapped capacity is returned, in the teardown and release paths.

## 9. dax/cxl: probe recovers extents before `devm_create_dev_dax()`  [Medium]

_Verdict: ALREADY-DECIDED / DESIGN (r21f CXL #19: "a dax_region that cannot host devices_

> In this half the recovered groups are not handed to anything the seed device provides; they are
> the extent devices under the cxl_dax_region, and the DAX half attaches them to the dax_region,
> which exists before either step.  If the seed cannot be created the region cannot host dax
> devices at all, and a dax_region that cannot host devices returns what it recovered: the FM
> sees the capacity back and the next bind reads the list again.  That is the deliberate devres
> order, so I'm leaving it.

## 10. `cxl_build_tag_group()` skips release on intra-group extent overlap  [Low]

_Verdict: ALREADY-DECIDED (r21f CXL #15 "self-overlapping recovered group dropped without_

> Correct that the host holds none of a group refused for overlapping itself.  A list that
> overlaps itself is the device listing the same DPA twice, though, and a Release DC for that
> range frees whichever copy the device counts as live, so the group is dropped with an error and
> left to the fabric manager instead of the host guessing.  That is the same rule as for a tag or
> range the host already holds.


# Sashiko v2 findings on patches 13 and 15, read against the posted tip


### Patch 13

## P13-1  Exact extent matching in cxl_unlisted_group() panics on coalesced extents  [Medium]

_Verdict: DESIGN (spec question, unverified).  The tag half: DISAGREE on reachability, NIT as a check._

> The matcher compares each extent the host holds against the list by start and length, so a
> device that re-reported accepted extents merged or split would indeed make the host treat them
> as gone.  I have been reading the extent list as the extents the device accepted from the host,
> which is how the Release path works too (a record for part of an extent names the whole of it,
> since the host cannot split one), and what the mock returns.  Which section lets a device report
> accepted extents coalesced?  If it does, the check has to become coverage by same-tag entries
> rather than equality, and I will change it.  The tag comparison is cheap and I can add it, though
> a listed entry over DPA the host holds under another tag needs the device to have accepted an
> extent the host never answered.

## P13-2  O(N * M) scan without cond_resched() in cxl_unlisted_group() under locks  [Medium]

_Verdict: ALREADY-DECIDED (sashiko-triage-r21f.md, "Everything else", CXL 20: "perf nit"; the_

> The scan is in-memory and runs once per log overflow, which is a rare event; at tens of
> thousands of extents on both sides it is on the order of 10^8 comparisons, far from a watchdog.
> The region lock is held for read, so only region configuration changes wait on it.  I would
> rather keep the simple matcher than index the list for a path this rare.

## P13-3  cxl_dc_resync() silently skips forced-release check on extent read error  [Medium]

_Verdict: ALREADY-DECIDED (sashiko-sweep.md row #23 "VALID: keep a resync-pending flag / retry";_

> Right: after ten back-to-back reads that fail on a generation change, or on any other error, the
> resync is logged and dropped, and nothing re-runs it since the records were already cleared.  That
> is on my list for v3: keep the resync pending when the read fails and run it again from the next
> DCD interrupt (and with a delay between retries rather than ten immediate ones).

## P13-4  Deferred chain abort in cxl_dc_resync() corrupts DCD event chains  [Medium]

_Verdict: ALREADY-DECIDED (sashiko-triage-r19.md CXL #19 "VALID, design refinement", header:_

> The abort runs after the drain by design: the host cannot tell a live head from one the overflow
> truncated, so it drops whatever chain is open once the log has been read, at the cost of one
> refused offer the FM re-issues.  You are right that the window is the rest of that same drain: a
> same-type record logged after the clear is staged onto the truncated head, and if the chain closes
> in the same drain a prefix of a tag group can be built.  Moving the abort to the payload that
> carries the overflow flag, still under the log lock, closes that; I will look at doing that in v3
> together with the lock question below.  The trailing records of an aborted chain do open a new
> chain, but the device refuses the response for an offer it has already reclaimed and the host
> drops the groups before onlining anything, so nothing partial comes online from that path.

## P13-5  log_lock dropped before cxl_dc_resync() races with DCD event handlers  [Medium]

_Verdict: ALREADY-DECIDED (sashiko-triage-r19.md CXL #20 "VALID, the first scenario is fixed by_

> Yes, the resync runs after the log lock is dropped, and another event thread or the probe-time
> drain can open a chain in between, which the resync then drops; the device refuses the response
> for the rest of that chain and the host keeps nothing from it, so the cost is a refused offer.
> Running the abort under the log lock, at the overflow payload, keeps the lock order the record
> handler already uses; I will look at it for v3 together with the previous point.

## P13-6  Unbounded extent count and u32 overflow in cxl_read_extent_list()  [Low]

_Verdict: ALREADY-DECIDED (sashiko-sweep.md row #19 "no host-side cap on total_extent_count from_

> Agreed that the total the device reports is taken on trust, with only the per-chunk size and a
> no-progress check.  I will bound it in v3: refuse a total above the device's own
> num_extents_supported from Get DC Config, and refuse a chunk that returns more than the remaining
> count, which also removes the u32 wrap.

## P13-7  Global region lock held across retry loop in cxl_dc_resync()  [Low]

_Verdict: ALREADY-DECIDED (sashiko-triage-r19.md CXL #22 "VALID nit"; not applied).  NIT._

> The lock is taken for read, so only region configuration changes wait, and only while a resync
> hits a generation change ten times in a row.  I can move the guards inside the retry loop for
> symmetry with the region-probe reader, but it does not change what any path can observe.


### Patch 15

## P15-1  cxl_memdev_update_perf() creates ram/pmem sysfs on Type 2 memdevs  [Medium]

_Verdict: DISAGREE as a regression of this patch (pre-existing upstream behaviour); the group this_

> cxl_memdev_update_perf() is already called unconditionally at the end of
> cxl_endpoint_parse_cdat() in the base tree, so a Type 2 memdev with a CDAT gets ram/ and pmem/
> through the update path today; this patch adds the same call on the perf-calculation-failure
> return and in the DSMAS-missing path, which bails out for anything but a Type 3 device.  The new
> group is guarded: cxl_dynamic_ram_1_visible() returns SYSFS_GROUP_INVISIBLE when there is no
> memdev state, so dynamic_ram_1/ does not appear on a Type 2 device.  A Type 3 check inside
> cxl_memdev_update_perf() for ram/ and pmem/ would be a separate fix to the existing code; I can
> send it apart from this series.

## P15-2  Probe order leaves active DC regions after cxl_event_config() disables DCD  [Medium]

_Verdict: REAL, narrow.  Not reachable on real hardware within this half (DCD is forced off at_

> That is a real gap.  The memdev is registered before the event configuration, and with cxl_mem
> already loaded its probe runs inside that registration, so a firmware-committed decoder in the DC
> partition can assemble a region while DCD is still on; when the event setup then turns DCD off,
> only the sysfs group follows, and the region, its dax region and anything the existing-extent scan
> recovered stay, with no DCD log being drained behind them.  For v3 I will take the two decisions
> that need no memdev (no interrupt vectors, interrupt policy too short) before the memdev is
> registered, and make the existing-extent scan refuse to online capacity when DCD is off, so a
> region left behind by one of the remaining late failures holds nothing.  Within this half DCD is
> still forced off for real devices, so the window opens with the enable patch; I will note it there
> too.

## P15-3  Concurrent sysfs_update_group() race via cxl_memdev_update_perf()  [Medium]

_Verdict: ALREADY-DECIDED (sashiko-triage-r21f.md "Small items", CXL #24: the pci.c comment was_

> The comment says what the lock serializes: the refresh here against the one the endpoint probe
> makes under cxl_mem_probe(), which holds the memdev lock through the driver core.  A manual
> unbind/bind of the endpoint port is not under that lock, and I know an admin doing that inside the
> event-configuration window of the cxl_pci probe could interleave the two updates.  The endpoint
> probe cannot take the memdev lock itself since it already holds it on the cxl_mem_probe() path, so
> I am leaving that admin-racing-a-probe case as it is.

## P15-4  Data race on mds->dcd_supported in cxl_dynamic_ram_1_visible()  [Low]

_Verdict: ALREADY-DECIDED (sashiko-triage-r19.md CXL #8: "unannotated read of mds->dcd_supported_

> The read is unannotated, yes.  The half-populated directory you describe is transient: the refresh
> cxl_pci_probe() makes after the disable, under the memdev lock, sees the group invisible and
> removes it.  I can wrap the two helpers in READ_ONCE()/WRITE_ONCE() so KCSAN does not flag the
> benign race; it changes nothing observable.


# Sashiko v2 findings on the cxl_test mock (patches 19 and 20): triage


### Patch 19: tools/testing/cxl: Make event logs dynamic

## P19 #1 (Medium) off-by-one event log capacity and extra FAIL event alter test output

_Verdict: DISAGREE on the consequence; the capacity observation is D22 (NIT, already decided)._

> The depth is 15 usable slots, yes (index 0 is unused and one slot is the full/empty
> sentinel); the name overstates it by one and I can add a comment.  The event test does not
> check record types or the overflow count, though: test/cxl-events.sh counts trace lines per log
> and the single cxl_overflow line, and those are 3/16/2/1 with either the old 17 insertions or
> the new 18, since the FAIL log delivers 15 records plus the overflow line both ways.  So the
> output the test expects is preserved.

## P19 #2 (Medium) OOB log->events[] access and invalid free in mock_clear_event()

_Verdict: ALREADY-DECIDED (sashiko-sweep.md D23/D25; applied r5, dropped r11 on Anisa's call,_

> Agreed on the mechanics; it takes a raw Clear Event Records ioctl with handles the device
> never returned.  I dropped the mock's input validation on purpose in an earlier round: the
> mock models a device the kernel talks to correctly, and the checks were only ever guarding
> against the kernel under test being wrong, which the tests themselves cover.  I'd rather keep
> it that way than grow the mock a second validation layer.

## P19 #3 (Medium) LIFO devres teardown causes UAF on runtime events in mock_get_event()

_Verdict: REAL (low priority).  The lifetime claim is correct; the only reader that can_

> You're right about the order: records queued from sysfs after probe are devres nodes younger
> than the memdev's, so they are freed before cxl_memdev_unregister() closes the ioctl path,
> and a raw Get Event Records racing an unbind could read them (the sysfs side can't: the
> attributes are removed before devres runs, and the mock drains synchronously).  I moved the
> extent bookkeeping off devm for the same reason in an earlier round and should have done
> the event records too.  v3 allocates them with kmemdup()/kfree() and frees what is left in
> the logs from an action registered before the classdev.

## P19 #4 (Low) undrained events and ev_status on OOM in cxl_mock_event_trigger()

_Verdict: NIT._

> That path only runs if a small GFP_KERNEL allocation fails inside the test module; the
> leftovers are delivered by the next trigger and a status bit for an empty log just reads
> zero records.  I'll leave it.

## P19 #5 (Low) TOCTOU race in mock_clear_event() drops unreported nr_overflow

_Verdict: NIT (needs a concurrent writer; the suite is sequential)._

> Only with two writers to the mock's sysfs at once; each store drains the log synchronously
> before it returns, and the tests are sequential.  Not something I want to model in the mock.


### Patch 20: tools/testing/cxl: Add DC Regions to mock mem data

## P20 #1 (Medium) dc_response_out_of_order() rejects sorted shared tag groups

_Verdict: REAL (latent).  The mock would refuse a response the host legitimately sends for a_

> Correct.  The host orders a shareable group by shared_extn_seq before answering and checks
> 0..n-1 on the sorted list, so a device that offered seq 1 before seq 0 gets a response in seq
> order, and the mock's per-tag offer-order check would refuse it and leave the two sides
> disagreeing.  The current tests inject shareable extents in seq order, which is why they
> pass.  In v3 the mock compares shared_extn_seq for extents on the shareable partition and
> offer order only for non-shareable groups, matching what the host does.

## P20 #2 (Medium) mock_add_dc_response() mutates state without rollback on error

_Verdict: ALREADY-DECIDED (sashiko-sweep.md D36: NIT/robustness; r21f CXL #30-#39 "partial_

> The Add side commits entry by entry, yes.  Today the only way to fail at entry i > 0 is for
> the host to name something the device never offered, which the host's own checks rule out,
> so I left it as is when I made Release validate first.  If the seq-order fix in v3 touches
> the function I'll make it check the whole list before accepting any of it, the same shape as
> mock_dc_release().

## P20 #3 (Medium) static UUID in pre_ext_info[] collides across mock regions

_Verdict: DESIGN (fixture: one non-shareable memdev hosts a region at a time)._

> That is how the fixture is set up: one non-shareable memdev hosts a region at a time, the
> shareable one has no pre-injected extents, and the test suite claims the tagged pre-extent
> by a fixed UUID.  Two regions on two non-shareable mock memdevs would indeed make the second
> recovery hit the host-wide tag rule and the tagged pre-extent would stay with that device.
> No test does that; if one is added, the pre-injected tag gets a per-device suffix along with
> the constant in the ndctl test.

## P20 #4 (Medium) missing cmd->size_in and extent_list_size checks in DC mbox handlers

_Verdict: ALREADY-DECIDED (sashiko-sweep.md D34 input half: applied r5, dropped r11 on_

> Same answer as for the event-log handler: these need a raw command with a short payload, and
> I took the mock's input checks back out in an earlier round because the mock stands in for a
> device the kernel talks to correctly.  The output side is bounded by size_out, which is the
> half that protects the kernel's buffer.

## P20 #5 (Medium) post-probe devm_kmemdup() in log_dc_event() causes teardown UAF

_Verdict: REAL (low), the same defect as P19 #3 (`log_dc_event()`'s `devm_kmemdup()` at_

> Same root cause as your note on patch 19; v3 takes the event records off devm in both
> places and frees what is left in the logs from an action registered before the classdev.

## P20 #6 (Medium) TOCTOU and lock-splitting races in DC extent injection and clear

_Verdict: ALREADY-DECIDED (sashiko-triage-r19.md CXL #38 and #40: test nits, "the ndctl_

> Yes, the knobs are not safe against each other: two injects racing can have the first
> response wipe the second offer.  They are test knobs driven one at a time by a shell script
> that waits for each store to return, and I'd rather not put a long-held lock across the fake
> interrupt to make concurrent shell writers work.  Documented limitation of the mock.

## P20 #7 (Low) unused shared field and duplicate dc_inject_shared_extent

_Verdict: ALREADY-DECIDED (sashiko-sweep.md D27 NIT; r19 CXL #41 = D27; r21f "write-only_

> The field is dead, agreed; what makes an inject "shared" is the partition flag the mock CDAT
> parser sets on the memdev with the shareable serial, not the attribute.  The attribute stays
> because the test suite writes it, and I'll drop the unused field.

## P20 #8 (Low) dc_accept_extent() returns -ENOMEM for missing extents

_Verdict: ALREADY-DECIDED (sashiko-sweep.md D28 NIT; r21f CXL #28 "mock error code nit")._

> -EINVAL is the right code; I'll change it while I'm in that function.

## P20 #9 (Low) __dc_del_extent_store() deletes extents before tag validation

_Verdict: NIT (malformed test input only)._

> Only a malformed UUID in the forced-release knob reaches that; the ordinary release path
> changes nothing before the record is built.  Cheap enough to parse the tag first, I'll do that
> in v3.

## P20 #10 (Low) zero-length deletes erase containing extents in mock mem

_Verdict: NIT (the suite's zero-length test is unaffected; a forced zero-length delete is_

> True for the half-open test with length 0.  The zero-length release test only uses the
> non-forced knob, which at that point has nothing to match, so the test still means what it
> says.  I'll add an early return for a zero length to both helpers.

## P20 #11 (Low) format specifier mismatch for ARRAY_SIZE() in inject_prev_extents()

_Verdict: ALREADY-DECIDED (sashiko-sweep.md D32 NIT).  :820-821 prints `ARRAY_SIZE()` with_

> %zu, will fix.

## P20 #12 (Low) unchecked u64 start + length overflow in DC extent overlap checks

_Verdict: NIT._

> A wrapping range never gets as far as the mock's accept path: the host refuses it on
> validation and the response clears the offer.  I'll leave the mock's arithmetic alone.

## P20 #13 (Low) cxl_mock_mem_probe() enables DCD on CXL 1.1 cxl_rcd devices

_Verdict: DESIGN._

> The mock turns DCD on for every memdev it creates, deliberately, since the production path
> keeps it off until the DAX half lands; the RCD mocks get a partition too but no test selects
> them (their platform ids are above the cxl_mem ones, so the id-0 fixture is unaffected).  A
> real 1.1 device would not list the DC commands in its CEL.  I can gate it on cxlds->rcd if
> people prefer the mock to be strict about that.

## P20 #14 (Low) broken error handling in mark_extent_sent() and __dc_inject_extent_store()

_Verdict: ALREADY-DECIDED (sashiko-triage-r19.md CXL #38: test nit, "two concurrent injects_

> Both branches need either two concurrent writers or a failed small allocation; the tag is
> already parsed by the time mark_extent_sent() runs, so that cannot fail late.  A stuck offer
> is cleared by the next response.  I'll have mark_extent_sent() return an error so the store
> fails instead of logging an event for nothing, but it won't change a test.

## P20 #15 (Low) dc_lose_extent_store() mutates state before fallible log_dc_event()

_Verdict: NIT.  :2898-2926: the erase, generation bump and `nr_overflow++` precede_

> Only if the record allocation fails; the next record would carry the overflow flag anyway.
> Leaving it.

## P20 #16 (Low) race in dc_lose_extent_store() can drop overflow flag before resync

_Verdict: NIT (same race as P19 #5, seen from the other side).  Sequentially the flow is_

> Needs a concurrent drain of the DC log between the two statements, which only another
> simultaneous knob write can start; the tests are sequential and the overflow tests see the
> flag with the record.  Same answer as for the event-log race.

## P20 #17 (Low) mock_get_dc_config() omits tail and mischecks size_out

_Verdict: NIT._

> The driver never reads the tail (cxl_get_dc_config() checks only the header plus the
> returned descriptors), so the short payload changes nothing for it, and the size check can
> only refuse a raw caller with a buffer smaller than one descriptor.  I can append a zeroed
> tail so the mock matches Table 8-346; it's cosmetic.

# Sashiko v2 findings, patch 05 ("cxl/extent: Handle DC Add Capacity events"): triage

Code read at the posted tip (worktree `/tmp/claude-0/s/907188311055/scratchpad/src/linux-review`,
20 commits on v7.4-rc7, HEAD = patch 20 `bc0bf0abbf5`; patch 05 = `99054df45b3`).  Every claim
was judged against the final code at HEAD; where patch 05 alone differs it is said.  Mail:
`lore-v2/sashiko-p05.txt`.  Prior rounds: `dcd-v2-triage/sashiko-triage-r21f.md`,
`sashiko-triage-r19.md`, `sashiko-sweep.md`, `open-items.md`.

| # | Finding (tool's title) | Severity | Verdict |
|---|---|---|---|
| 1 | dc_extent_build() underflows hpa_range with Normalized Addressing | Medium | **REAL** (known: r21f item 1, deferred "until someone asks on the list"; now asked) |
| 2 | cxl_dax_region_release_groups() invalidates mutable params.res | Medium | **REAL**, low severity (narrow admin race; extends r19 CXL #25 code nit) |
| 3 | quadratic extent scan and tag extraction under global locks | Medium | NIT / ALREADY-DECIDED (r21f CXL #6, #9; sweep #10: "idc, no change") |
| 4 | O(N*M) rescans and unbatched Release DC under region write lock | Medium | ALREADY-DECIDED (r21f CXL #8 = r17 #10, declined; sweep #10) + NIT (non-DC early return) |
| 5 | redundant wbinvd_on_all_cpus() IPI on DC region teardown | Medium | NIT (true, teardown-only, no consequence) |
| 6 | unterminated More=1 chain on mid-chain error in cxl_send_dc_response() | Medium | ALREADY-DECIDED (sweep #3/#12, r21f CXL #10: v3, "needs an undo release") |
| 7 | async probe races cxl_dax_region_release_groups() on teardown | Medium | DISAGREE (the window exists, the claimed harm cannot happen) |

---

## 1. dc_extent_build() underflows hpa_range with Normalized Addressing

**Verdict: REAL.**  This is r21f "Decisions needed" item 1 (CXL #7 + #11, P05/P06), where the
decision was "deferred ... leave it until someone asks for it on the list".  It has now been
raised on the list (patch 05 and patch 06 mails), so the deferral condition is met.  The
tool's description of the arithmetic is accurate.

**Can a DC region carry CXL_REGION_F_NORMALIZED_ADDRESSING?**  Yes, when auto-assembled on a
platform with the PRM DPA->SPA translation:

- The flag is set only through `cxl_region_setup_flags()` (region.c:1178-1179) from
  `CXL_DECODER_F_NORMALIZED_ADDRESSING` on the endpoint decoder, which only
  `cxl_prm_setup_root()` (atl.c:175-176) sets, reached from `cxl_add_to_region()` ->
  `get_cxl_root_decoder()` -> `cxl_root_setup_translation()` (region.c:3680-3700).
- `cxl_add_to_region()` is the auto-assembly path (port.c:56, `discover_region()`), and this
  series lets it build a DC region: `construct_region()` accepts
  `CXL_PARTMODE_DYNAMIC_RAM` with `cxled_dcd_enabled()` and `interleave_ways == 1`
  (region.c:3873-3883); `cxl_region_probe()` then adds the dax_region for it (region.c:4340-4355).
- Normalization applies when the HDM decoder is programmed passthrough, i.e. its base equals
  the decoder's DPA start (atl.c:77 `if (hpa_range.start != cxled->dpa_res->start) return 0;`).
  The PRM call translates the range to SPA (atl.c:100-101, 256 MiB-aligned at :116-117);
  for a DC region `ways` must come out as 1 (atl.c:129 vs region.c:3878-3882), so the SPA range
  has exactly the decoder's length.  `ctx->hpa_range` becomes the SPA range (atl.c:178).

**What the two address spaces are at HEAD:**

- Region/SPA side: `__construct_region()` stores `ctx->hpa_range` as `cxlr->hpa_range` and
  `p->res` (region.c:3800-3806); `cxl_dax_region_alloc()` copies `p->res` into
  `cxlr_dax->hpa_range` (region_dax.c:70-71).  SPA.
- Decoder side: for an auto region `cxl_region_attach()` returns inside the
  `CXL_REGION_F_AUTO` block (region.c:2165-2208) before the assignment at :2231-2234 that
  would set `cxled->cxld.hpa_range` from `p->res` (that assignment is reached only by
  user-created regions).  The decoder keeps the value read from the HDM registers
  (hdm.c:1075-1078), which under normalization equals its DPA range.  Normalized/DPA.

**What the series computes:**

- `cxl_validate_extent()` extent.c:303:
  `hpa = cxled->cxld.hpa_range.start + (start_dpa - cxled->dpa_res->start);` (alignment check).
- `dc_extent_build()` extent.c:423-424, 432:
  `hpa = cxled->cxld.hpa_range.start + dpa_offset; ... hpa_range.start = hpa - cxlr_dax->hpa_range.start;`

Under normalization `hpa` is a normalized address (numerically the DPA) and
`cxlr_dax->hpa_range.start` is an SPA, so the subtraction mixes the two spaces: the result is
off by the normalization delta, and wraps toward ULLONG_MAX whenever SPA base > DPA base (the
common case).  `dc_extent->hpa_range` feeds the sysfs `offset` (extent.c:15), the group
`size` (:504) and, in the DAX half, the placement of the dax resources, so every consumer is
wrong on such a platform.  The base tree's own helper refuses this mode
(`cxl_dpa_to_hpa()` region.c:3481 returns ULLONG_MAX under the flag); the series does not use
it here and has no equivalent check.  Without the PRM translation (`cxl_test`, QEMU, every
non-normalized platform) both bases are the same SPA and the arithmetic is right, which is why
no test sees it.

The secondary point (`resource_size_t` locals): `CXL_BUS` has no 64BIT dependency
(drivers/cxl/Kconfig:4 `depends on PCI`), so a 32-bit build without
`CONFIG_PHYS_ADDR_T_64BIT` would truncate at extent.c:423-424 while
`cxl_validate_extent()` already uses `u64 hpa` (:269).  Cosmetic in practice (the base tree's
`dpa_res` is a `struct resource` anyway); fold into the fix.

**Fix sketch (positions 5 and 7; `dc_extent_build()` and `cxl_validate_extent()`):**
A DC region is 1-way (region.c:3878-3882, 2096+) and its endpoint decoder maps its DPA range
contiguously onto the region, so the region-relative offset of an extent is simply
`ext_range->start - cxled->dpa_res->start`.  In `dc_extent_build()` set
`hpa_range.start = dpa_offset` (u64) and drop the decoder-HPA sum; in `cxl_validate_extent()`
compute the alignment check on `cxlr->params.res->start + dpa_offset` (or
`cxlr->cxlr_dax->hpa_range.start + dpa_offset`), both the region's SPA, instead of
`cxled->cxld.hpa_range.start`.  Alternatively refuse `CXL_REGION_F_NORMALIZED_ADDRESSING`
regions in `cxl_validate_extent()`, but the offset form is correct in both modes and smaller.
Update the kernel-doc of `cxl_dc_extent.hpa_range` (cxl.h:336-337) if the wording changes.

**Draft reply:**

> You're right, and this is the one I had not reasoned through.  On an auto-assembled DC
> region with the PRM translation, cxled->cxld.hpa_range keeps the decoder's normalized base
> (cxl_region_attach() returns before the assignment from p->res for auto regions), while
> cxlr_dax->hpa_range is the translated SPA from cxl_prm_setup_root(), so the subtraction in
> dc_extent_build() mixes the two spaces and wraps.  Nothing in the test setups has the PRM
> handler, so it never showed.  v3 will stop deriving the offset from the decoder HPA at all:
> a DC region is 1-way, so the region-relative offset is just the extent's offset into the
> decoder's DPA range, and the alignment check in cxl_validate_extent() will use the region's
> start plus that offset.  I'll make the two locals u64 while there.

---

## 2. cxl_dax_region_release_groups() invalidates mutable params.res

**Verdict: REAL, low severity.**  The tool's interleaving is possible in the code as it
stands; the exposure is narrow.  The "return value is ignored, silent for a NULL res" half was
already noted as a code nit in r19 (CXL #25, "raise the dev_dbg", not in the approved batch);
the size_store() race is new.

**Evidence:**

- `cxl_dax_region_release_groups()` takes `cxl_rwsem.region` for write itself (extent.c:713)
  and calls `cxl_region_invalidate_memregion(cxlr_dax->cxlr)` at :722, ignoring the return.
  That function reads `cxlr->params.res` and returns -ENXIO silently when it is NULL
  (region.c:240-241), otherwise invalidates `params.res` (:242-243).
- Detach path: `cxl_decoder_detach()` runs `__cxl_decoder_detach()` under the write lock
  (region.c:2381-2390), which leaves `p->state = CXL_CONFIG_INTERLEAVE_ACTIVE` (:2351), then
  drops the lock and calls `device_release_driver(&detach->dev)` (:2393) -> devres
  `cxlr_dax_unregister()` (region_dax.c:114-124) -> `cxl_dax_region_release_groups()`.
- `size_store(0)` -> `free_hpa()` takes the same write lock (region.c:753) and proceeds when
  `p->state < CXL_CONFIG_ACTIVE` (:734), which INTERLEAVE_ACTIVE is (cxl.h:451-457); it sets
  `p->res = NULL` (:718-721 via `cxl_region_iomem_release()`).  Nothing orders it before or
  after the write lock in release_groups, so in the window between region.c:2390 and
  extent.c:713 it can run first; `size_store(N)` -> `alloc_hpa()` likewise gives `p->res` a new
  range, which release_groups would then invalidate instead of the old one.
- Mitigations already present: in the same detach, `cxl_region_decode_reset()` already
  invalidated the region with `p->res` intact while the decoders were reset (region.c:2331-2332
  -> :261), so the lines at risk are only those dirtied between that point and the dax unbind.
  Exception: `cxl_region_decode_reset()` returns early for `CXL_REGION_F_LOCK` regions
  (region.c:253-254) (auto-assembled locked decoders, including the normalized case), where the
  release_groups call is the only invalidation before the Release DC, and the still-programmed
  decoders keep the HPA pointing at the device.  That is the case where the tool's "stale
  lines written back after the device reassigns the capacity" can actually happen, and it needs
  an admin to write `size=0` concurrently with a decoder detach.
- The commit_store(0) path is not affected: `queue_reset()` puts the region in RESET_PENDING
  before `device_release_driver(&cxlr->dev)` (region.c:437-441), so `free_hpa()` fails -EBUSY.
- Standing decision (e) (dax-first order in the release chain) is untouched: this is the
  teardown path, and the fix changes which range is invalidated, not when.

**Fix sketch (position 5):** invalidate the immutable `cxlr_dax->hpa_range` instead of
`params.res`: either give `cxl_region_invalidate_memregion()` a range-taking sibling in
region.c that keeps the `cpu_cache_has_invalidate_memregion()` / INVALIDATION_TEST logic and
calls `cpu_cache_invalidate_memregion(start, len)`, or have the existing function take a
`struct range *`.  Report a skipped invalidation at error level here (the r19 #25 nit) rather
than ignoring the return.

**Draft reply:**

> Agreed that the lookup through params.res is the wrong indirection here: once the detach
> has dropped the write lock, a concurrent size=0 can free the resource before
> cxl_dax_region_release_groups() takes the lock, and the invalidation is then silently
> skipped (or, after a size=N, aimed at the new range).  The detach already invalidated the
> region in cxl_region_decode_reset() unless the region is locked, so the exposure is the
> locked auto-assembled case with two admin operations racing, but the fix is small: v3
> invalidates cxlr_dax->hpa_range directly, which is fixed for the dax_region's lifetime,
> and reports a skipped invalidation at error level instead of ignoring the return.

---

## 3. Quadratic extent scan and tag extraction under global locks

**Verdict: NIT / ALREADY-DECIDED.**  Repeat of r21f CXL #6 ("quadratic overlap scan: perf
nit, extents per region are few. Decline") and CXL #9 ("host-wide group rescan per group:
perf nit"), sweep #10; r21f's rule for this class: "idc, no change" unless a lock-hold hazard.

**Evidence:**  The walk is as described: `cxlr_dax_classify_extent()` (extent.c:377-411)
walks the group under construction, the chain's earlier groups and the host-wide list, the
last under `cxl_dc_group_lock` (:402); `tag_group_classify_extent()` is linear in the group
(:355-369); `extract_tag_group()` rescans `pending` per distinct non-null tag
(mbox.c:1414-1427).  The locks named are held, but two of the three heavy ones are read
locks: `handle_dcd_chain_event()` holds the memdev device lock (mbox.c:1811) and the chain
mutex (:1812), and takes `cxl_rwsem.region` and `cxl_rwsem.dpa` for *read* (:1850-1851);
`mds->event.log_lock` is held by `cxl_mem_get_records_log()` (:1910).  Read-side holders
block only writers (region create/attach/detach), which is the serialization the add path
needs anyway (an add must not race a detach).  No lock is held across the mailbox I/O for
the Add response that it was not already held across by design.  The 65,536 cap is the
`u16 seq_num` bound (mbox.c:1479-1486), not an expected group size; untagged extents are
single-extent groups by design (:1578-1586).  No concrete hazard beyond the accepted
"events are serialized with region configuration" cost; an interval tree would be a
restructuring with no observed need.

**Draft reply:**

> The scans are linear per extent, yes.  The locks held for the walk are the chain mutex,
> the memdev device lock and the region/DPA rwsems for read, which the add path needs
> regardless of the data structure, because an add must not race a detach of the decoder
> it resolves through.  Groups and extents per region are small in every configuration we
> have, and 65536 is the seq_num bound, not a size target.  I'd rather not add an interval
> tree for a cost nobody has measured; if a workload shows the event thread stalling on
> this I'll revisit.

---

## 4. O(N*M) rescans and unbatched Release DC under region write lock

**Verdict: ALREADY-DECIDED (two parts) + NIT (one part).**

- Rescan from the head per group: sweep #10 ("rescans the host-wide list per group:
  NIT/perf"), r21f CXL #9.  `cxlr_dax_first_group()` (extent.c:111-121) restarts the walk per
  iteration (:727); correct as a cursor-free loop under a mutex, O(groups x host-wide groups)
  once per teardown.
- One Release DC per group under the write lock: r19 CXL #10 ("VALID perf"), carried into
  r21f CXL #8 "release_groups holds cxl_rwsem.region write across mailbox I/O: repeat (r17
  #10), declined".  The code matches: `cxl_send_group_release()` per group (extent.c:725 ->
  mbox.c:1280-1294) under the write lock taken at :713.  The one-command-per-group shape is
  also what cxl-driver.rst documents for teardown ("returns each group with a Release
  Dynamic Capacity command of its own", rst:787-788).  Per-group commands keep a failed
  release attributable to its tag (the error message at mbox.c:1290-1292 names it), which was
  the point of the A66 reporting decision; batching would trade that for fewer commands.
  `device_unregister()` per extent is the device-model design (extents are devices).
- Non-DC regions: verified.  `cxlr_dax_unregister()` calls `cxl_dax_region_release_groups()`
  unconditionally (region_dax.c:122); for a RAM region `cxlr_dax->cxlmd` is NULL
  (region_dax.c:81-86 set it only for DYNAMIC_RAM); the function takes both locks
  (extent.c:712-713), finds no group (no group can point at a RAM cxlr_dax) and returns at
  :715-716 before `cxlmd->cxlds` is read at :717, so no NULL dereference, just two lock
  acquisitions at teardown.  NIT; a one-line `if (!cxlr_dax->cxlmd) return;` at the top (or
  the call guarded by mode in region_dax.c) is cheap and could ride along in v3.

**Draft reply:**

> The per-group Release DC at teardown is deliberate: it keeps a refused release
> attributable to one tag in the error message, and the teardown runs once per region, so
> the number of commands is the number of groups the host was holding.  The rescan from the
> list head is the same order of work.  I don't plan to batch or restructure this for v3.
> The call on a RAM dax_region is harmless (it finds no group and returns before it looks
> at the memdev) but pointless; I'll add the early return.

---

## 5. Redundant wbinvd_on_all_cpus() IPI on DC region teardown

**Verdict: NIT.**  The observation is correct; it is a teardown-only cost with no
correctness consequence, and the two calls belong to two different owners.

**Evidence:**  commit_store(0): `device_release_driver(&cxlr->dev)` (region.c:441) ->
`cxlr_dax_unregister()` -> `cxl_dax_region_release_groups()` -> invalidate #1 (extent.c:722);
then `cxl_region_decode_reset()` (region.c:454) -> invalidate #2 (:261).  Detach path: #1 in
`__cxl_decoder_detach()` (region.c:2332 -> :261), #2 at extent.c:722.  Two broadcasts per
region teardown.  The call in `cxl_region_decode_reset()` is the base tree's and runs for every
region type; the one in release_groups is the only invalidation before the Release DC when
the region is `CXL_REGION_F_LOCK` (decode_reset returns early, region.c:253-254) and is what
makes the Release DC safe irrespective of which path led to the teardown.  Dropping either
needs caller context that the devres action does not have.  `!mds` case: no Release DC is
sent (extent.c:724), so no reassignment follows and the invalidation is unneeded; guarding it
with `if (mds)` is a one-liner either way, harmless as is.

**Draft reply:**

> Yes, a DC region teardown invalidates twice: once in the release path before the Release
> DC, and once in cxl_region_decode_reset() as for every region.  The first is what makes
> the release safe when the region is locked (decode_reset() skips it then), the second is
> the existing region code, and the devres action cannot tell which path it is on.  It is a
> one-off cost at teardown, so I'm leaving it.  I'll skip the invalidation when the memdev is
> already gone, since no Release DC follows then.

---

## 6. Unterminated More=1 chain on mid-chain error in cxl_send_dc_response()

**Verdict: ALREADY-DECIDED (v3).**  Repeat of sweep #3 and #12 (P04/P06) and r21f CXL #10
"later response chunk failure discards accepted chunks: repeat (#3/#12), v3 (needs an undo
release)".  Not one of the cover letter's "Not changed in v2, still open" items (that section
has only the A15 interleaving question, which is standing decision (c)), so it is a known
item that was not called out on the list.

**Evidence:**  `send_dc_response()` (mbox.c:1149-1192) sends a full payload with
`CXL_DCD_EVENT_MORE` when more follow (:1179-1180) and returns on the first failure (:1181-1182)
without a closing part.  `cxl_add_pending()` then runs `discard_chain_groups()` (:1614-1618
-> :1297-1305 -> `cxl_rm_tag_group()`), dropping every built group, those named in the parts
the device already accepted included, with no Release DC and only the generic
"dcd event failed: %d" (:1894).  All as the tool says.  Reachable only when the chain does not
fit one payload (`dc_response_size()` :1128-1146: 16-byte entries, so ~255 extents at a 4 KiB
payload, ~15 at 256 bytes).  The standing scope (c) covers interleaving with other commands,
not this failure; (b) covers not retrying a failed host-sent Release DC, which the undo release
respects (one attempt, reported).

**v3 plan as decided:** when a later part fails after an earlier one reached the device,
release what those parts accepted (a Release DC for the extents already acknowledged, built
from the parts that were sent) before discarding the groups, and report the failure at error
level with the count stranded if that release also fails.  Whether a closing More=0 part is
also owed is part of the same spec question as (c) and stays on the list.

**Draft reply:**

> Known gap, already on my v3 list: a failure on a later part of a chunked Add response
> leaves the extents the earlier parts accepted assigned to the host with nothing tracking
> them, and today they are only dropped.  In v3 the host will release them (a Release DC
> built from the parts that did reach the device) before the groups are discarded, and
> report the failure at error level with the number of extents involved.  What the device
> expects of the response chain itself after a failed part is the same open question as
> the payload-interleaving one from patch 04, and I'd like the list's reading on it.

---

## 7. Async probe races cxl_dax_region_release_groups() on teardown

**Verdict: DISAGREE.**  The window the tool describes exists; the harm it attributes to it
cannot happen in this code.

**Evidence:**

- The window: `cxl_dax_region_driver` is `PROBE_PREFER_ASYNCHRONOUS` (dax/cxl.c:86);
  `device_release_driver()` only unbinds a bound driver (dd.c:1326-1331) and
  `__device_attach_async_helper()` bails only on `dev->p->dead || dev->driver` under the device
  lock (dd.c:1082), with `dead` set by `device_unregister()` -> `device_del()` -> `kill_device()`.
  So a probe scheduled at `device_add()` (region_dax.c:185) or at driver registration can run
  between region_dax.c:120 and :123.
- What a late probe can do.  (a) Groups: an add is refused until `extents_scanned` is set
  (extent.c:288-293), and only the probe's scan sets it (mbox.c:2581), so if the driver never
  bound there are no groups for this `cxlr_dax` and `cxl_dax_region_release_groups()` returns
  at extent.c:714-716 having done nothing; if the driver had bound, :120 unbound it
  synchronously and nothing schedules a new async probe afterwards (no `device_add`, no driver
  registration).  Either way a probe that lands in the window is one that has never bound, and
  release_groups has no group of this region to race with.  (b) The scan: `__cxl_process_extent_list()`
  takes `cxl_rwsem.region` for read (mbox.c:2554), so it waits for release_groups' write hold
  (extent.c:713) when they overlap; `cxlr_dax_unpublish()` (region_dax.c:108-112) ran first, so
  every extent of this region fails `cxl_validate_extent()` at extent.c:281 (`!cxlr->cxlr_dax`)
  with -ENXIO, and for existing extents that path is `cxl_release_recovered()` (mbox.c:1501-1520):
  the probe returns to the device extents it still lists for a region being torn down, which is
  what a bound driver's teardown does anyway; it onlines nothing.  (c) The only DAX device the
  probe creates is the size-0 seed (dax/cxl.c:56-57, :69), after the scan, so after
  release_groups has finished; no DAX device is built over any group.  (d) `device_unregister()`
  then takes the device lock, waits for the probe to return, and unbinds it: `remove` resets the
  scan gate (dax/cxl.c:9-13), the devres action calls release_groups again (finds nothing),
  the dax_region and seed go with devres.
- "Breaking the unbind-before-release invariant": the invariant protects DAX devices mapped over
  groups; (a)-(c) show none can exist in the window.  The extra `device_release_driver()` in
  `cxlr_dax_unregister()` does not widen anything relative to the base tree, which has the same
  async probe and relies on the same `device_del()` ordering.

Unverified: nothing; every step above is in the code.  If a stronger guarantee is wanted
anyway, `device_lock(&cxlr_dax->dev)` around the release_groups call would close the window,
but lock order against the probe (which takes region/dpa read under the device lock) would need
checking, and there is no bug to fix.

**Draft reply:**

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

---

## Summary: REAL items

1. **Finding 1, Normalized Addressing (positions 5 and 7).**  On a PRM-translated,
   auto-assembled DC region `cxled->cxld.hpa_range` is normalized (DPA-equal) while
   `cxlr_dax->hpa_range` is SPA; `dc_extent_build()` (extent.c:423-432) subtracts one from the
   other and `cxl_validate_extent()` (extent.c:303) aligns on the decoder sum.  Fix: region
   offset = DPA offset into the decoder (1-way), alignment on the region start + that offset,
   locals u64.  Was r21f item 1, deferred until asked on the list; now asked.
2. **Finding 2, params.res at teardown (position 5), low severity.**  After a detach drops the
   write lock (region.c:2390-2393), `size_store(0)` can free `p->res` (free_hpa, state
   INTERLEAVE_ACTIVE) before `cxl_dax_region_release_groups()` re-takes it (extent.c:713), so
   `cxl_region_invalidate_memregion()` (region.c:240-241) silently skips the invalidation that
   precedes the Release DC; matters for `CXL_REGION_F_LOCK` regions where the detach-time
   invalidation is skipped.  Fix: invalidate `cxlr_dax->hpa_range` directly and report a skipped
   invalidation at error level (also closes the r19 CXL #25 nit).

Everything else: 3 and 4 are prior "perf nit / declined" decisions (plus a one-line early
return for non-DC dax_regions offered in 4), 5 is a teardown-only double invalidation of no
consequence, 6 is the known v3 item (undo release after a failed later response part), 7 is a
real window with no reachable harm.

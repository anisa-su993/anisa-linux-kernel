# Sashiko v2 findings, patch 10 "cxl/extent: Handle DC Release Capacity events": triage

Source: /tmp/claude-0/s/907188311055/scratchpad/lore-v2/sashiko-p10.txt (7 findings, untrusted).
Code read at the posted tip (worktree /tmp/claude-0/s/907188311055/scratchpad/src/linux-review,
HEAD = patch 20; patch 10 = 729def4fcdb).  All line numbers below are from HEAD, since positions
11-20 do not touch the release path (verified: the functions quoted by the tool are byte-identical
at HEAD).  Prior decisions consulted: dcd-v2-triage/sashiko-triage-r21f.md, sashiko-triage-r19.md,
sashiko-sweep.md, open-items.md, fixes-squashed.md section 9 and 16, replies/alison-schofield.md.

| # | Finding (tool's title) | Severity | Verdict |
|---|---|---|---|
| 1 | cxl_rm_pending() batches untracked extents with torn-down groups | Medium | ALREADY-DECIDED (A66; open-items.md B.6, fixes-squashed.md 9) -- note below for the author |
| 2 | cxl_resolve_extent() rejects coalesced multi-extent release records | Medium | DESIGN (documented rule, cxl-driver.rst "Releasing Extents"); whether a device may coalesce: spec question, unverified |
| 3 | signed int overflow and O(M^2) double-pass scan in count_release_acks() | Medium | REAL (the overflow; narrow preconditions, 3-line fix); the perf half is NIT per r21f |
| 4 | cxl_rm_pending() uses contiguous kcalloc() for unbounded groups array | Medium | NIT (apply: kvcalloc, matches the kvzalloc two lines above; same disposition as r21f DAX #1/#9) |
| 5 | over-broad flush and redundant wbinvd in invalidate_group_regions() | Medium | ALREADY-DECIDED / DESIGN (A64 policy; "once per region" applied in r21, sweep #15/D3); per-extent range is a possible follow-up |
| 6 | CONFIG_CXL_REGION=n cxl_resolve_extent() stub accepts malformed extents | Low | NIT (harmless: the host holds nothing with CXL_REGION=n; the device refuses the command) |
| 7 | cxl_rm_pending() logs underflowed range with %pra on invalid extent | Low | NIT (apply: log raw start/length as cxl_validate_extent() does) |

---

## 1. cxl_rm_pending() batches untracked extents with torn-down groups  [Medium]

**Verdict: ALREADY-DECIDED** (A66).  This is Alison's v1 question verbatim ("Should the owned
groups get a Release DC of their own? That way a bad untracked entry can only cause its own cmd
to be rejected", quoted in dcd-v2-triage/replies/alison-schofield.md lines 827-828).  Decision
10 Dec, "stick with a + b": one command per chain, the response allocated before any teardown,
a refused command reported at error level (open-items.md B.6; fixes-squashed.md section 9;
cxl-driver.rst "Everything the chain gives back is sent to the device in one Release Dynamic
Capacity command").  Standing decision (b) (no retry of a failed Release DC) also applies.

**Evidence.**  The code does what the tool describes:
- drivers/cxl/core/mbox.c:1751-1754: `rc == -ENXIO` -> `list_move_tail(&pos->list, &acks)`
  (untracked entries acknowledged, per the rst bullet "An extent that overlaps nothing the host
  holds is acknowledged").
- mbox.c:1774-1784: owned groups staged then `cxl_rm_tag_group(groups[i])` (torn down host-side).
- mbox.c:1786-1791: one `send_dc_response(... &acks ...)`; failure -> `dev_err` "Failed to
  release %zu extents ...; capacity stays assigned to the host".
- The race itself is sequential and real: `cxl_dax_region_release_groups()` (extent.c:705-728)
  runs under the write lock and sends its own Release DC for G1; a chain that named E1 and
  closes afterwards resolves E1 to -ENXIO.  The cxl_test mock refuses the whole command when
  any entry is not accepted (tools/testing/cxl/test/mem.c:2135-2147, "Invalid Physical Address
  fails the command as a whole"), which is the behaviour the tool attributes to Section
  8.2.10.9.9.4; the kernel-side text I can verify is the mock comment, not the spec.
- The failure mode "the device rejecting it because an untracked entry it named is invalid" was
  named explicitly when the decision was taken (open-items.md B.6).

**Note for the author (not a reopening).**  The recorded reasoning against per-group commands
("a refused command still strands a group, only a smaller one; N+1 commands") is about N
commands.  The tool's variant is narrower: two commands per chain, one for the untracked
acknowledgements and one for everything owned.  That isolates the only entries the host cannot
vouch for from the groups it has already torn down, at the cost of exactly one extra mailbox
command, and the owned command can then only fail on a mailbox error.  It does not change the
teardown-before-send order.  If Alison raises it again on v2, that is the cheap answer; it is
not required by anything in the code.

**Draft reply.**
> This is the same point Alison raised on v1 (the thread on patch 11 there).  v2 keeps one
> command per chain: the payload is now allocated before any group is torn down, so the only
> failure left after the host has let go is the device refusing the command, and that is
> reported at error level with the count instead of the generic event failure; recovery is
> described under "Recovering Extents" in cxl-driver.rst (the FM's next release of the range
> is acknowledged, or the next dax_region bind reads the extent list).  Splitting the
> untracked acknowledgements into a command of their own would isolate the one entry type the
> host cannot vouch for at the cost of one extra command; I can do that in v3 if people prefer
> it over the single command.

---

## 2. cxl_resolve_extent() rejects coalesced multi-extent release records  [Medium]

**Verdict: DESIGN**, against the documented rule; the premise (a device may coalesce two
host-accepted extents into one release record) is a **spec question, unverified** here.

**Evidence.**
- drivers/cxl/core/extent.c:601-614: for the first overlapping `dc_extent`, `if
  (!range_contains(&dc_extent->dpa_range, &dpa_range)) return -EINVAL;` then the tag check.  A
  record spanning two adjacent host extents overlaps the first one without being contained in it
  and is -EINVAL.  The kernel-doc (extent.c:563-564, 571-574) states the rule: "A record names
  the dc_extent that contains its range: the host cannot split an extent ... -EINVAL when it ...
  straddles multiple extents".
- mbox.c:1756-1763: -EINVAL -> `dev_warn_ratelimited(... "names no owned extent; holding for
  retry")`, record left out of the response.  So the tool's consequence is right: a device that
  only ever sends the coalesced range gets the same answer on every retry and the capacity stays
  with the host until teardown.
- Documentation/driver-api/cxl/linux/cxl-driver.rst:818-821 documents exactly this: "An extent
  that overlaps capacity the host holds without matching one of its extents (it straddles two
  extents, or the tag disagrees) is left out of the response, so the host keeps the capacity and
  the device may retry."  r19 CXL #26 is where the sub-range half of the rule was written into the
  rst; the straddle half dates from the sweep (#14 zero-length/wrapped) and was not questioned.
- Untagged extents are indeed single-extent groups (mbox.c:1582-1585 "untagged extent as its own
  single-extent group rather than coalescing all untagged extents together"), so for untagged
  capacity a coalesced record would straddle two *groups*, not just two extents of one group.
- Spec side: the rst cites 9.13.3 only for the DCD definition and for unsolicited release
  (rst:662, 782); nothing in the series quotes a coalescing rule either way, and I cannot
  establish from the code or docs whether 9.13.3 lets a device merge extents the host accepted
  separately and release them as one record.  Unverified.  No prior triage round mentions
  coalescing (grep over the triage files finds nothing).

**If the premise holds, the relaxation is small**: in `cxl_resolve_extent()`, instead of
requiring the record to lie within one `dc_extent`, accept a record that is covered by whole
host extents with the matching tag (every overlapping `dc_extent` satisfies
`range_contains(&dpa_range, &dc_extent->dpa_range)` and `uuid_equal`), and return the group;
`cxl_rm_pending()` already releases the whole group once any member is named, so a record naming
several members of one group needs no other change.  A coalesced record across two *untagged*
single-extent groups would need `groupp` to become a list; that is more than a small change and
I would leave it out unless the spec requires it.

**Draft reply.**
> The straddle rule is deliberate and documented in cxl-driver.rst ("Releasing Extents"): a
> record is matched against the extent the host holds that contains it, because the host cannot
> split an extent, and a record that overlaps held capacity without matching one extent is held
> for retry.  The case that worries me is a device releasing two extents it offered separately
> as one merged range.  I don't read 9.13.3 as allowing the device to merge extents the host
> accepted individually, but if someone can point me at text that does, relaxing
> cxl_resolve_extent() to accept a record covered by whole same-tag extents is a few lines and
> I'll do it in v3.

---

## 3. signed int overflow and O(M^2) double-pass scan in count_release_acks()  [Medium]

**Verdict: REAL** for the overflow (narrow preconditions, real consequence, trivial fix).  The
double scan / over-allocation half is **NIT** (r21f: quadratic scans "idc, no change" without a
lock-hold hazard; the allocation is already capped by the payload size).

**Evidence.**
- mbox.c:1635-1657: `int cnt = 0;` incremented once per `dc_extent` of the resolved group for
  *every* record; `cxl_build_tag_group()` caps a group at `U16_MAX + 1` = 65536 members
  (mbox.c:1465-1469), so a chain naming all M members of one group yields cnt = M^2, up to 2^32:
  signed overflow (undefined; wraps in practice) for M >= 46341.
- mbox.c:1130-1145 `dc_response_size()`: `cnt = max(cnt, 1)`; a wrapped zero or negative count
  becomes 1 -> `*max_extents = 1` -> mbox.c:1184-1186 `send_dc_response()` emits one
  More-chained command per extent: up to 65536 mailbox round trips for one chain, under
  `cxl_rwsem.region` read (mbox.c:1731) and the memdev device lock (mbox.c:1811), in the event
  thread.  Below the overflow threshold the count is merely an over-estimate, and the allocation
  is capped at `cxl_mbox->payload_size` (mbox.c:1136-1142), so the "960 KiB" figure is bounded
  by the mailbox payload (at most 1 MiB by the spec, typically far less); not a defect.
- Chain length is uncapped (r21f CXL #4, declined), so the precondition (a 46k-record release
  chain naming one group) is reachable from the device, though far from any realistic FM
  behaviour.  Also note `cxl_resolve_extent()` itself walks all of the memdev's extents per
  record (extent.c:601-614), so the resolve pass is already O(records x extents); the extra
  `xa_for_each` roughly doubles that, it does not change the order.

**Fix sketch (v3, position 10).**  Either of:
1. Minimal: count in `size_t`/`unsigned long`, make `dc_response_size()` take `size_t`, and stop
   counting once the count reaches the payload's per-command capacity (anything beyond it is
   clamped anyway).  Three lines, no restructuring.
2. Cleaner (what the tool suggests): one resolve pass that fills `groups[]` and moves -ENXIO
   records to `acks` *before* the response is allocated (the resolve is a pure lookup, so
   "allocated before any teardown" still holds), then `cnt = list_count_nodes(&acks) + sum of
   groups[i]->nr_extents` (cxl.h:652 already has `nr_extents`).  Removes the second resolve pass
   and the double counting of a group named twice.  On the -ENOMEM path the acks list must be
   spliced back onto `pending` so `clear_pending_extents()` frees it.
Either way the kerneldoc comment above `count_release_acks()` ("A group named twice counts
twice") changes accordingly.

**Draft reply.**
> Right: the count is an upper bound and a chain that names all members of one group counts
> the group once per record, so a 46k-record chain naming a 46k-extent group overflows the int
> and the clamp then turns it into one extent per command.  Not a chain a fabric manager would
> send, but the device controls it, so v3 resolves each record once, into the groups array,
> before the payload is allocated, and sizes the response from the distinct groups' nr_extents
> plus the untracked entries, in a size_t.  The payload cap already bounds the allocation to the
> mailbox size, so the over-allocation below the overflow is only wasted bytes.

---

## 4. cxl_rm_pending() uses contiguous kcalloc() for unbounded groups array  [Medium]

**Verdict: NIT (apply).**  Same disposition as r21f DAX #1/#9 ("high-order kmalloc_array() for
temporaries: kvmalloc nit").  Worth the one-token change because the device controls the size and
the buffer two lines above already uses the kv variant.

**Evidence.**
- mbox.c:1740-1744: `groups __free(kfree) = kcalloc(list_count_nodes(pending), sizeof(*groups),
  GFP_KERNEL)`; the response right above it (mbox.c:1736-1737) is `kvzalloc` with
  `__free(kvfree)`.
- Chain length is uncapped (r21f CXL #4), so the array is sized by the device; at 65536 records
  it is 512 KiB (order 7) on 64-bit, as the tool says.  Failure is the documented "-ENOMEM before
  any group is touched; the device may retry" path (mbox.c:1743-1744 returns -ENOMEM before any
  teardown; cxl-driver.rst:799-801).  The claim about an allocator warning above
  KMALLOC_MAX_SIZE without `__GFP_NOWARN` is unverified here (I did not trace mm/slub.c); it is
  not needed to justify the change.

**Draft reply.**
> Agreed, it should be kvcalloc()/kvfree like the response buffer next to it; the array is sized
> by the chain, which the device controls.  Changed for v3.  A failed allocation already returns
> before any group is touched, so the chain is dropped and the device may retry.

---

## 5. over-broad flush and redundant wbinvd in invalidate_group_regions()  [Medium]

**Verdict: ALREADY-DECIDED / DESIGN.**  Cache-invalidation policy is A64 (open-items.md B.7,
replies/alison-schofield.md "[A64]"); "invalidate once per region, after the groups are resolved"
is the r21 change for sweep #15 and D3 (sashiko-sweep.md rows 15 and D3, fixes-squashed.md
section 16); the ordering relative to asking the dax layer is standing decision (e).  r21f
CXL #8 and #16 (invalidation under the lock, invalidation failure policy) were declined.  The
tool adds no lock-hold hazard beyond what those rounds accepted.

**Evidence.**
- mbox.c:1677-1698: one `cxl_region_invalidate_memregion(cxlr)` per distinct region named by the
  chain (`region_invalidated()` dedupes, mbox.c:1660-1669).  region.c:227-245 passes
  `cxlr->params.res` (the whole region).  On x86 `cpu_cache_invalidate_memregion()` is
  `wbinvd_on_all_cpus()` regardless of range (arch/x86/mm/pat/set_memory.c:372-378).  So: N
  distinct regions in one chain -> N wbinvd, as the tool says.  A memdev has at most 8 DC
  partitions, so N <= 8 and in practice 1; the region teardown path does one per region too
  (region.c:261).
- Range-based hardware exists in-tree: drivers/cache/hisi_soc_hha.c (`hisi_soc_hha_wbinv`, a
  "Clean Invalid" maintain op, lines 62-98).  There the whole-region call does sweep lines of
  sibling groups in the same region; `struct cxl_dc_extent` carries `hpa_range` (cxl.h:353), so a
  per-extent call is possible in principle.  The in-tree implementations write back (x86 wbinvd;
  hisi "Clean Invalid"), so the sweep costs performance, not data.  include/linux/memregion.h:41-43
  does say the routine "may or may not write back any dirty contents", so a narrower range is a
  hardening as well as a perf improvement; but `cxl_region_invalidate_memregion()` is the only
  helper the core offers and the teardown path shares it.
- Collapsing N calls into one on x86 is not expressible through the API (the arch ignores the
  range; the caller cannot know that).

**Possible follow-up, not for v2**: a `cxl_region_invalidate_range(cxlr, struct range *hpa)`
in region.c that passes the extent's HPA range to `cpu_cache_invalidate_memregion()` and is
called per released extent (deduped per region is then unnecessary).  On x86 it costs the same
N wbinvd (one per extent would be worse, so it would need the per-region dedupe kept, or a
`cpu_cache_invalidate_memregion()` that batches); on hisi it narrows the sweep to the released
capacity.  Only worth doing when a range-based CXL platform wants it.

**Draft reply.**
> The once-per-region invalidation is what v2 settled on (v1 flushed once per group, before the
> dax layer had agreed to the release): the groups are resolved first, the dax layer is asked,
> then each region named by the chain is invalidated once.  cxl_region_invalidate_memregion() is
> the helper the region teardown uses as well, and on x86 the range is ignored anyway, so a
> chain naming groups in N regions costs N wbinvd there; N is bounded by the memdev's DC
> partitions and is normally 1.  A range-narrowed variant for range-based cache maintenance
> hardware would be a separate change to the region core; I'd rather do it when a platform
> needs it than in this series.

---

## 6. CONFIG_CXL_REGION=n cxl_resolve_extent() stub accepts malformed extents  [Low]

**Verdict: NIT.**  Harmless; optionally mirror the two-line check for symmetry.

**Evidence.**
- drivers/cxl/core/core.h:117-123: the `#else` stub sets `*groupp = NULL` and returns -ENXIO for
  every record.  mbox.o is built regardless of CONFIG_CXL_REGION, and `cxl_dcd_supported()` is a
  plain flag (cxlmem.h:956-959), so the release path runs with CXL_REGION=n.
- mbox.c:1751-1754: -ENXIO -> acknowledged.  With CXL_REGION=n there are no regions, the add stub
  refuses every extent (core.h:110-115, -ENXIO), so the host holds no DC capacity: "overlaps
  nothing the host holds" is literally true and acknowledging is the documented answer
  (rst:815-817).  A zero-length or wrapped entry in the Release DC is refused by the device
  (the mock: mem.c:2140-2146 fails the whole command; a real device per the Invalid Extent List /
  Invalid PA codes the rst cites for the Add response), and the failure is logged at error
  level (mbox.c:1787-1790).  Nothing is stranded: the host tracked nothing.
- open-items.md B.22 is the decision that put `!length ||` into the real `cxl_resolve_extent()`
  (extent.c:595-597); the stub was not discussed.

**Draft reply.**
> With CONFIG_CXL_REGION=n the host never accepts dynamic capacity (the add stub refuses every
> extent), so every release record overlaps nothing the host holds and is acknowledged as the
> documentation describes; a malformed one is refused by the device and logged.  Nothing is held
> on the host side in that configuration.  I can make the stub refuse zero-length and wrapped
> records too so the two builds log the same thing; it is two lines, I'll fold it into v3.

---

## 7. cxl_rm_pending() logs underflowed range with %pra on invalid extent  [Low]

**Verdict: NIT (apply).**  Cosmetic: the warning for a malformed record prints a wrapped range.

**Evidence.**
- mbox.c:1756-1762: `r.end = r.start + le64_to_cpu(pos->extent.length) - 1;` then
  `dev_warn_ratelimited(... "DC release %pra (%pUb) names no owned extent; holding for retry")`.
  For length 0 the end wraps below the start (`[0x0-0xffffffffffffffff]` for start 0).  The same
  branch also covers the straddle/tag-mismatch case, where the range is well-formed and the
  message is right.
- `cxl_validate_extent()` logs the raw fields for the malformed case: extent.c:273-277
  `"DC extent DPA %#llx length %#llx (%pU): invalid length (firmware bug)"`.

**Fix sketch.**  Print `start_dpa` and `length` raw (`%#llx+%#llx`) in that warning, or keep
`%pra` and special-case `!length` with the validator's wording.  One line.

**Draft reply.**
> True, a zero-length record lands in the same "holding for retry" branch as a straddling one
> and the computed end wraps.  v3 prints the raw start and length there, as cxl_validate_extent()
> does on the add side.

---

## Summary: REAL items

1. **#3 count_release_acks() signed overflow** (mbox.c:1635-1657 with dc_response_size()
   mbox.c:1134 `max(cnt, 1)`): a chain of >= 46341 records naming one tag group overflows `int
   cnt`, the clamp makes `max_extents = 1`, and `send_dc_response()` issues one mailbox command
   per extent (up to 65536) under `cxl_rwsem.region` and the memdev lock.  Fix in v3: resolve once
   into `groups[]` before allocating and size from `sum(nr_extents) + untracked` in a `size_t`
   (or, minimally, count in `size_t` and stop at the payload capacity).

Applied-as-nits for v3 (no defect): #4 `kvcalloc` for `groups[]`; #7 raw start/length in the
"holding for retry" warning; #6 optional `!length || wrapped` check in the CXL_REGION=n stub.

Everything else is a repeat of a recorded decision (#1 A66, #5 A64 / r21 once-per-region) or the
documented release rule (#2; the coalescing premise is a spec question I could not verify from
the code or docs).

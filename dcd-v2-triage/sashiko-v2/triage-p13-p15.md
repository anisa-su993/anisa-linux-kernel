# Sashiko v2 findings on patches 13 and 15, read against the posted tip

Tree: /tmp/claude-0/s/907188311055/scratchpad/src/linux-review (20 commits on v7.4-rc7; patch 13 =
d0648ac4adc "cxl/mem: Read the extent list when the DC event log overflows", patch 15 = 2c4cd48e7dd
"cxl/mem: Expose dynamic ram 1 partition in sysfs").  Line numbers are HEAD lines.  Inputs:
lore-v2/sashiko-p13.txt (7 findings), lore-v2/sashiko-p15.txt (4 findings).  Prior rounds:
dcd-v2-triage/sashiko-triage-r21f.md, sashiko-triage-r19.md, sashiko-sweep.md, open-items.md.

Verdict key: REAL = defect the code has; ALREADY-DECIDED = repeat of a prior triage decision;
DISAGREE = the claim is wrong about the code; DESIGN = correct observation, deliberate choice;
NIT = cosmetic/perf of no consequence.

| Patch | Finding (tool's title) | Severity | Verdict |
|---|---|---|---|
| 13 | exact extent matching in cxl_unlisted_group() panics on coalesced extents | Medium | DESIGN (spec question, unverified); tag half DISAGREE/NIT |
| 13 | O(N * M) scan without cond_resched() in cxl_unlisted_group() under locks | Medium | ALREADY-DECIDED (r21f CXL 20, perf nit) / NIT |
| 13 | cxl_dc_resync() silently skips forced-release check on extent read error | Medium | ALREADY-DECIDED (sweep #23 / r19 D6 / r21f CXL 22: v3) |
| 13 | deferred chain abort in cxl_dc_resync() corrupts DCD event chains | Medium | ALREADY-DECIDED (r19 CXL #19, declined for v2; r21f CXL 21) |
| 13 | log_lock dropped before cxl_dc_resync() races with DCD event handlers | Medium | ALREADY-DECIDED (r19 CXL #20, declined with #19) |
| 13 | unbounded extent count and u32 overflow in cxl_read_extent_list() | Low | ALREADY-DECIDED (sweep #19, open hardening) |
| 13 | global region lock held across retry loop in cxl_dc_resync() | Low | ALREADY-DECIDED (r19 CXL #22) / NIT |
| 15 | cxl_memdev_update_perf() creates ram/pmem sysfs on Type 2 memdevs | Medium | DISAGREE (pre-existing upstream behaviour; the new group is guarded) |
| 15 | probe order leaves active DC regions after cxl_event_config() disables DCD | Medium | REAL (narrow; unreachable on real hardware in this half) |
| 15 | concurrent sysfs_update_group() race via cxl_memdev_update_perf() | Medium | ALREADY-DECIDED (r21f CXL #24) / DESIGN |
| 15 | data race on mds->dcd_supported in cxl_dynamic_ram_1_visible() | Low | ALREADY-DECIDED (r19 CXL #8) / NIT |

---

## Patch 13

### P13-1  Exact extent matching in cxl_unlisted_group() panics on coalesced extents  [Medium]

**Verdict: DESIGN (spec question, unverified).  The tag half: DISAGREE on reachability, NIT as a check.**

What the code does (drivers/cxl/core/extent.c:622-647).  For every extent of every online group of
the memdev, `cxl_unlisted_group()` looks for a listed entry with

```
le64_to_cpu(pos->extent.start_dpa) == r->start &&
le64_to_cpu(pos->extent.length) == range_len(r)            (extent.c:640-641)
```

and returns the group on the first miss (extent.c:643-644).  `cxl_dc_resync()` then panics
(drivers/cxl/core/mbox.c:2646-2647).  So if the device re-reports two host-accepted extents as one
merged entry, or one accepted extent as several, every host extent involved misses and the host
panics although it still holds the capacity.  That part of the description of the code is correct.

Whether a device may do that is not settled by anything in the tree.  Nothing in cxl-driver.rst or
the headers says the device keeps or may merge accepted extents.  The host's own model everywhere
treats the accepted extent as the unit the device keeps: the Release path accepts a record for a
sub-range as naming the whole extent ("the host cannot split an extent", extent.c:558-575,
`range_contains()` at :607, rst :807-809), the Add response rejects a range reported twice
(rst :691-693), and the list is read as "the extents the device holds" (rst :753-758).  The cxl_test
mock returns exactly the extents it accepted (tools/testing/cxl/test/mem.c:1963-1990,
`dc_accepted_exts`).  So: spec question, unverified from code/docs.  If the spec lets the device
coalesce, the matcher has to test coverage (the host extent's range covered by same-tag listed
entries) instead of equality, for this half and for the DAX half's resync which uses the same
helper.

The tag half.  The matcher does not compare `pos->extent.uuid` with `group->uuid`.  For that to
hide a forced release, the device would have to list, as accepted, an extent over the DPA of a host
extent under a different tag.  That needs the host to have accepted a second extent over DPA it
holds, which the No-overlap rule refuses (`cxl_validate_extent()` -> `cxlr_dax_classify_extent()`),
or a lost Add to have made it into the list, but a lost Add is pending, not accepted (the comment
at mbox.c:2614-2618 and the mock).  Only a non-conforming device gets there.  Adding
`uuid_equal(&group->uuid, &tag)` to the match is a one-line hardening with no downside; not a
defect.

**Draft reply**

> The matcher compares each extent the host holds against the list by start and length, so a
> device that re-reported accepted extents merged or split would indeed make the host treat them
> as gone.  I have been reading the extent list as the extents the device accepted from the host,
> which is how the Release path works too (a record for part of an extent names the whole of it,
> since the host cannot split one), and what the mock returns.  Which section lets a device report
> accepted extents coalesced?  If it does, the check has to become coverage by same-tag entries
> rather than equality, and I will change it.  The tag comparison is cheap and I can add it, though
> a listed entry over DPA the host holds under another tag needs the device to have accepted an
> extent the host never answered.

### P13-2  O(N * M) scan without cond_resched() in cxl_unlisted_group() under locks  [Medium]

**Verdict: ALREADY-DECIDED (sashiko-triage-r21f.md, "Everything else", CXL 20: "perf nit"; the
standing rule for quadratic scans is "idc, no change" unless a lock-hold hazard shows).  NIT.**

Checked for a lock-hold hazard.  Locks held during the scan: the memdev device lock and
`dc_chain.lock` (mbox.c:2628-2629), `cxl_rwsem.region` for read (:2637), `cxl_dc_group_lock`
(extent.c:633).  The scan is pointer-chasing over two in-memory lists with no I/O; at the tool's
own "tens of thousands" of extents on both sides that is 10^8 comparisons, well under a second, not
a soft-lockup (20 s) or an RCU stall.  The region lock is held for read, so only region writers
(create, teardown, decoder detach) wait, and only while an overflow resync runs.  The IRQ thread
has a `cond_resched()` between drains (drivers/cxl/pci.c:553).  No change.

**Draft reply**

> The scan is in-memory and runs once per log overflow, which is a rare event; at tens of
> thousands of extents on both sides it is on the order of 10^8 comparisons, far from a watchdog.
> The region lock is held for read, so only region configuration changes wait on it.  I would
> rather keep the simple matcher than index the list for a path this rare.

### P13-3  cxl_dc_resync() silently skips forced-release check on extent read error  [Medium]

**Verdict: ALREADY-DECIDED (sashiko-sweep.md row #23 "VALID: keep a resync-pending flag / retry";
sashiko-triage-r19.md CXL #24 second point; sashiko-triage-r21f.md CXL 22 "repeat (#23 / D6),
v3").**

Code confirms the description.  The records are cleared inside the drain (mbox.c:1946) before the
resync runs (:1958-1959); `cxl_dc_resync()` reads up to `CXL_READ_EXTENT_LIST_RETRY` (10) times
back-to-back on -EAGAIN (:2639-2642) and on any error logs at error level and returns
(:2644-2645); nothing records that a resync is owed and nothing re-triggers it (the only caller is
the overflow path).  The rst already says the failure is logged and no release is inferred
(the r20 doc change).  Decision taken: v3.

**Draft reply**

> Right: after ten back-to-back reads that fail on a generation change, or on any other error, the
> resync is logged and dropped, and nothing re-runs it since the records were already cleared.  That
> is on my list for v3: keep the resync pending when the read fails and run it again from the next
> DCD interrupt (and with a delay between retries rather than ten immediate ones).

### P13-4  Deferred chain abort in cxl_dc_resync() corrupts DCD event chains  [Medium]

**Verdict: ALREADY-DECIDED (sashiko-triage-r19.md CXL #19 "VALID, design refinement", header:
"Declined for v2: CXL #19/#20 (the abort stays after the drain; P13's design stands)";
sashiko-triage-r21f.md CXL 21 "repeat (#19/#20), declined").**

Order of operations, checked (mbox.c:1899-1960): per Get Event Records payload the records are
handled first (:1935-1939, `cxl_handle_dcd_event_records()`), then the OVERFLOW flag is noted into
a local `resync` (:1941-1944), then Clear Event Records (:1946), `while (nr_rec)` (:1953);
`log_lock` is dropped (:1957) and `cxl_dc_resync()` runs (:1958-1959), which aborts an open or
discarded chain first (:2632-2635).  `handle_dcd_chain_event()` only tests the event type against
the open chain (:1815-1824) before staging onto `pending_extents` (:1831-1833).

So the three sub-claims, against the code:

1. Records of later payloads of the same drain, logged by the device after the clear, do splice onto
   the head the overflow truncated.  If the new chain's closing record arrives in that drain,
   `cxl_add_pending()` (:1560-1622) builds the truncated head's tag as a group: for a shareable
   group the dense 0..n-1 check catches a missing tail only when the tail is not what was lost, and
   an overflow drops the newest records, so a 0..k-1 prefix passes; a non-shareable group has no
   sequence check.  That is the r19 CXL #19 mechanism, confirmed; the window is the rest of the one
   drain.  The fix r19 sketched (abort the open chain when the overflow payload is seen, under
   `log_lock`, and keep the list read after the loop) still fits the code.
2. A valid chain opened by a later payload is aborted at the end: its remaining records then open
   a new chain (`clear_pending_extents()` resets `discard`, :1313), and at its close the device gets
   an Add response for an offer it already saw refused; the send fails and `discard_chain_groups()`
   drops what was built before anything is onlined (:1610-1616).  Cost: a refused offer the FM
   re-issues; no partial group is kept.  This is the #3/#5 "tail" family, judged benign in r19.
3. The `discard` reset at abort is the same tail family.

Decision: declined for v2 by the author; the rst documents "After an overflow the host drops a chain
the lost records may have belonged to" (:741-742 lists the overflow among the chain-refusal
triggers).  Sub-claim 1 remains the real residual and is the same change as P13-5's.

**Draft reply**

> The abort runs after the drain by design: the host cannot tell a live head from one the overflow
> truncated, so it drops whatever chain is open once the log has been read, at the cost of one
> refused offer the FM re-issues.  You are right that the window is the rest of that same drain: a
> same-type record logged after the clear is staged onto the truncated head, and if the chain closes
> in the same drain a prefix of a tag group can be built.  Moving the abort to the payload that
> carries the overflow flag, still under the log lock, closes that; I will look at doing that in v3
> together with the lock question below.  The trailing records of an aborted chain do open a new
> chain, but the device refuses the response for an offer it has already reclaimed and the host
> drops the groups before onlining anything, so nothing partial comes online from that path.

### P13-5  log_lock dropped before cxl_dc_resync() races with DCD event handlers  [Medium]

**Verdict: ALREADY-DECIDED (sashiko-triage-r19.md CXL #20 "VALID, the first scenario is fixed by
the #19 change"; declined with #19 for v2; sashiko-triage-r21f.md CXL 21).**

Facts checked.  Every event vector's `cxl_event_thread()` (pci.c:530-557) and the probe-time drain
(pci.c:797-799) call `cxl_mem_get_records_log()`; `log_lock` (mbox.c:1910/1957) is the only lock
across a whole drain; `handle_dcd_chain_event()` takes the memdev device lock and the chain lock per
record (:1811-1812).  `cxl_dc_resync()` runs after the unlock (:1957-1959) and takes device lock ->
chain lock -> region read (:2628-2637), the same order a drainer uses under `log_lock`, so running
it before the unlock introduces no new ordering.  The interleaving the tool draws is possible; its
outcome is the P13-4 point 2 tail: the aborted chain's close gets a response the device refuses and
the host drops the groups (:1610-1616).  Same fix as P13-4; same decision.

**Draft reply**

> Yes, the resync runs after the log lock is dropped, and another event thread or the probe-time
> drain can open a chain in between, which the resync then drops; the device refuses the response
> for the rest of that chain and the host keeps nothing from it, so the cost is a refused offer.
> Running the abort under the log lock, at the overflow payload, keeps the lock order the record
> handler already uses; I will look at it for v3 together with the previous point.

### P13-6  Unbounded extent count and u32 overflow in cxl_read_extent_list()  [Low]

**Verdict: ALREADY-DECIDED (sashiko-sweep.md row #19 "no host-side cap on total_extent_count from
the device: VALID hardening", listed as still open in the robustness group; not applied through
r21).**

Code (mbox.c:2408-2523): `total_expected` comes from the device unchecked (:2457); per chunk
`nr_returned` is bounded by `max_extent_count` and the payload (:2463-2468) and a zero-progress
chunk is refused (:2485-2489); `total_read += nr_returned` (:2469) and `current_index += nr_returned`
(:2512) are u32 with `while (total_expected > total_read)` (:2513).  The wrap needs a device that
returns more entries in a chunk than `total_expected - total_read` remain, which is not checked, with
`total_expected` near U32_MAX; the allocation needs the device to actually hand out the entries over
tens of millions of mailbox commands.  Both are "device lies" cases.  The natural bound exists in
the device's own Get DC Config (`num_extents_supported`, drivers/cxl/cxlmem.h:798) but
`cxl_dev_dc_identify()` does not keep it (memdev.c:737-790 uses only partition 0).

Fix sketch (if taken up for v3): keep `num_extents_supported` in `mds` from `cxl_configure_dcd()` and
refuse `total_extent_count` above it with -EIO; and refuse `nr_returned > total_expected -
total_read` (-EIO), which removes the wrap outright.  Two lines each, patch 11 (where the reader
is added) or 13.

**Draft reply**

> Agreed that the total the device reports is taken on trust, with only the per-chunk size and a
> no-progress check.  I will bound it in v3: refuse a total above the device's own
> num_extents_supported from Get DC Config, and refuse a chunk that returns more than the remaining
> count, which also removes the u32 wrap.

### P13-7  Global region lock held across retry loop in cxl_dc_resync()  [Low]

**Verdict: ALREADY-DECIDED (sashiko-triage-r19.md CXL #22 "VALID nit"; not applied).  NIT.**

Code: guards at mbox.c:2628-2629 and the region read lock at :2637 stay held across the
`do { ... } while (rc == -EAGAIN && --retry)` loop (:2639-2642).  The region lock is held for read,
so only writers wait; -EAGAIN occurs only when the device's extent list changes under the read.
`cxl_process_extent_list()` (:2602-2613) drops and retakes per attempt because its guards are inside
`__cxl_process_extent_list()`.  Harmless; could be aligned for symmetry.

**Draft reply**

> The lock is taken for read, so only region configuration changes wait, and only while a resync
> hits a generation change ten times in a row.  I can move the guards inside the retry loop for
> symmetry with the region-probe reader, but it does not change what any path can observe.

---

## Patch 15

### P15-1  cxl_memdev_update_perf() creates ram/pmem sysfs on Type 2 memdevs  [Medium]

**Verdict: DISAGREE as a regression of this patch (pre-existing upstream behaviour); the group this
series adds is guarded.**

The sysfs mechanics the tool describes are right: `internal_create_group()` in update mode falls
back to creating a named group that does not exist yet unless the first attribute's visibility
carries SYSFS_GROUP_INVISIBLE (fs/sysfs/group.c:151-183), and `cxl_ram_visible()` /
`cxl_pmem_visible()` return `a->mode` for `size` (drivers/cxl/core/memdev.c:558-588), so a DEVMEM
memdev (`cxl_memdev_type`, no `.groups`, memdev.c:673-678, chosen at :934-937) gets `ram/` and
`pmem/` when `cxl_memdev_update_perf()` is called on it.

But that call is not new.  The base tree already calls `cxl_memdev_update_perf(cxlmd)`
unconditionally at the end of `cxl_endpoint_parse_cdat()` (v7.4-rc7 cdat.c:504; HEAD cdat.c:509),
for every memdev whose endpoint has a CDAT.  This patch adds the same call on the
perf-calculation-failure return (HEAD cdat.c:503) and in `cxl_dcd_dsmas_missing()` (:294), which
returns early for anything but CLASSMEM (:282-283).  The failure-path call only widens the
pre-existing behaviour to a Type 2 device whose perf calculation fails; the success path has done
the same upstream for a long time.

The group this series adds is safe: `cxl_dynamic_ram_1_visible()` returns SYSFS_GROUP_INVISIBLE when
`mds` is NULL (memdev.c:604-605), and `to_cxl_memdev_state()` is NULL for DEVMEM (cxlmem.h:505-511),
so `dynamic_ram_1/` is never created on a Type 2 memdev.  A CLASSMEM guard inside
`cxl_memdev_update_perf()` would be a separate upstream fix for the `ram/`/`pmem/` case.

**Draft reply**

> cxl_memdev_update_perf() is already called unconditionally at the end of
> cxl_endpoint_parse_cdat() in the base tree, so a Type 2 memdev with a CDAT gets ram/ and pmem/
> through the update path today; this patch adds the same call on the perf-calculation-failure
> return and in the DSMAS-missing path, which bails out for anything but a Type 3 device.  The new
> group is guarded: cxl_dynamic_ram_1_visible() returns SYSFS_GROUP_INVISIBLE when there is no
> memdev state, so dynamic_ram_1/ does not appear on a Type 2 device.  A Type 3 check inside
> cxl_memdev_update_perf() for ram/ and pmem/ would be a separate fix to the existing code; I can
> send it apart from this series.

### P15-2  Probe order leaves active DC regions after cxl_event_config() disables DCD  [Medium]

**Verdict: REAL, narrow.  Not reachable on real hardware within this half (DCD is forced off at
mbox.c:837 until the enable commit in the DAX half; only the cxl_test mock sets it, test/mem.c:2437,
and the mock does not go through cxl_event_config()), but the series as a whole makes it
reachable, and no prior round decided it.**

Code path.  `cxl_pci_probe()` registers the memdev (`devm_cxl_add_classdev()`, drivers/cxl/pci.c:1019)
before `cxl_event_config()` (:1032-1035).  `cxl_mem` is PROBE_FORCE_SYNCHRONOUS (drivers/cxl/mem.c:324),
so when it is already registered `cxl_mem_probe()` runs inside that `device_add()`:
`devm_cxl_add_endpoint()` -> `cxl_endpoint_port_probe()` (drivers/cxl/port.c:128-133) ->
`discover_region()` (:34-62) -> `cxl_add_to_region()` for a committed AUTO decoder.  `cxl_dpa_setup()`
assigns a committed decoder over the DC partition's DPA to that partition (hdm.c:486-530), and
`construct_region()` admits it because `cxled_dcd_enabled()` is still true at that moment
(region.c:3873-3877; the attach check at :2096-2101 likewise).  The region device probes
synchronously and registers the `cxl_dax_region` (region.c:4339-4341 ->
`devm_cxl_add_dax_region()`); the `dax_cxl` driver (async, drivers/dax/cxl.c:86) then runs
`cxl_region_add_existing_extents()` -> `cxl_process_extent_list()` (region_dax.c:138-156,
mbox.c:2602-2613), neither of which looks at `cxl_dcd_supported()`, and onlines whatever the device
lists for the decoder.

Then `cxl_event_config()` turns DCD off on one of its paths: no interrupt vectors (pci.c:748-757),
interrupt policy too short (:769-776), DCD vector request failure in `cxl_irqsetup()` (:699-711),
policy failure with BIOS-owned logs (:812-821).  The only consequence in the code is the sysfs
refresh (:1037-1045).  The region, its `cxl_dax_region` and any recovered extents stay; from then on
no DCD log is ever drained (`cxl_event_drain_mask()` pci.c:524-525; `cxl_mem_get_event_records()`
mbox.c:1986-1987), so no Add can arrive and, more to the point, a Forced Capacity Release of the
recovered extents is never seen; the host keeps mapping capacity the device may have taken back.
The DC region also cannot be reconstituted later by hand (mode_store refuses DC when DCD is off,
core/port.c:280-281), so the state is inconsistent with the rest of the driver's own gates.

Preconditions: a firmware-committed endpoint decoder inside the DC partition, `cxl_mem` bound
synchronously (built-in, or already loaded), and an event configuration that withdraws DCD.  The
first is exotic, the other two are ordinary (the "VM without enough vectors" case).  Related, not
the same: r21f DAX 13 (CDAT probe disabling DCD after the event config armed it, judged harmless
because the events are merely ignored) and r19 CXL #27 (the sysfs refresh race, fixed in r20).  Here
the difference is that capacity is onlined by the existing-extent scan with no event handling behind
it.

Fix sketch.  Decide what can be decided before the memdev is published: the `!irq_avail` disable and
the policy-size disable need only `mds` (Get Event Interrupt Policy is a plain mailbox command), so
split them out of `cxl_event_config()` into a pre-check called before `devm_cxl_add_classdev()`
(patch 04 or 15; the r19 note that the full `cxl_event_config()` cannot move is about the drain and
the chain code, which need `cxlmd`, not about these two checks).  The late disables (DCD vector
request failure, Set policy failure under BIOS-owned logs) are rarer mailbox/IRQ failures; for
those either leave the sysfs-only behaviour and say so in a comment, or, on a late disable, walk the
memdev's endpoint decoders and detach any in DC mode (heavier; the region teardown path exists).
The scan could additionally refuse to online when `!cxl_dcd_supported(mds)` in
`__cxl_process_extent_list()` (one check next to the `mds` lookup at mbox.c:2534-2538), so a region
left behind holds nothing.

**Draft reply**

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

### P15-3  Concurrent sysfs_update_group() race via cxl_memdev_update_perf()  [Medium]

**Verdict: ALREADY-DECIDED (sashiko-triage-r21f.md "Small items", CXL #24: the pci.c comment was
reworded in r21l to say what the memdev lock does serialize; a manual bind of the endpoint port
holding only the port lock was recognised there).  DESIGN as to the residual.**

Facts.  `cxl_port_driver` has no `suppress_bind_attrs` (drivers/cxl/port.c:279-288; only pmem.c sets
it), so endpointX can be unbound and rebound from sysfs, and `cxl_endpoint_port_probe()` ->
`cxl_endpoint_parse_cdat()` -> `cxl_memdev_update_perf()` (core/cdat.c:503/509) then runs under the
port's device lock, not the memdev's.  The pci.c refresh (:1042-1045) takes the memdev lock, which
serializes it with the refresh made under `cxl_mem_probe()` (the driver core holds the memdev lock
there), exactly as the r21l comment says (:1037-1041).  The residual needs an admin to rebind the
endpoint port by hand inside the few milliseconds `cxl_pci_probe()` spends in `cxl_event_config()`
after a DCD disable, and the interleaving in fs/sysfs/group.c `create_files()` (remove then add per
attribute, :63-83) can then yield -EEXIST and a removed group.  Taking the memdev lock in the
endpoint probe is not available: in the `cxl_mem_probe()` path that lock is already held by the
driver core, so it would deadlock unless the two entry paths were told apart.  Accepted residual.

**Draft reply**

> The comment says what the lock serializes: the refresh here against the one the endpoint probe
> makes under cxl_mem_probe(), which holds the memdev lock through the driver core.  A manual
> unbind/bind of the endpoint port is not under that lock, and I know an admin doing that inside the
> event-configuration window of the cxl_pci probe could interleave the two updates.  The endpoint
> probe cannot take the memdev lock itself since it already holds it on the cxl_mem_probe() path, so
> I am leaving that admin-racing-a-probe case as it is.

### P15-4  Data race on mds->dcd_supported in cxl_dynamic_ram_1_visible()  [Low]

**Verdict: ALREADY-DECIDED (sashiko-triage-r19.md CXL #8: "unannotated read of mds->dcd_supported
in the IRQ thread ... benign, KCSAN-reportable; READ_ONCE()/WRITE_ONCE() in the two helpers", not
applied).  NIT.**

Facts.  `cxl_dcd_supported()`/`cxl_disable_dcd()` are plain accesses (cxlmem.h:956-963);
`cxl_event_config()` writes without the memdev lock (pci.c:755, :773, :702, :820);
`cxl_dynamic_ram_1_visible()` reads it per attribute (memdev.c:604) from a refresh that, on the
`cxl_mem_probe()` path, runs concurrently only when cxl_mem binds asynchronously (modular, udev;
the r19 CXL #27 window).  `create_files()` evaluates `is_visible` per attribute (group.c:65-73), so
a flip mid-walk can leave `dynamic_ram_1/` with `size` only; the pci.c refresh that follows the
disable (:1042-1045) then sees SYSFS_GROUP_INVISIBLE from the first attribute and removes the group
(group.c:168-171).  Transient and self-healing, as the tool itself says.  READ_ONCE/WRITE_ONCE in
the two helpers would silence KCSAN; no behavioural change.

**Draft reply**

> The read is unannotated, yes.  The half-populated directory you describe is transient: the refresh
> cxl_pci_probe() makes after the disable, under the memdev lock, sees the group invisible and
> removes it.  I can wrap the two helpers in READ_ONCE()/WRITE_ONCE() so KCSAN does not flag the
> benign race; it changes nothing observable.

---

## Summary

REAL:

- **P15-2** (Medium): a firmware-committed DC decoder can assemble a region, and its dax region
  can recover extents, between `devm_cxl_add_classdev()` and a DCD disable in `cxl_event_config()`;
  only the sysfs group follows the disable (pci.c:1019, :1032-1045; region.c:3873-3877;
  dax/cxl.c:52; mbox.c:1986-1987).  Narrow preconditions; not reachable on real hardware in this
  half (mbox.c:837), reachable once DCD is enabled by the DAX half.  Fix: move the memdev-independent
  DCD gates (no vectors, short policy) ahead of the classdev add; have the existing-extent scan
  refuse to online when DCD is off.

Needs a spec answer, not a code decision:

- **P13-1**: whether Get DC Extent List may report accepted extents merged or split.  The code
  treats the accepted extent as the unit; if the spec allows coalescing, `cxl_unlisted_group()`
  must match by coverage.  The missing tag comparison is a one-line hardening, not a reachable
  defect.

Everything else repeats a decided finding (P13-2/3/4/5/6/7, P15-3/4) or is pre-existing upstream
behaviour the patch does not introduce (P15-1).  Of the repeats, P13-3 and P13-6 are items the
earlier rounds already marked for v3; P13-4/5 were declined for v2 with the real residual (a
truncated tag group built as a prefix within one drain) confirmed in the code.

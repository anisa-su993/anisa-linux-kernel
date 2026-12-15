# Sashiko r17 run: first-pass triage against squashed-r19 (12 Dec, later)

HANDOFF.md to-do 2.  A read-only agent read the four Medium findings, the "easy" ones and the 26
findings the title-based first pass had marked "new" (sashiko-sweep.md, section "r17 run") against
the code at tag squashed-r19, with file:line evidence.  This is the agent's report as delivered;
the coordinating session spot-checked DAX #5 (the two cxl_dc_chain_abort() paths in
handle_dcd_chain_event() precede the forced-release `else { __cxl_dc_resync() }`, and the abort only
answers an Add chain) and DAX #15 (uuid_store() has no `dev_dax->id < 0` check) and found them as
described.  Line numbers refer to the files at squashed-r19.

**r20 (14 Dec, Anisa's decisions; fixes-squashed.md 15).**  Applied: CXL #27 (memdev lock
around the pci.c refresh, position 15), DAX #5 (resync when a forced chain is dropped, 22),
DAX #15 (`id < 0` -> -ENXIO in uuid_store(), 26), DAX #12 (ABI date, 24), DAX #3/#4 (the
prototype, 22), CXL #24-#26 (the rst, 14; the second point of #24 in position 22's overflow
paragraph), DAX #18 (the two opcodes in cxl_disabled_raw_commands[], P04), CXL #1 (both
response allocations kvzalloc, P04 and P10), CXL #18 (dev_err, not dev_dbg, P11), CXL #28
(cxlr->shareable, 16), CXL #39 (the inject comment, 20).  Declined for v2: CXL #19/#20 (the
abort stays after the drain; P13's design stands) and DAX #19 (needs the interrupt-policy
helpers out of cxl_pci; v3).  The #25 code nit (raise the dev_dbg) was not in the approved batch.
The other Low findings stand as read below; none is answered on the list, as this run was local.

---

# Sashiko r17 findings, read against squashed-r19

Scope: the r17 findings in dcd-v2-triage/logs/sashiko-findings-r17.md that the sweep
(dcd-v2-triage/sashiko-sweep.md, "r17 run") marked new, plus the four Mediums and the
"easy" ones named in the task.  Everything was read on the `squashed-r19` tree (the r17
commits are not in the repo; r17 -> r19 touched only cxl_build_tag_group() and
cxl_validate_extent(), so the r17 text applies).  Line numbers are squashed-r19 lines.
Positions are `git rev-list --reverse 6628e7d4c6..squashed-r19` line numbers
(1-20 CXL half, 21-30 DAX half).

Disposition key: VALID = real as described, worth a change (qualifier: bug / hardening /
perf / doc / nit / test); DUPLICATE = a repeat of an earlier dispositioned finding;
INVALID = not an issue on the tree as it stands.  Nothing turned out ALREADY FIXED outright.

## Summary table

| Id | Finding (short) | Sev | Disposition | One line |
|---|---|---|---|---|
| CXL #27 | cxl_memdev_update_perf() from cxl_pci_probe() vs endpoint probe | Med | VALID (bug, narrow) | pci.c:1039 updates the memdev groups with no lock while cxl_mem_probe() (udev modprobe / cxl_bus_rescan) can be in cxl_endpoint_parse_cdat() -> cxl_memdev_update_perf() under device_lock(cxlmd); create_files(update) remove/re-add interleaves, -EEXIST wipes a group |
| DAX #5 | aborted forced chain never reaches __cxl_dc_resync() | Med | VALID (bug, rare) | handle_dcd_chain_event(): discard path and type-mismatch path call cxl_dc_chain_abort() and return before the forced-release `else` branch; reclaimed capacity stays online |
| DAX #15 | uuid_store() vs delete_store() | Med | VALID (bug) | delete_store() sets id=-1 then drops dax_dev_rwsem/device lock before unregister_dev_dax(); uuid_store() blocked on dax_dev_rwsem then claims and registers mappings; free_dev_dax_ranges() frees ranges, leaving unregister_dax_mapping() to write through ranges==NULL at region unbind |
| DAX #19 | DCD interrupt policy left armed after cxl_dcd_dsmas_missing() | Med | VALID (design gap, base-tree code) | cxl_dcd_dsmas_missing() (cdat.c:278, upstream) only clears mds->dcd_supported; cxl_irqsetup() clears the device policy in the analogous failure; result: unserviced DCD vector, unanswered offers, no memory-safety issue |
| DAX #12 | sysfs-bus-dax uuid entry Date/KernelVersion | Low | VALID (doc) | entry says June, 2026 / v7.3; tree is 7.4-rc1; the eight new sysfs-bus-cxl entries say November, 2026 / v7.5 |
| DAX #3 | prototype between cxl_rm_pending() and its comment | Low | VALID (nit) | mbox.c:1724 `static void __cxl_dc_resync(...)` sits after the 1711-1723 comment block and before cxl_rm_pending() at 1726 |
| DAX #4 | same prototype, placement suggestion | Low | DUPLICATE of DAX #3 | same two lines; either placement fixes both |
| CXL #24 | chain-refusal list omits overflow abort; failed post-overflow read | Low | VALID (doc) | the list at rst "A chain that cannot be completed..." names three triggers; cxl_dc_resync() is a fourth (the closing paragraph mentions the drop, the list does not); a failed extent-list read is only logged (mbox.c:2639-2641) and the doc does not say so |
| CXL #25 | teardown text: deleted memdev, invalidation failure wording | Low | VALID (doc; code nit) | cxl_dax_region_release_groups() drops groups unreleased at dev_dbg when cxlmd->cxlds is NULL (extent.c:775-784) and ignores cxl_region_invalidate_memregion()'s return (line 780), which is silent for params.res == NULL (region.c:240-241) |
| CXL #26 | release rules hide sub-range matching | Low | VALID (doc) | cxl_resolve_extent() matches with range_contains() (extent.c:618); a record for part of a held extent releases that extent's whole group |
| DAX #18 | DCD opcodes not in cxl_disabled_raw_commands[] | Low | VALID (hardening) | opcodes 0x4800-0x4803 (cxlmem.h:558-561); none in mbox.c:100-113; ADD_DC_RESPONSE and RELEASE_DC change host-owned capacity like the blocked SET_PARTITION_INFO |
| CXL #1 | kzalloc for a payload-sized response buffer | Low | VALID (nit) | dc_response_size() caps at payload_size (up to 1 MiB); cxl_send_dc_response() and cxl_rm_pending() kzalloc it; cxl_read_extent_list() and cxl_clear_event_record() use kv* |
| CXL #3 | aborted chain's tail taken as a new chain | Low | VALID (design wart) | clear_pending_extents() sets discard=false (mbox.c:1309); after a mid-chain abort the tail opens a new chain and the device gets a second response; harmless in effect (host holds nothing from an aborted chain) |
| CXL #4 | cxl_drop_dc_chain() sends a response to a frozen device | Low | VALID (nit) | cxl_drop_dc_chain() -> cxl_dc_chain_abort() -> cxl_send_dc_response() with no offline check; one failed mailbox command during AER recovery, logged at dbg |
| CXL #5 | unbind between two records of one chain | Low | VALID (same as #3) | device lock taken per record (mbox.c:1805); cxl_pci keeps draining after cxl_mem unbinds; tail becomes a new chain |
| CXL #8 | unannotated read of mds->dcd_supported in the IRQ thread | Low | VALID (nit) | plain bool read in cxl_event_drain_mask()/cxl_mem_get_event_records() vs cxl_disable_dcd() writes from cxl_irqsetup()/cxl_dcd_dsmas_missing(); benign, KCSAN-visible |
| CXL #10 | one Release DC per group under the region write lock | Low | VALID (perf) | extent.c:781-785 cxl_send_group_release() per group under cxl_rwsem.region write; send_dc_response() can already chain one list |
| CXL #17 | cxl_release_recovered() releases a sibling region's live extents | Med | DUPLICATE of earlier CXL #21 (first sweep) | extract_tag_group(outside -> recovered) (mbox.c:2528-2532) has no ownership filter; cxl_build_tag_group() err_discard releases the whole list; needs tag reuse plus an untracked same-tag extent; same fix as earlier #21 |
| CXL #18 | silent probe failure without cache invalidation | Low | VALID (nit) | region_dax.c:142-145 returns -ENXIO with no message; really_probe() logs -ENXIO at dev_dbg only (dd.c:639-642); later adds say "dax driver not ready" |
| CXL #19 | cxl_dc_resync() after the drain: post-overflow records join the stale chain | Med | VALID (design refinement) | mbox.c:1936-1946 handles each payload's records before looking at OVERFLOW and keeps looping; the abort runs only after the loop (1958-1961); a same-type chain logged after the clear merges with the stale head |
| CXL #20 | resync outside event.log_lock aborts a live chain | Med | VALID (same fix as #19) | any cxl_event_thread() instance or the probe drain can open a chain between mutex_unlock(log_lock) and cxl_dc_resync(); second point (break path) is the #3/#5 tail family |
| CXL #21 | resync refuses a valid chain open at drain end | Med | DUPLICATE (P13 design decision) | documented: "After an overflow the host drops a chain the lost records may have belonged to"; the host cannot tell; cost is a re-offer |
| CXL #22 | cxl_rwsem.region held across all resync retries | Low | VALID (nit) | __cxl_dc_resync() holds device lock, chain lock and region read lock across up to 10 list reads (mbox.c:2628-2638); only writers wait |
| CXL #28 | dc_extent_visible() reads cxlds->part instead of cxlr->shareable | Low | VALID (nit) | extent.c:49-53 dereferences cxlmd->cxlds unlocked; safe by caller discipline only; cxlr->shareable (cxl.h:544) is equivalent |
| CXL #37 | mock probe ignores cxl_configure_dcd() failure | Low | VALID (test nit) | mem.c:2407-2408; cxl_pci_probe() disables DCD on failure (pci.c:1002-1006); the stale `dcd_supported = true` the finding quotes is gone at r19 |
| CXL #38 | inject logs an Add event after mark_extent_sent() dropped it | Low | VALID (test nit) | mark_extent_sent() is void and frees on xa_insert() failure (mem.c:2620-2623); only two concurrent injects of one start get there |
| CXL #39 | __dc_inject_extent_store() comment vs parser | Low | VALID (trivial) | mem.c:2626-2637 says "any string up to 16 bytes" and omits the 5th :<seq> field; parse_tag() takes "", "0" or a UUID (683-691) |
| CXL #40 | dc_clear_sent() vs a concurrent inject | Low | VALID (test nit) | ext_lock dropped between mark_extent_sent() and log_dc_event() (2719-2720); dc_clear_sent() frees all of dc_sent_extents (1996-2008); sequential ndctl tests never hit it |
| CXL #42 | dc_force_del_extent panics the CXL half alone | Med | INVALID at the tip (design note for positions 20-21) | cxl-half-r19 mbox.c:1832-1833 panics by design (P14); position 22 replaces it with __cxl_dc_resync(); the extent-only suite does not write the attribute |
| DAX #7 | __cxl_dc_resync() rescans cxl_dc_groups per removed group | Low | VALID (perf) | cxl_unlisted_group() restarts from the head each loop (mbox.c:2643, extent.c:633-659); same family as earlier #10 |
| DAX #13 | uuid_claim_untagged() stops at the first misaligned untagged extent | Low | VALID (arch-specific) | find_uuid_extent() (bus.c:1431-1447) ignores alignment; needs memremap_compat_align() > PMD_SIZE (powerpc); x86/arm64 unaffected |
| DAX #14 | rollback unregisters mapping devices under dax_region_rwsem | Low | VALID, pre-existing pattern | mapping attribute readers take dax_region_rwsem under a kernfs active ref (bus.c:955-968); dev_dax_shrink() under size_store() does the same upstream (1201-1225); not a regression |

Counts: VALID 28 (4 bugs/design gaps, 6 doc, the rest hardening/perf/nit/test), DUPLICATE 3
(DAX #4, CXL #17, CXL #21), INVALID 1 (CXL #42).

## Part 1: the four Mediums

### CXL #27 -- cxl_memdev_update_perf() from cxl_pci_probe() races the endpoint probe

Disposition: VALID (real race, narrow window, Low-to-Medium in practice).  Position 15
(`cxl/mem: Expose dynamic ram 1 partition in sysfs`, which added the pci.c call).

Call paths on r19.

- cxl_pci_probe() (drivers/cxl/pci.c): devm_cxl_add_classdev() registers the memdev at
  :1013, so its sysfs groups (ram, pmem, dynamic_ram_1) exist from here.  Then
  :1032-1039: `dcd_supported = cxl_dcd_supported(mds); rc = cxl_event_config(...);`
  and `if (dcd_supported && !cxl_dcd_supported(mds)) cxl_memdev_update_perf(cxlmd);`.
  cxl_event_config() can disable DCD at :753-756 (no IRQs), :769-773 (short policy),
  :815 (policy failure under BIOS-owned logs) and in cxl_irqsetup() :699-711 (DCD vector
  request failed).  This runs under device_lock(pdev) only; cxl_memdev_update_perf()
  (memdev.c:658-664) takes nothing and calls sysfs_update_group() on all three groups.
- cxl_mem_probe() (drivers/cxl/mem.c:104) runs under device_lock(&cxlmd->dev) (driver
  core).  devm_cxl_add_endpoint() -> cxl_endpoint_port_probe() (port.c:124-132) ->
  cxl_endpoint_parse_cdat() (cdat.c:477-511) -> cxl_memdev_update_perf(cxlmd) at :503 or
  :509 on every path with a CDAT, and cxl_dcd_dsmas_missing() :294 on the failure paths.
  Nothing in cxl_mem_probe() waits for cxl_pci_probe() to finish.
- Concurrency: cxl_mem has PROBE_FORCE_SYNCHRONOUS (mem.c:325).  If cxl_mem is already
  registered, the probe runs synchronously inside device_add() in devm_cxl_add_classdev(),
  i.e. before cxl_event_config(), and there is no race.  If cxl_mem is loaded by udev in
  response to the memdev uevent (the usual modular first boot: cxl_pci is
  PROBE_PREFER_ASYNCHRONOUS, pci.c:1159), or the memdev is attached later from the
  cxl_bus_rescan() work, cxl_mem_probe() runs in another thread while cxl_pci_probe() is
  still in cxl_event_config() (several mailbox round trips plus a log drain).
- Interleaving: fs/sysfs/group.c create_files() in update mode does
  kernfs_remove_by_name() then sysfs_add_file_mode_ns() per attribute, and on any error
  `remove_files(parent, grp)` removes the whole group (group.c:52-83, read from the r19
  tree).  Two update_group() sequences on the same kobject can interleave exactly as the
  finding draws: both remove `qos_class`, both add it, the second add gets -EEXIST with a
  sysfs_warn_dup() splat and removes ram/size and ram/qos_class.  The same applies to
  dynamic_ram_1 (shareable/read_only being made visible by the endpoint side while the
  pci side hides the group).  The `mds->dcd_supported` double write is benign (both write
  false).

Preconditions: a DCD-capable device whose event configuration disables DCD (no MSI-X,
short interrupt policy, DCD vector refused) AND cxl_mem binding asynchronously inside that
window.  Rare, but the first condition is exactly the "VM without enough vectors" case.

Fix shape: serialise the pci.c call with the probe by taking the memdev's device lock
around it (`scoped_guard(device, &cxlmd->dev) cxl_memdev_update_perf(cxlmd);`).  The
order pdev lock -> cxlmd lock already exists at unbind (cxl_memdev_unregister() ->
device_del() -> device_release_driver() under the pdev lock) and the memdev mutex has
its own lockdep class (memdev.c:926), so no new inversion.  Alternatively refresh only the
dynamic_ram_1 group there, still under the lock.  Settling DCD before the classdev is
added is not available: cxl_event_config() needs cxlmd for tracing and the chain code.

### DAX #5 -- an aborted forced chain never reaches __cxl_dc_resync()

Disposition: VALID (bug; needs a 32-byte kmalloc failure or a device that interleaves
record types, so rare).  Position 22 (`cxl + dax: Release dax_resources on DCD Release
Capacity events`, which added the forced `else` branch).

Code, drivers/cxl/core/mbox.c handle_dcd_chain_event() :1793-1861:

- :1810-1818: a record of another type inside an open chain -> cxl_dc_chain_abort(mds)
  and `chain->event_type = event->event_type`.  If the open chain was forced, its
  records are dropped and no resync runs.
- :1825-1827: `if (chain->discard || stage_pending_extent(...)) chain->discard = true;`
- :1834-1837: at the closing record `if (chain->discard) { cxl_dc_chain_abort(mds);
  return -ENOMEM; }` -- returns before the `else { __cxl_dc_resync(mds); }` at
  :1851-1858.
- cxl_dc_chain_abort() (:1337-1355) only sends an Add response for an add chain and
  clears the list; for a forced chain it does nothing device-visible.
- Nothing else triggers a resync: cxl_dc_resync() (:2674-2683) runs only from the
  overflow path in cxl_mem_get_records_log() (:1948-1961).

So a forced chain whose record could not be staged, or that was interrupted by a record of
another type, is consumed with no resync, and the host keeps the groups (dax_resources,
dev_dax ranges) over DPA the device has reclaimed.  The forced branch never reads the
staged records, so the staging failure is irrelevant to it.

Fix shape: in the discard path, when `chain->event_type == DCD_FORCED_CAPACITY_RELEASE`,
call `__cxl_dc_resync(mds)` instead of only aborting (the function asserts
dc_chain.lock, which is held; it takes cxl_rwsem.region itself); and in the type-mismatch
path, run the resync when the chain being dropped is a forced one.  Equivalently, never set
`discard` for a forced chain.  One or two lines in position 22.

### DAX #15 -- uuid_store() claims capacity for a dev_dax that delete_store() invalidated

Disposition: VALID (bug; two concurrent admin writes, deterministic once the writers
overlap).  Position 26 (`dax/bus: Tag-aware uuid claim and show on DC dax devices`,
which made uuid_store() claim).

Code, drivers/dax/bus.c:

- delete_store() :755-809: device_lock(region), device_lock(victim),
  down_write(dax_dev_rwsem); `if (victim->driver || dev_dax_size(dev_dax))` -EBUSY,
  else `__free_dev_dax_id()` sets `dev_dax->id = -1` (:711-725); then
  up_write(dax_dev_rwsem) :800, device_unlock(victim) :801, and only then
  `devm_release_action(dev, unregister_dev_dax, victim)` :805, which takes
  dax_region_rwsem for write, device_del()s and `free_dev_dax_ranges()` (:677-681 ->
  trim_dev_dax_range(), which releases regions, drops use_cnt and kfree()s
  dev_dax->ranges, setting it NULL).  It does not release mapping devices (there are
  none in the intended size==0 case).
- uuid_store() :1886-1926: down_write(dax_region_rwsem), region driver check,
  down_write(dax_dev_rwsem), `if (dev_dax_size(dev_dax)) return -EBUSY;`, then
  uuid_claim_untagged()/uuid_claim_tagged() -> __dev_dax_resize() ->
  alloc_dev_dax_range() -> devm_register_dax_mapping() (:1040-1080), which device_add()s
  mappingN and registers `unregister_dax_mapping` as a devm action on dax_region->dev.
  It never looks at dev_dax->id and never takes the device lock (a sysfs store runs under
  a kernfs active reference, not device_lock).

Ordering that breaks: uuid_store() takes dax_region_rwsem (free) and blocks on
dax_dev_rwsem held by delete_store(); delete_store() sets id=-1 and releases;
uuid_store() proceeds with size still 0, claims, registers mappingN, returns;
delete_store()'s unregister_dev_dax() then gets dax_region_rwsem, device_del()s the
dev_dax and free_dev_dax_ranges() frees ranges[].  The mapping device keeps a reference
on the dev_dax (devm_register_dax_mapping :1066) and its devm action stays on the region.
At region unbind, unregister_dax_mapping() (:935-947) does
`dev_dax->ranges[mapping->range_id].mapping = NULL` with `ranges == NULL`: NULL-pointer
oops.  The window is not microseconds: any uuid_store() already waiting on dax_dev_rwsem
while delete_store() holds it lands in it.

Same TOCTOU exists upstream for size_store() on non-DC dynamic regions (dev_dax_resize()
refuses size != 0 on DC regions, :1368-1369, which is why uuid_store() is the new path);
not this series' problem but worth a sentence in the cover letter.

Fix shape: in uuid_store(), after taking dax_dev_rwsem, refuse an invalidated device:
`if (dev_dax->id < 0) return -ENXIO;` (DC dev_dax are dyn_id devices from create_store();
delete_store() sets id=-1 under the same lock, and keeps id 0 alive, so the check is
exact).  A belt-and-braces alternative that also covers the upstream size_store() case is
to have unregister_dev_dax()/free_dev_dax_ranges() release each range's mapping device
first, as dev_dax_shrink() (:1211-1218) and the uuid_claim_tagged() rollback (:1873-1880)
already do.

### DAX #19 -- cxl_dcd_dsmas_missing() leaves the device's DCD interrupt policy armed

Disposition: VALID as a design gap, in base-tree code that the series makes reachable.
Operational, not memory-safety: Low-to-Medium.  Position 29 (`cxl/mem: Enable dynamic
capacity support`) or a prep patch before it.

Code:

- The base tree 6628e7d4c6 already has cxl_dcd_dsmas_missing() (cdat.c:278-295: it
  calls cxl_disable_dcd() only; the series adds the cxl_memdev_update_perf() line),
  cxl_event_config()'s DCD handling and cxl_irqsetup()'s fallback (pci.c:699-711:
  `cxl_disable_dcd(mds); policy->dcd_settings = CXL_INT_NONE;
  cxl_event_set_int_policy(...)`).  In the base, cxl_walk_cel() forces
  `mds->dcd_supported = false`, so none of it is reachable; position 29 flips that
  (mbox.c:831-832).
- Order on real hardware: cxl_pci_probe() -> cxl_event_config() ->
  cxl_event_config_msgnums() sets `policy->dcd_settings = CXL_INT_MSI_MSIX` (pci.c:642-643)
  and Set Event Interrupt Policy, cxl_irqsetup() requests the DCD vector (:699-700).
  Later, cxl_mem_probe() -> endpoint port probe -> cxl_endpoint_parse_cdat() ->
  cxl_dcd_dsmas_missing() on no CDAT / parse failure / no matching DSMAS
  (cdat.c:487, 494, 360) -> cxl_disable_dcd().  The device is never told.
- After that, cxl_event_drain_mask() (pci.c:517-527, evaluated per interrupt) drops the
  DCD bit and cxl_mem_get_event_records() skips the DCD log (mbox.c:1988), so a DCD-only
  interrupt makes cxl_event_thread() return IRQ_NONE, the DCD log is never read or
  cleared, Add offers are never answered (the FM sees a timeout), and the log eventually
  overflows.  An open More-chain's pending_extents stay until cxl_drop_dc_chain() at
  cxl_mem unbind, as the finding adds.
- The asymmetry with cxl_irqsetup() is real.  The reason it is not symmetric is
  structural: the Get/Set Event Interrupt Policy helpers are static in the cxl_pci driver
  (pci.c:578-618) and cxl_dcd_dsmas_missing() lives in cxl_core.

Fix shape: give cxl_core a helper (mbox.c, exported) that issues Get Event Interrupt
Policy, sets `dcd_settings = CXL_INT_NONE` and issues Set Event Interrupt Policy with the
device's own policy size (the struct is already in cxlmem.h:244), and call it from
cxl_dcd_dsmas_missing() after cxl_disable_dcd(); cxl_irqsetup() could then use the same
helper.  The DCD IRQ itself can stay requested (it is devm on the pdev); with the policy
cleared it no longer fires.  Since this changes upstream code, it is a separate patch
placed before position 29, or folded into 29 with a sentence.

## Part 2: the easy ones

### DAX #12 -- sysfs-bus-dax uuid entry KernelVersion/Date

VALID (doc).  Documentation/ABI/testing/sysfs-bus-dax at squashed-r19 (diff vs base):
`Date: June, 2026` / `KernelVersion: v7.3`.  The tree's Makefile says 7.4.0-rc1, and all
eight entries the series adds to sysfs-bus-cxl say `November, 2026` / `v7.5`
(dynamic_ram_1/size, qos_class, shareable+read_only, the create_dynamic_ram* decoders,
extentX.Y/offset, length, shared_extn_seq, tag_groupX.Y/uuid, size).  Edit: change the two
lines to `Date: November, 2026` and `KernelVersion: v7.5`.  Position 24 introduces the
entry (position 26 edits its text and should carry the same values).

### DAX #3 / DAX #4 -- forward declaration splits cxl_rm_pending() from its comment

VALID (nit); #4 is the same nit printed twice (DUPLICATE of #3).  drivers/cxl/core/mbox.c:
the block comment "Process a staged Release chain. ..." runs :1710-1723, then :1724
`static void __cxl_dc_resync(struct cxl_memdev_state *mds);`, blank, then :1726
`static int cxl_rm_pending(...)`.  Edit: move the one-line prototype above the comment
block (or to just above handle_dcd_chain_event() at :1793, its only caller, as #4
suggests).  Position 22.

### CXL #24 -- chain-refusal list omits the overflow abort; failed post-overflow read

VALID (doc).  Documentation/driver-api/cxl/linux/cxl-driver.rst, "Accepting Extents":
the paragraph "A chain that cannot be completed is refused as a whole ... That happens
when a record cannot be held, when a record of another event type arrives inside the
chain, and when the memdev driver detaches while the chain is open." lists three
triggers.  Code has a fourth: cxl_dc_resync() (mbox.c:2674-2683) calls
cxl_dc_chain_abort() on any open chain after an overflow.  The closing paragraph of the
section already says "After an overflow the host drops a chain the lost records may have
belonged to", so the fact is in the doc but not in the list.  Edit: append "and when the
Dynamic Capacity Event Log overflows while a chain is open (see the end of this section)".
Second point: __cxl_dc_resync() :2639-2642 `dev_err(dev, "DC extent list not read: %d\n",
rc); goto out;` -- after CXL_READ_EXTENT_LIST_RETRY (10) -EAGAIN results the resync is
abandoned with no retry (the earlier #23 disposition), and the doc's "reads the extent
list and proceeds as above" does not say so.  Edit: add "If the list cannot be read after
ten attempts the failure is logged and no release is inferred; the next overflow or forced
release reads it again."  Position 14.

### CXL #25 -- teardown text: deleted memdev and invalidation failure

VALID (doc, plus a code nit).  cxl_dax_region_release_groups() (extent.c:763-786):
`if (!mds) dev_dbg(..., "%s gone; dropping its groups unreleased\n", ...)` :777-779 and
the loop sends a Release DC only `if (mds)` :782.  So when the memdev was deleted
(cxl_memdev_shutdown() cleared cxlmd->cxlds under cxl_memdev_rwsem) the groups are dropped
without a Release DC and only at debug level, while the rst says "This teardown cannot be
refused ... the groups are returned all the same."  The invalidation: :780 calls
cxl_region_invalidate_memregion(cxlr_dax->cxlr) and ignores the return;
region.c:227-245 dev_WARNs when the CPU lacks invalidation support but returns -ENXIO
silently when `cxlr->params.res` is NULL, so "the failure is reported" is not always true.
Edits: (doc, position 14) add "A region whose memdev has already been deleted drops its
groups without a Release Dynamic Capacity command; the device still counts that capacity
as the host's until the fabric manager releases it", and qualify "the failure is reported"
to "a missing platform invalidation is reported".  (code nit, position 5) raise the
dev_dbg to dev_warn and log a non-zero return from the invalidation.

### CXL #26 -- release rules hide that cxl_resolve_extent() matches sub-ranges

VALID (doc).  cxl_resolve_extent() (extent.c:587-627): for an owned dc_extent that
overlaps the record, `if (!range_contains(&dc_extent->dpa_range, &dpa_range)) return
-EINVAL;` :618, then the tag check, then success -- so a record whose range lies inside a
held extent (not necessarily equal to it) matches, and cxl_rm_pending() ->
cxl_queue_group_release() releases the whole group with every member's full range.  The
function's own kernel-doc says it ("A record names the dc_extent that contains its range:
the host cannot split an extent"); the rst bullet "An extent that names an extent the host
holds" does not.  Edit: "An extent whose range lies within an extent the host holds
releases that extent's group (the host cannot split an extent, so a record for part of
one names the whole of it): ...".  Position 14.

### DAX #18 -- DCD opcodes not in cxl_disabled_raw_commands[]

VALID (hardening, Low).  DCD opcodes (drivers/cxl/cxlmem.h:558-561, present in the base
tree): CXL_MBOX_OP_GET_DC_CONFIG 0x4800, CXL_MBOX_OP_GET_DC_EXTENT_LIST 0x4801,
CXL_MBOX_OP_ADD_DC_RESPONSE 0x4802, CXL_MBOX_OP_RELEASE_DC 0x4803.
cxl_disabled_raw_commands[] (mbox.c:100-113) holds ACTIVATE_FW, SET_PARTITION_INFO,
SET_LSA, SET_SHUTDOWN_STATE, SCAN_MEDIA, GET_SCAN_MEDIA, GET/INJECT/CLEAR_POISON,
GET_SUPPORTED_FEATURES, GET_FEATURE, SET_FEATURE -- none of the four DCD opcodes.  With
CONFIG_CXL_MEM_RAW_COMMANDS a RAW Release DC can hand back DPA under a live dax mapping and
a RAW Add DC Response can accept an offer the kernel never tracked, so host and device
disagree, exactly the class SET_PARTITION_INFO is blocked for.  Edit: add
`CXL_MBOX_OP_ADD_DC_RESPONSE,` and `CXL_MBOX_OP_RELEASE_DC,` to the array; the two Get
commands are read-only and can stay.  Position 29 (where DCD becomes live) or 4.

## Part 3: the remaining "new" findings

- CXL #1 (kzalloc vs kvzalloc): VALID nit.  dc_response_size() (mbox.c:1120-1136) sizes
  the response for the extent count but caps it at cxl_mbox->payload_size (up to 1 MiB),
  so a long chain asks kzalloc() for a high-order block; cxl_send_dc_response() :1203-1204
  (`__free(kfree)`) and cxl_rm_pending() :1740-1741 both do it, while cxl_read_extent_list()
  :2423 and cxl_clear_event_record() use kv*.  Change to kvzalloc()/`__free(kvfree)`.
  Positions 4 and 10.  The finding's second half (a release never acknowledged on -ENOMEM)
  is the documented "release chain dropped, device may retry" behaviour.
- CXL #3 (aborted chain's tail becomes a new chain): VALID, low, a design wart.
  clear_pending_extents() :1301-1311 sets `discard = false`, so after an abort before
  More=0 (type mismatch :1813-1817, cxl_drop_dc_chain() :1359-1367, cxl_dc_resync()
  :2680-2681) the remaining records satisfy `list_empty && !discard` and open a new chain;
  at their close the device gets a second response.  Effect is benign: after an unbind
  the tail extents fail cxl_validate_extent() (no region) and the Add response is empty
  again; a tail Release DC acknowledges extents the host no longer tracks.  A real fix
  needs a "skip until More=0" state distinct from discard (which means "refuse at the
  closing record"), and it must survive cxl_mem rebind.  Position 4; documented in P14.
- CXL #4 (response to a frozen device): VALID nit.  cxl_drop_dc_chain() ->
  cxl_dc_chain_abort() -> cxl_send_dc_response() has no offline check; on AER
  cxl_error_detected() -> device_release_driver(memdev) runs it and the mailbox command
  fails (dev_dbg "Failed to refuse add chain").  Cost is one failed mailbox command (up to
  the doorbell timeout) during recovery.  cxl_core cannot test pci_channel_offline()
  directly (cxlds->dev may be a platform device); a flag set by the error handler would be
  needed.  Position 4.
- CXL #5 (unbind between two records of one chain): VALID, same family and fix as #3.
  handle_dcd_chain_event() takes `guard(device)(&mds->cxlds.cxlmd->dev)` per record
  (:1805) and cxl_pci's event thread keeps draining the DCD log after cxl_mem unbinds, so
  cxl_drop_dc_chain() can run between rec1 and rec2.  Position 4.
- CXL #8 (unannotated dcd_supported read): VALID nit.  cxl_dcd_supported()/
  cxl_disable_dcd() (cxlmem.h:956-964, base-tree helpers) are plain accesses; the IRQ
  thread reads in cxl_event_drain_mask() (pci.c:524) and cxl_mem_get_event_records()
  (mbox.c:1988) while cxl_irqsetup() and cxl_dcd_dsmas_missing() write.  Benign (one extra
  or one skipped DCD drain), KCSAN-reportable.  READ_ONCE()/WRITE_ONCE() in the two
  helpers.  Position 29 or 4.
- CXL #10 (one Release DC per group under the region write lock): VALID perf.
  cxl_dax_region_release_groups() (extent.c:781-785) loops cxl_send_group_release() ->
  cxl_send_dc_response() per group with cxl_rwsem.region held for write; every untagged
  extent is its own group.  send_dc_response() (:1140-1186) already chains a long list
  with More, so stage every group's members on one acks list and send once.  Position 5.
- CXL #17 (cxl_release_recovered() releases a sibling region's live extents): DUPLICATE
  of the first sweep's CXL #21 (the same mechanism; r17 #15 maps to it as well and covers
  the same-scan-queued-group variant).  Confirmed on r19: cxl_read_extent_list()
  :2528-2532 pulls every same-tag extent from `outside` into `recovered` with no ownership
  check; cxl_add_extent() on one owned by another region's online group returns -EEXIST
  (cxlr_dax_classify_extent() :402-409); cxl_build_tag_group() err_discard :1487-1500 then
  calls cxl_release_recovered() on the whole list.  Needs tag reuse by the FM plus a
  same-tag extent the host no longer tracks (failed Release DC or a host crash).  Same fix
  as earlier #21: release only recovered extents that resolve to nothing on the host
  (cxl_resolve_extent() == -ENXIO and not in chain->tag_groups), drop the rest.
- CXL #18 (silent probe failure without cache invalidation): VALID nit.
  cxl_region_add_existing_extents() (region_dax.c:138-153) returns -ENXIO at :142-145
  before its dev_err(); dax/cxl.c:150-152 `goto err_remove` with no message; the driver
  core logs -ENXIO at dev_dbg only (drivers/base/dd.c:639-642).  Every later add then warns
  "dax driver not ready, refusing" (extent.c:288-293).  Add a dev_err() naming the missing
  cpu_cache_invalidate_memregion() support.  Position 11.
- CXL #19 (post-overflow records join the stale chain): VALID, a refinement of the P13
  decision rather than a contradiction of it.  cxl_mem_get_records_log() (mbox.c:1900-1963)
  handles a payload's records (:1938-1943) before testing CXL_GET_EVENT_FLAG_OVERFLOW
  (:1945-1948), only sets a local flag, clears the records and loops `while (nr_rec)`; the
  abort in cxl_dc_resync() runs after the loop (:1960-1961).  An overflow drops the newest
  records, so an Add chain whose tail was lost is open when the device, after the clear,
  logs a new same-type chain that the same drain reads; its records are staged onto the
  stale head and at its closing record cxl_add_pending() builds the stale head as its own
  tag group (a dense 0..k-1 prefix passes the sequence check) and accepts it in one Add
  response.  Fix: abort the open chain right after handling an overflow-flagged DCD payload,
  still under event.log_lock, and keep the extent-list resync after the loop.  Position 13.
- CXL #20 (resync outside event.log_lock): VALID, the first scenario is fixed by the #19
  change (abort at the overflow payload under log_lock).  Every event vector's
  cxl_event_thread() and the probe-time drain call cxl_mem_get_records_log() and only
  log_lock serialises a drain, so a second drainer can open a chain between
  mutex_unlock(&mds->event.log_lock) :1958 and cxl_dc_resync() :1961.  The second point
  (a Get/Clear failure -> break with resync set -> abort of a chain whose tail is still in
  the log) is the #3/#5 tail family: benign second response.  Position 13.
- CXL #21 (resync refuses a valid chain open at drain end): DUPLICATE of the P13 design
  decision, already recorded in the sweep and in cxl-driver.rst ("After an overflow the
  host drops a chain the lost records may have belonged to").  The host cannot tell a
  live head from a stale one; the cost is a refused offer the FM re-issues, and the tail
  that follows is rejected by the device (no pending offer) so no partial group is kept.
  No change.
- CXL #22 (cxl_rwsem.region held across resync retries): VALID nit.  __cxl_dc_resync()
  (:2620-2669) asserts dc_chain.lock, takes cxl_rwsem.region for read and loops
  cxl_read_extent_list() up to CXL_READ_EXTENT_LIST_RETRY times (:2631-2634) while the
  callers also hold the memdev device lock.  Only region writers wait (readers proceed);
  forced releases and overflows are rare.  Could release and retake between retries as
  cxl_process_extent_list() does (:2605-2613).  Positions 13/22.
- CXL #28 (dc_extent_visible() reads cxlds->part[]): VALID nit.  extent.c:46-53
  dereferences `cxlr_dax->cxlmd->cxlds` with no lock or NULL check; it is safe because
  device_add() of extents runs from the event path (memdev device lock held, and the
  event IRQ is a later devres on the pdev than cxl_memdev_unregister(), so it is freed
  first) or from the scan (cxl_memdev_rwsem held, cxlds checked at :2535-2539).
  cxlr->shareable (cxl.h:544, enforced by cxl_region_attach()) is the same bit without the
  dependency.  Position 16.
- CXL #37 (mock probe ignores cxl_configure_dcd() failure): VALID test nit.  At r19
  tools/testing/cxl/test/mem.c:2407-2408 is `if (cxl_dcd_supported(mds))
  cxl_configure_dcd(mds, &range_info);` -- the `mds->dcd_supported = true` line and the
  stale comment the finding quotes are gone (position 29 sets it from the CEL), but the
  return is still dropped, unlike cxl_pci_probe() (pci.c:1002-1006).  Edit: `if (... &&
  cxl_configure_dcd(...)) cxl_disable_dcd(mds);`.  Position 20.
- CXL #38 (inject logs an event after mark_extent_sent() dropped it): VALID test nit.
  mark_extent_sent() (mem.c:2609-2624) is void and kfree()s on xa_insert() failure;
  __dc_inject_extent_store() :2719-2724 logs the Add event regardless.  Reachable only by
  two concurrent injects of one start (ext_lock is taken separately by new_extent_valid(),
  add_fm_extent() and mark_extent_sent()).  Return the error.  Position 20.
- CXL #39 (__dc_inject_extent_store() comment): VALID, trivial.  mem.c:2626-2637 says
  `<start>:<length>:<tag>:<more_flag>` and "Tag can be any string up to 16 bytes";
  parse_tag() (:683-691) accepts "", "0" or a UUID, and the parser takes an optional fifth
  `:<shared_extn_seq>` (:2678-2690).  Model it on the dc_del_extent comment at :2838-2843.
  Position 20.
- CXL #40 (dc_clear_sent() vs a concurrent inject): VALID test nit.  ext_lock is dropped
  between mark_extent_sent() :2719 and log_dc_event() :2720; dc_clear_sent() (:1996-2008)
  frees everything in dc_sent_extents when any Add response arrives (mock_add_dc_response()
  :2057).  Only concurrent sysfs injects hit it; the ndctl tests are sequential.  Position
  20.
- CXL #42 (dc_force_del_extent panics the CXL half alone): INVALID at the tip; a design
  note for positions 20-21.  At cxl-half-r19 cxl_handle_dcd_event_records() panics on
  DCD_FORCED_CAPACITY_RELEASE (mbox.c:1832-1833 there), by design (P14, cover letter);
  position 22 replaces it with the `else { __cxl_dc_resync(mds); }` branch.  Within the
  CXL half the attribute can only panic, which the extent-only ndctl suite never exercises.
  Optional tidy: move the dc_force_del_extent attribute and dc_drop_accepted() into
  position 22's mock changes.
- DAX #7 (__cxl_dc_resync() rescans cxl_dc_groups per removed group): VALID perf nit.
  The `while ((group = cxl_unlisted_group(mds, &listed)))` loop (mbox.c:2643) restarts
  cxl_unlisted_group() (extent.c:633-659) from the head of cxl_dc_groups under
  cxl_dc_group_lock each iteration, and stage_listed_members() (:1629-1657) does a linear
  search per member.  Collect all unlisted groups in one pass.  Same family as earlier #10.
  Position 22.
- DAX #13 (uuid_claim_untagged() stops at the first misaligned untagged extent): VALID,
  arch-specific.  find_uuid_extent() (bus.c:1431-1447) returns the first unused null-tag
  extent; uuid_claim_untagged() (:1760-1790) returns -EINVAL if
  `!alloc_is_aligned(dev_dax, to_alloc)`, so every uuid="0" claim retries the same extent.
  alloc_is_aligned() uses max(dev_dax->align, memremap_compat_align()); the cxl dax
  region is created with PMD_SIZE (dax/cxl.c:131) and cxl_validate_extent() checks
  PMD_SIZE, so only a platform with memremap_compat_align() > PMD_SIZE (powerpc with a
  16 MiB linear map) can produce such an extent; x86/arm64 cannot.  Fix: skip extents that
  fail alloc_is_aligned() in find_uuid_extent() (pass dev_dax in dax_uuid_match), or
  refuse them in __dax_region_add_resource().  Position 26.
- DAX #14 (rollback unregisters mapping devices under dax_region_rwsem): VALID but a
  pre-existing upstream pattern, not a regression.  The rollback (bus.c:1863-1880) calls
  devm_release_action(unregister_dax_mapping) with dax_region_rwsem held for write;
  mappingN/start etc. (get_dax_range() :955-968) take dax_region_rwsem for write under a
  kernfs active reference, so kernfs_drain() in device_unregister() waits for a reader
  that waits for the lock (killable).  dev_dax_shrink() (:1201-1225) under size_store()
  (:1508-1541) does exactly this upstream.  A fix (unregister mapping devices after
  dropping the lock) would be an upstream-wide change covering both paths; at most a
  cover-letter note for this series.

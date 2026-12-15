# Dispositions for the sashiko bot reviews (v1 thread)

Replying to the bot on-list is optional; Anisa already replied to its patch 03 and patch 04
messages.  The v2 changelogs credit "Sashiko" where its finding changed the code.  Below is
what to say if the remaining five bot messages get a reply (or for the v2 cover letter), as
interleaved replies to the seven sashiko mails of 4 Nov (03/04 included for completeness).
Bracketed lines ([Snn], [decide], [note: ...], [see ...]) are for Anisa; strip before sending.

## Re: [PATCH v1 03/14] cxl/region: Add dynamic DAX region support

```
On Wed, 04 Nov 2026 23:21:39 +0000, sashiko-bot@kernel.org wrote:
> Thank you for your contribution! Sashiko AI review found 1 potential issue(s) to consider:
> - [Medium] cxl/region: missing cxled_dcd_enabled() check in cxl_region_attach()
[...]
> [Severity: Medium]
> Should the cxled_dcd_enabled(cxled) check live inside the
> cxlr->mode == CXL_PARTMODE_DYNAMIC_RAM block in cxl_region_attach() instead of
> store_targetN()?
>
> In the auto-discovery path, cxl_add_to_region() looks up an existing region
> before calling construct_region():
>
> drivers/cxl/core/region.c:cxl_add_to_region() {
> 	...
> 	struct cxl_region *cxlr __free(put_cxl_region) =
> 		cxl_find_region_by_range(cxlrd, &ctx.hpa_range);
> 	if (!cxlr)
> 		cxlr = construct_region(cxlrd, &ctx);
>
> 	rc = PTR_ERR_OR_ZERO(cxlr);
> 	if (rc)
> 		return rc;
>
> 	attach_target(cxlr, cxled, -1, TASK_UNINTERRUPTIBLE);
> 	...
> }
>
> When cxl_find_region_by_range() returns an existing region, construct_region()
> is skipped and cxl_add_to_region() calls
> attach_target() -> __attach_target() -> cxl_region_attach() directly.
>
> For example, if an auto-discovered DC region has its endpoint detached (where
> __cxl_decoder_detach() lowers p->state to CXL_CONFIG_INTERLEAVE_ACTIVE while
> leaving cxlr registered under cxlrd) and DCD is not enabled when the endpoint
> port rebinds, or if a second endpoint with DCD disabled matches a region
> created by an earlier endpoint during multi-way auto-discovery,
> cxl_add_to_region() will find the existing cxlr and attach and commit cxled
> without checking cxled_dcd_enabled(cxled).
>
> Checking !cxled_dcd_enabled(cxled) in cxl_region_attach() (alongside
> construct_region()) would cover all target attachment paths under
> cxl_rwsem.region and cxl_rwsem.dpa and avoid duplicating the check in
> store_targetN().

[S1: already answered on list, Anisa, 4 Dec: "Fixed", the cxled_dcd_enabled()
check moves to cxl_region_attach() for v2 and stays in construct_region() so
a region is refused before it is created while DCD is disabled.  The v2 code
does that (matrix-verdicts.md S1).  No further reply needed.]

Thanks,
Anisa
```

## Re: [PATCH v1 04/14] cxl/mem: Introduce DC event handlers

```
On Wed, 04 Nov 2026 23:18:43 +0000, sashiko-bot@kernel.org wrote:
> Thank you for your contribution! Sashiko AI review found 2 potential issue(s) to consider:
> - [Medium] cxl/mem: incomplete chain abort on staging failure in handle_dcd_chain_event()
> - [Medium] cxl/mem: missing chain abort in cxl_handle_dcd_event_records()
[...]
> [Severity: Medium]
> If stage_pending_extent() fails with -ENOMEM on a non-terminal record in a
> chain (where event->flags has CXL_DCD_EVENT_MORE set), what prevents the
> remaining records of that aborted chain from being processed as a new chain?
>
> cxl_dc_chain_abort() sends CXL_MBOX_OP_ADD_DC_RESPONSE (for DCD_ADD_CAPACITY)
> and empties chain->pending_extents via clear_pending_extents(). However,
> cxl_mem_get_records_log() continues iterating through payload->records[i] and
> passing subsequent records of the same chain into
> cxl_handle_dcd_event_records() -> handle_dcd_chain_event().
>
> Because handle_dcd_chain_event() checks list_empty(&chain->pending_extents) to
> determine whether a chain is open, the next record in the aborted chain sees an
> empty list and starts staging the remainder of the chain as a fresh operation.
> When the closing record (More=0) arrives, a DCD_RELEASE_CAPACITY chain will
> send CXL_MBOX_OP_RELEASE_DC for only the trailing subset of extents instead of
> dropping the chain, and a DCD_ADD_CAPACITY chain will send a duplicate
> CXL_MBOX_OP_ADD_DC_RESPONSE.
>
> Should struct cxl_dc_event_chain track an aborted state until the closing
> record with CXL_DCD_EVENT_MORE cleared is consumed?

[S2: already answered on list, Anisa, 4 Dec: "Fixed in v2", the chain carries
a discard flag set when a record fails to stage and the whole chain is
refused when it closes.  The v2 code does that (matrix-verdicts.md S2).  No
further reply needed.]

[...]
> [Severity: Medium]
> What happens if a DCD_FORCED_CAPACITY_RELEASE,
> DCD_REGION_CONFIGURATION_UPDATED, unknown event_type, or non-DC UUID record
> arrives in the DCD log while mds->dc_chain.pending_extents is non-empty?
>
> Currently, the check for an open chain is only performed inside
> handle_dcd_chain_event(), which is only called for DCD_ADD_CAPACITY and
> DCD_RELEASE_CAPACITY. If another event record arrives in the middle of an open
> chain, cxl_handle_dcd_event_records() does not call cxl_dc_chain_abort(mds).
>
> As a result, an interrupted Add chain is not refused when broken by the
> intervening record, and if the next chain shares the same event_type as the
> interrupted one, handle_dcd_chain_event() sees chain->event_type ==
> event->event_type and merges the stale extents from the broken chain into the
> new chain.
>
> Should cxl_handle_dcd_event_records() abort any open chain when receiving
> these non-chain records?

[S3: already answered on list, Anisa, 4 Dec: false positive, r4.0 Table 8-229
says chained records are contiguous, with no unrelated records between them,
and share one event type; no fix unless a real device misbehaves.  That is
the right answer, and it also covers the interloper-tail case Alison
raised on patch 04 (A17), which Anisa chose not to repeat there.  No
further reply needed.]

Thanks,
Anisa
```

## Re: [PATCH v1 05/14] cxl/mem: Add 20 second timeout for stalled DC event chains

```
On Wed, 04 Nov 2026 23:13:20 +0000, sashiko-bot@kernel.org wrote:
> Thank you for your contribution! Sashiko AI review found 1 potential issue(s) to consider:
> - [Low] cxl/mem: handle_dcd_chain_event() queues work on deprecated system_wq
[...]
[S4]
> [Severity: Low]
> When a Dynamic Capacity event record arrives with CXL_DCD_EVENT_MORE set,
> handle_dcd_chain_event() queues chain->timeout_work onto system_wq.
>
> In include/linux/workqueue.h, system_wq is marked deprecated in favor of
> system_percpu_wq:
>
> extern struct workqueue_struct *system_wq; /* use system_percpu_wq, this will be removed */
> extern struct workqueue_struct *system_percpu_wq;
>
> Because system_wq is allocated with __WQ_DEPRECATED, when the 20-second timer
> expires and delayed_work_timer_fn() dispatches the work via __queue_work(),
> it triggers a runtime deprecation warning:
>
> 	if (unlikely(wq->flags & __WQ_DEPRECATED))
> 		pr_warn_once("workqueue: work func %ps enqueued on deprecated workqueue. "
> 			"Use system_{percpu|dfl}_wq instead.\n",
> 			work->func);
>
> Should handle_dcd_chain_event() use schedule_delayed_work() or
> system_percpu_wq instead of system_wq?

This patch is dropped in v2, so there is nothing to carry here.
[see Jonathan's thread]

Thanks,
Anisa
```

## Re: [PATCH v1 06/14] cxl/extent: Handle DC Add Capacity events

```
On Wed, 04 Nov 2026 23:34:41 +0000, sashiko-bot@kernel.org wrote:
> Thank you for your contribution! Sashiko AI review found 5 potential issue(s) to consider:
> - [High] cxl/mbox: unrolled online tag groups in cxl_add_pending() on response failure
> - [High] cxl/extent: unsynchronized nr_extents refcount and deferred release race
> - [High] cxl/extent: missing intra-group overlap and region checks in cxl_add_extent()
> - [High] cxl/extent: missing cxlmd device lock around cxl_dpa_to_region()
> - [High] cxl/extent: UAF and NULL deref of cxled and mds in memdev_release_group()
[...]
[S8]
> > +	cxlr = cxl_dpa_to_region(cxlmd, start_dpa, &cxled);
> > +	if (!cxlr || !cxlr->cxlr_dax)
> > +		return -ENXIO;
>
> [Severity: High]
> Is device_lock(&cxlmd->dev) needed around the cxl_dpa_to_region() call here
> (or in cxl_add_pending() before acquiring cxl_rwsem.region and
> cxl_rwsem.dpa)?
>
> In drivers/cxl/core/region.c, cxl_dpa_to_region() reads port =
> cxlmd->endpoint, checks if (!cxlmd->dev.driver) return NULL, and then
> dereferences port in cxl_num_decoders_committed(port) and
> device_for_each_child(&port->dev, ...):
>
>   struct cxl_port *port = cxlmd->endpoint;
>   ...
>   if (!cxlmd->dev.driver)
>           return NULL;
>   ...
>   if (cxl_num_decoders_committed(port))
>           device_for_each_child(&port->dev, &ctx, __cxl_dpa_to_region);
>
> Neither cxl_mem_probe() nor delete_endpoint() acquires cxl_rwsem.region or
> cxl_rwsem.dpa when updating cxlmd->endpoint:
>
> 1. During probe or re-probe, really_probe() sets cxlmd->dev.driver before
>    calling cxl_mem_probe(), while cxlmd->endpoint is still ERR_PTR(-ENXIO) or
>    NULL until devm_cxl_add_endpoint() -> cxl_port_add() assigns
>    cxlmd->endpoint = port.
>
> 2. During unbind, device_unbind_cleanup() runs devres_release_all() ->
>    delete_endpoint(), which sets cxlmd->endpoint = NULL and drops the final
>    reference on endpoint->dev before clearing cxlmd->dev.driver.
>
> In cxl_event_trace_record(), guard(device)(&cxlmd->dev) is taken before
> cxl_rwsem.region, cxl_rwsem.dpa, and cxl_dpa_to_region(). Without holding
> device_lock(&cxlmd->dev) in thecxl_event_thread() -> cxl_mem_get_records_log()
> -> cxl_handle_dcd_event_records() -> handle_dcd_chain_event() ->
> cxl_add_pending() -> cxl_realize_group() -> cxl_add_extent() ->
> cxl_validate_extent() path, can a concurrent cxl_mem probe or unbind cause
> cxl_dpa_to_region() to dereference ERR_PTR(-ENXIO), NULL, or a freed
> cxl_port?

In v2 the chain handler holds the memdev device lock, so a chain
cannot race the cxl_mem unbind that tears down the endpoint the
extents resolve through (and drops the open chain).  The
existing-extent scan does not take it: it runs under
cxl_rwsem.region/dpa with the dax region's own pinned decoder, and
holds cxl_memdev_rwsem across the read so the memdev's driver state
cannot go away under it.

[...]
[S7]
> [Severity: High]
> What happens if two extents within the same tag group have duplicate or
> overlapping DPA ranges, or resolve to different cxl_dax_region instances on
> the same DC partition?
>
> In cxl_realize_group(), cxl_add_extent() is called for every extent in the
> group before online_tag_group() is invoked:
>
> 1. cxlr_dax_classify_extent() only walks cxlr_dax->dc_extents, which is not
>    populated until online_tag_group() runs after the loop finishes, and does
>    not check extents already staged in mds->dc_chain.group->dc_extents. If a
>    tag group contains duplicate or overlapping extents, both are classified
>    as CXL_EXT_NEW, onlined into cxlr_dax->dc_extents, and sent together in
>    CXL_MBOX_OP_ADD_DC_RESPONSE (which the device rejects per CXL r4.0 Section
>    8.2.10.9.9.3 after the group is already online).
>
> 2. Multiple endpoint decoders on the same memdev can allocate disjoint DPA
>    ranges from the same DC partition and attach to different cxl_region (and
>    cxl_dax_region) instances. Even with cxl_check_group_partition() in the
>    subsequent commit "cxl/mem: Enforce tag-group semantics", two extents in
>    the same tag group that resolve to different endpoint decoders in the same
>    DC partition pass partition validation. In dc_extent_build(), the second
>    extent's hpa_range is calculated relative to the second region's
>    cxlr_dax->hpa_range.start, while cxlr_add_extent() only checks
>    uuid_equal() and does not verify (*group)->cxlr_dax == cxlr_dax. That
>    inserts the second extent into the first region's tag group and
>    cxlr_dax->dc_extents with an HPA offset relative to the second region, and
>    later release lookups in cxl_resolve_extent() will look in the second
>    region's cxlr_dax and fail to find it.
>
> Should cxlr_dax_classify_extent() (or cxlr_add_extent()) also check against
> extents already staged in mds->dc_chain.group->dc_extents, and verify that
> (*group)->cxlr_dax == cxlr_dax?

Fixed in v2.  The classifier checks the group under construction and
the groups built earlier in the chain as well as the online groups,
and cxlr_add_extent(), now tag_group_insert_extent(), refuses an extent
whose region differs from its group's.

[...]
[S6]
> [Severity: High]
> Can asynchronous execution of dc_extent_release() race on group->nr_extents
> and group->dc_extents when a sysfs/udev reader holds a reference to
> dc_extent->dev or when CONFIG_DEBUG_KOBJECT_RELEASE=y is enabled?
>
> 1. In struct cxl_dc_tag_group, nr_extents is a plain unsigned int modified
>    with non-atomic increments and decrements. Once device_add(&dc_extent->dev)
>    publishes the extent in sysfs and emits KOBJ_ADD, userspace (such as udevd
>    or sysfs readers) can hold a kobject reference across device_unregister()
>    in unregister_tag_group() or online_tag_group() unwind (or
>    CONFIG_DEBUG_KOBJECT_RELEASE=y can defer kobject_cleanup() to a delayed
>    workqueue). When that reference is dropped asynchronously on another CPU,
>    dc_extent_release() performs an unlocked group->nr_extents-- and checks
>    if (!group->nr_extents) free_tag_group(group), racing with sibling
>    dc_extent_release() calls and with unregister_tag_group() or
>    online_tag_group() and risking either a leaked group (and its
>    cxlr_dax->dev reference) or a double free_tag_group(group).
>
> 2. In online_tag_group(), if xa_alloc(), dev_set_name(), or device_add()
>    fails after device_initialize(dev), put_device(dev) is called and the loop
>    breaks to unwind:. If dc_extent_release() is deferred (for instance under
>    CONFIG_DEBUG_KOBJECT_RELEASE=y), the failed dc_extent is still present in
>    group->dc_extents with device_is_registered(&dc_extent->dev) == false. The
>    unwind loop then calls cleanup_pending_dc_extent(dc_extent) on that same
>    extent, decrementing group->nr_extents a second time and calling
>    kfree_rcu(dc_extent, rcu) before the delayed kobject release runs.
>
> 3. Because xa_erase(&group->cxlr_dax->dc_extents, dc_extent->dev.id) is inside
>    dc_extent_release() rather than performed synchronously before
>    device_unregister() or put_device(), any deferred dc_extent_release()
>    leaves unregistered or failed extents visible in cxlr_dax->dc_extents where
>    cxlr_dax_classify_extent() continues to match them.

Fixed in v2 by making the teardown synchronous: cxl_rm_tag_group()
takes the group off the host-wide list and erases and unregisters every
member itself, nr_extents is a fixed member count, and
dc_extent_release() only frees the memory; no accounting is left to a
deferred release.

[...]
[S9]
> [Severity: High]
> Could dc_tag_group_teardown() -> memdev_release_group() dereference a freed
> dc_extent->cxled or a NULL/freed mds if the region target is detached while
> the endpoint and memdev are concurrently unbound?
>
> When a committed region's target is detached via target0_store() ->
> store_targetN() -> detach_target() -> cxl_decoder_detach(cxlr, NULL, pos,
> DETACH_ONLY), __cxl_decoder_detach() runs under cxl_rwsem.region and clears
> cxled->cxld.region = NULL via cxl_port_detach_region() -> free_region_ref()
> -> cxl_rr_free_decoder(), and then cxl_decoder_detach() drops
> cxl_rwsem.region before calling device_release_driver(&detach->dev).
>
> If the endpoint decoder and memdev/PCI driver are concurrently unbound during
> that window, cxld_unregister() calls cxl_decoder_detach(NULL, cxled, -1,
> DETACH_INVALIDATE), sees cxled->cxld.region == NULL in
> __cxl_decoder_detach(), and returns NULL without waiting for
> device_release_driver(&cxlr->dev):
>
> 1. In this commit, dc_extent_build() stores an unreferenced pointer in
>    dc_extent->cxled, so cxld_unregister() can unregister and free cxled while
>    device_release_driver(&cxlr->dev) -> cxlr_dax_unregister() ->
>    device_release_driver(&cxlr_dax->dev) -> dc_tag_group_teardown() ->
>    memdev_release_group() is still running and dereferences dc_extent->cxled.
>
> 2. Even after the later commit "cxl/region: Read existing extents on region
>    creation" pins cxlr_dax->cxled->cxld.dev in cxl_dax_region_alloc(), that
>    reference only pins cxled and its parent endpoint cxl_port
>    (cxled->cxld.dev.parent), not port->uport_dev (&cxlmd->dev) or mds. Once
>    cxld_unregister() returns early, cxl_memdev_unregister() runs
>    cxl_memdev_shutdown() (setting cxlmd->cxlds = NULL) and cxl_pci unbind
>    frees mds via devres while memdev_release_group() calls
>    mds = cxled_to_mds(dc_extent->cxled) and dereferences mds in
>    cxl_send_dc_response().

Both points.  In v2 an extent no longer records its decoder: the
groups record their dax region, and lookups go through the host-wide
group list, so nothing dereferences a pointer a concurrent teardown
clears.

The dax region holds references on its endpoint decoder and on the
memdev behind it, taken in cxl_dax_region_alloc() and dropped with
the dax region, as a pmem region holds the memdevs it maps.  A
reference keeps the memdev, not its driver state, which is your
second point.  So the two paths that reach the mailbox after the
detach has dropped cxl_rwsem.region, the region teardown's Release
DC and the existing-extent scan, take cxl_memdev_rwsem for read and
check cxlmd->cxlds first, as the memdev ioctls do;
cxl_memdev_shutdown() clears it under that lock when the memdev is
deleted.  A deleted device has nothing to tell, and its groups are
dropped.  Unbinding cxl_mem alone leaves cxlds in place, so a
teardown racing a plain unbind still sends the Release DC.

[...]
[S5]
> [Severity: High]
> Does cxl_add_pending() leave the onlined tag groups registered on the host if
> cxl_send_dc_response() fails or refuses the extents?
>
> In cxl_add_pending(), each group is onlined via cxl_realize_group() ->
> online_tag_group() before cxl_send_dc_response(mds,
> CXL_MBOX_OP_ADD_DC_RESPONSE, pending, total_accepted) is called.
>
> Inside cxl_send_dc_response(), if kzalloc(pl_size, GFP_KERNEL) fails while
> total_accepted > 0, it falls back to sending an empty response:
>
> 	if (!response) {
> 		struct cxl_mbox_dc_response empty = { };
>
> 		/* An empty Release DC is invalid (CXL r4.0 Table 8-352) */
> 		if (opcode == CXL_MBOX_OP_RELEASE_DC)
> 			return -ENOMEM;
> 		/* Refuse all extents rather than stall the device. */
> 		return send_one_response(cxl_mbox, &empty, opcode, 0, 0);
> 	}
>
> That empty CXL_MBOX_OP_ADD_DC_RESPONSE tells the device that the host refused
> all offered extents (and returns 0 if the mailbox command succeeds), or
> send_one_response() can fail with a mailbox error. Because the tag groups
> onlined during the loop are not unwound with rm_tag_group(), won't the host
> keep those refused extents online in cxlr_dax->dc_extents and sysfs (and later
> send CXL_MBOX_OP_RELEASE_DC for them during region teardown) while the device
> treats the capacity as unaccepted?

Fixed in v2.  The Add response is sent before any group is onlined;
a group that fails to online is released with a Release DC; if the
response itself fails every built group is discarded (nothing was
onlined yet).

Thanks,
Anisa
```

## Re: [PATCH v1 10/14] cxl/extent: Enforce cross-region tag uniqueness

```
On Wed, 04 Nov 2026 23:17:31 +0000, sashiko-bot@kernel.org wrote:
> Thank you for your contribution! Sashiko AI review found 1 potential issue(s) to consider:
> - [High] cxl/extent: same-chain tag group can span multiple regions in cxlr_add_extent()
[...]
[S10]
> [Severity: High]
> Can a single More-chain still create a tag group that spans multiple regions?
>
> A single DC partition on a memdev can be decoded by multiple endpoint
> decoders attached to different regions (for example cxlr_dax0 and cxlr_dax1)
> by selecting the same DC partition mode via cxl_dpa_set_part() and allocating
> disjoint DPA ranges from the partition resource via cxl_dpa_alloc().
>
> If a DCD Add Capacity More-chain arrives with two extents sharing the same
> non-null tag UUID whose DPAs fall into cxled0 (in cxlr_dax0) and cxled1 (in
> cxlr_dax1) on that same DC partition:
>
> 1. In cxl_add_pending(), extract_tag_group() groups both extents together.
>
> 2. In cxl_validate_group(), cxl_tag_already_committed(tag) returns false
> because the group has not been allocated or registered in cxl_tag_groups yet,
> and cxl_check_group_partition() returns 0 because both extents resolve to the
> same struct cxl_dpa_partition.
>
> 3. In cxl_realize_group() -> cxl_add_extent() -> cxlr_add_extent(), the first
> extent allocates the tag group on cxlr_dax0 and registers the UUID, while the
> second extent resolves to cxlr_dax1 and dc_extent_build() computes
> dc_extent->hpa_range relative to cxlr_dax1->hpa_range.start.
>
> 4. When cxlr_add_extent() is called for the second extent, it only checks
> uuid_equal() and does not check whether (*group)->cxlr_dax matches cxlr_dax:
>
> drivers/cxl/core/extent.c:cxlr_add_extent() {
> 	if (*group && !uuid_equal(&(*group)->uuid, &dc_extent->uuid)) {
> 		kfree(dc_extent);
> 		return -EINVAL;
> 	}
>
> 	if (!*group) {
> 		dev_dbg(&cxlr_dax->dev, "Alloc new tag group\n");
> 		*group = alloc_tag_group(cxlr_dax, &dc_extent->uuid);
> 		...
> 	} else {
> 		dev_dbg(&cxlr_dax->dev, "Append dc_extent to tag group\n");
> 	}
> }
>
> As a result, online_tag_group() inserts the second extent into
> cxlr_dax0->dc_extents with an HPA offset computed from cxlr_dax1, and only
> pins and registers dc_tag_group_teardown on cxlr_dax0->dev. If cxlr_dax1 and
> cxled1 are later torn down while cxlr_dax0 remains active, the second
> dc_extent is not torn down and retains a dangling dc_extent->cxled pointer.
>
> Should cxlr_add_extent() (or cxl_validate_group()) also verify that all
> extents in the group resolve to the same cxlr_dax region?

Fixed in v2: cxlr_add_extent(), now tag_group_insert_extent(), refuses
an extent whose region differs from its group's, and the group is
refused whole.  Keeping a group in one region is a Linux choice (the
spec confines it only to one DC partition): a group backs one DAX
device of one dax_region.  The changelog and cxl-driver.rst say so.

Thanks,
Anisa
```

## Re: [PATCH v1 11/14] cxl/extent: Handle DC Release Capacity events

```
On Wed, 04 Nov 2026 23:28:20 +0000, sashiko-bot@kernel.org wrote:
> Thank you for your contribution! Sashiko AI review found 4 potential issue(s) to consider:
> - [High] cxl/extent: missing end < start range check in cxl_resolve_extent()
> - [High] cxl/extent: cxl_resolve_extent() misses overlaps across decoder boundaries
> - [High] cxl/extent: deferred xa_erase() and unpinned group in cxl_rm_pending()
> - [High] cxl/extent: premature capacity release in cxl_rm_pending() during teardown
[...]
[S11]
> [Severity: High]
> What happens in cxl_resolve_extent() if a DCD_RELEASE_CAPACITY event record
> has extent->length == 0, or if start_dpa + le64_to_cpu(extent->length) wraps
> around 64 bits so that dpa_range.end < dpa_range.start?
>
> In cxl_extent_dc_partition(), this case is explicitly checked:
>
> drivers/cxl/core/extent.c:cxl_extent_dc_partition() {
> 	if (ext_range->end < ext_range->start) {
> 		dev_err_ratelimited(dev,
> 				    "DC extent DPA %pra (%pU) has invalid length (firmware bug)\n",
> 				    ext_range, extent->uuid);
> 		return NULL;
> 	}
> }
>
> Because range_overlaps() and range_contains() assume start <= end, an
> inverted dpa_range where both start and end fall inside a host-owned
> dc_extent->dpa_range satisfies both range_overlaps(&dc_extent->dpa_range,
> &dpa_range) and range_contains(&dc_extent->dpa_range, &dpa_range), tearing
> down a live tag group if the tag matches.
>
> Conversely, if dpa_range.end wraps below dc_extent->dpa_range.start,
> range_overlaps() evaluates to false and cxl_resolve_extent() returns -ENXIO,
> causing cxl_rm_pending() to queue the malformed extent onto acks and send it
> in CXL_MBOX_OP_RELEASE_DC. Should cxl_resolve_extent() reject
> dpa_range.end < dpa_range.start before checking for overlaps?

In v2 cxl_resolve_extent() refuses a zero-length or wrapped record
with -EINVAL before it looks for overlaps, and cxl_rm_pending() holds
it for retry, neither resolved nor acknowledged.

[...]
[S12]
> > +	cxlr = cxl_dpa_to_region(cxlmd, start_dpa, &cxled);
> > +	if (!cxlr)
> > +		return -ENXIO;
> > +
> > +	cxlr_dax = cxlr->cxlr_dax;
> > +	if (!cxlr_dax)
> > +		return -ENXIO;
>
> [Severity: High]
> Can a Release Capacity extent whose start_dpa lies outside a decoder (or in a
> preceding endpoint decoder) while dpa_range.end extends into a decoder and
> overlaps a host-owned dc_extent be misclassified as -ENXIO here?
>
> cxl_dpa_to_region(cxlmd, start_dpa, &cxled) only checks which endpoint
> decoder contains the single address start_dpa, and the xarray walk below only
> inspects extents where dc_extent->cxled == cxled without verifying that
> dpa_range is contained within cxled->dpa_res.
>
> If start_dpa is in an unmapped DPA gap before cxled->dpa_res->start (or in an
> earlier decoder on cxlmd) and dpa_range.end overlaps a live dc_extent in a
> subsequent decoder, cxl_resolve_extent() returns -ENXIO instead of -EINVAL.
> The first loop in cxl_rm_pending() then moves the extent onto acks and sends
> CXL_MBOX_OP_RELEASE_DC for the range while the host still owns the
> overlapping capacity.

In v2 the lookup runs range_overlaps() over every group of the memdev,
so such a record gets -EINVAL and is held.

[...]
[S13]
> [Severity: High]
> Could a transient kobject/sysfs reference on a member dc_extent->dev cause
> cxl_resolve_extent() and cxl_rm_pending() to see already-unregistered
> siblings or trigger a use-after-free on struct cxl_dc_tag_group?
>
> When a tag group is torn down via rm_tag_group() -> unregister_tag_group(),
> unregister_tag_group() calls device_unregister(&dc_extent->dev) on each
> member, while the xarray removals and group->nr_extents-- happen in the
> device release callback:
>
> drivers/cxl/core/extent.c:dc_extent_release() {
> 	group = dc_extent->group;
> 	xa_erase(&group->cxlr_dax->dc_extents, dc_extent->dev.id);
> 	xa_erase(&group->dc_extents, dc_extent->seq_num);
> 	group->nr_extents--;
> 	if (!group->nr_extents)
> 		free_tag_group(group);
> 	kfree_rcu(dc_extent, rcu);
> }
>
> If a sysfs reader or udev holds a temporary reference on a sibling
> dc_extent->dev when device_unregister() runs, dc_extent_release() is delayed:
>
> 1. The sibling dc_extent remains in cxlr_dax->dc_extents, so when the second
>    loop in cxl_rm_pending() resolves the next sibling in the release chain,
>    cxl_resolve_extent() returns 0 instead of -ENXIO.
>
> 2. When the external reference to dc_extent->dev is later dropped on another
>    CPU via put_device(), dc_extent_release() decrements the non-atomic
>    group->nr_extents without synchronization and frees group via
>    free_tag_group() -> put_device(&group->dev) -> dc_tag_group_release() ->
>    kfree(group) without RCU deferral, while cxl_resolve_extent() reads
>    dc_extent->group->uuid under RCU and returns an unpinned dc_extent->group
>    pointer.

The teardown is synchronous in v2; the lookup runs under
cxl_rwsem.region read, teardown under write.

[...]
[S14]
> > +	/* Untracked first, before a teardown below makes a sibling look untracked */
> > +	list_for_each_entry_safe(pos, tmp, pending, list) {
> > +		struct cxl_dc_tag_group *group;
> > +		struct cxl_region *cxlr;
> > +
> > +		if (cxl_resolve_extent(mds, pos->extent, &cxlr, &group) != -ENXIO)
> > +			continue;
> > +		list_move_tail(&pos->list, &acks);
> > +		cnt++;
> > +	}
>
> [Severity: High]
> If cxl_rm_pending() runs concurrently with region teardown, can this first
> pass prematurely acknowledge a release before DAX teardown and CPU cache
> invalidation complete?
>
> During region teardown, cxlr_dax_unregister() clears cxlr->cxlr_dax and drops
> cxl_rwsem.region before unbinding the DAX region driver:
>
> drivers/cxl/core/region_dax.c:cxlr_dax_unregister() {
> 	cxlr_dax_unpublish(cxlr_dax);
> 	/* Unbind first: the driver's teardown empties untagged and the groups */
> 	device_release_driver(&cxlr_dax->dev);
> 	...
> }
>
> If cxl_rm_pending() acquires cxl_rwsem.region after cxlr_dax_unpublish() sets
> cxlr->cxlr_dax = NULL (or after __cxl_decoder_detach() clears
> cxled->cxld.region = NULL) but before device_release_driver(&cxlr_dax->dev)
> finishes running dc_tag_group_teardown(), cxl_resolve_extent() sees
> !cxlr_dax (or !cxlr) and returns -ENXIO.
>
> Because this loop treats -ENXIO as untracked capacity, cxl_rm_pending()
> queues the extent onto acks and sends CXL_MBOX_OP_RELEASE_DC immediately
> (bypassing the !rm_tag_group(group) check in cxl_release_tag_group()), before
> child DAX devices are torn down and before cxl_region_invalidate_memregion()
> flushes CPU caches, and dc_tag_group_teardown() will then send a second
> CXL_MBOX_OP_RELEASE_DC for the same group.

In v2 groups are found on the host-wide list, not through
cxlr->cxlr_dax.
[see the reply to Richard Cheng]

Thanks,
Anisa
```

## Re: [PATCH v1 12/14] cxl/region: Read existing extents on region creation

```
On Wed, 04 Nov 2026 23:36:43 +0000, sashiko-bot@kernel.org wrote:
> Thank you for your contribution! Sashiko AI review found 4 potential issue(s) to consider:
> - [High] cxl/mbox: per-extent DPA filtering in cxl_read_extent_list() splits tag groups
> - [High] cxl/mbox: cxl_release_recovered() releases already-onlined DPA capacity
> - [High] cxl/region: race in cxl_region_add_existing_extents() on concurrent detach
> - [Medium] cxl/mbox: missing end < start check before range_contains() in extent scan
[...]
[S16]
> [Severity: High]
> Could calling cxl_release_recovered() on all validation and realization
> failures release DPA capacity that is already online on the host?
>
> During recovery (existing == true), cxl_add_pending() processes groups
> sequentially and onlines valid groups into cxlr_dax->dc_extents. If the
> device's extent list contains a subsequent group whose tag is already
> committed (cxl_tag_already_committed() returning true in
> cxl_validate_group()) or whose extent DPA range duplicates or overlaps an
> already-onlined dc_extent:
>
> drivers/cxl/core/extent.c:cxl_add_extent() {
> 	...
> 	switch (cxlr_dax_classify_extent(cxlr_dax, cxled, &ext_range)) {
> 	case CXL_EXT_DUPLICATE:
> 		...
> 		return -EEXIST;
> 	case CXL_EXT_OVERLAP:
> 		return -ENXIO;
> 	case CXL_EXT_NEW:
> 		break;
> 	}
> }
>
> both error paths invoke cxl_release_recovered(), which sends
> CXL_MBOX_OP_RELEASE_DC for every extent in the failing group. Wouldn't that
> release physical capacity on the device that backs an active, already-onlined
> dc_extent on the host?

This cannot happen for the region being probed (unbind returned
every group; adds are gated until the scan ends).  For the cases that
remain, a recovered group that repeats a tag or a range the host holds
is now dropped with an error instead of being released back.
[note (14 Dec, r21): the fresh sweep's #21, a device that reuses a tag after a failed release, ends in the same drop: cxl_tag_online() refuses the recovered group before any extent is built, and err_discard does not release a group refused with -EBUSY/-EEXIST (mbox.c cxl_build_tag_group()).  The Release DC is left for groups whose tag is online nowhere, where it is correct.]

[...]
[S18]
> [Severity: Medium]
> What happens in cxl_read_extent_list() if the device returns a malformed
> extent where extent->length is 0 or start_dpa + length - 1 wraps around u64
> such that ext_range.end < ext_range.start?
>
> Because range_contains(r1, r2) only checks r1->start <= r2->start &&
> r1->end >= r2->end, cxl_extent_dc_partition() explicitly guards against
> ext_range->end < ext_range->start before calling range_contains(). Without a
> similar check here, an extent with ext_range.start >= dpa_range->start (even
> in a higher DPA partition) and a wrapped ext_range.end <= dpa_range->end
> passes range_contains(dpa_range, &ext_range) and is staged onto existing.
>
> If that malformed extent carries a UUID matching a valid tag group on this
> region, extract_tag_group() will merge it into that group in
> cxl_add_pending(), causing cxl_validate_group() to fail and
> cxl_release_recovered() to release the entire valid group via
> CXL_MBOX_OP_RELEASE_DC. Should cxl_read_extent_list() check
> ext_range.end < ext_range.start before calling range_contains()?

Handled by cxl_validate_extent() when the recovered extent is built:
the zero or wrapped length is refused as -EINVAL and the group it
belongs to is released back whole.  An extent outside the decoder's
range is built only if it shares a tag with one inside it; the rest are
dropped unread.

[S15]
> [Severity: High]
> Also in cxl_read_extent_list(), can filtering individual extents by
> dpa_range before assembling tag groups split a multi-extent tag group that
> spans or straddles the endpoint decoder's DPA boundary?
>
> When cxl_read_extent_list() skips individual extents with
> !range_contains(dpa_range, &ext_range), only the in-range subset of extents
> is staged onto existing. When __cxl_process_extent_list() subsequently calls
> cxl_add_pending(mds, &existing, true), extract_tag_group() forms each group
> from only that pre-filtered subset:
>
> 1. For a non-shareable group (or a shareable group whose in-range extents
>    happen to carry shared_extn_seq 0..k-1), cxl_validate_group() and
>    cxl_realize_group() will succeed and online a truncated tag group,
>    committing the tag UUID host-wide so the remaining extents cannot be added
>    elsewhere.
> 2. For a shareable group whose in-range subset is missing earlier sequence
>    numbers, cxl_check_group_seq() fails and cxl_release_recovered() sends
>    CXL_MBOX_OP_RELEASE_DC for only the in-range subset, violating CXL r4.0
>    Section 8.2.10.9.9.4 which requires shared tag groups to be released as a
>    whole.
>
> Should all extents be staged first (or grouped by tag first) so that a tag
> group only partially contained in dpa_range is detected as a whole?

In v2 a tag group is recovered whole (the rest of the group is pulled
in from outside the decoder range); a partial-overlap extent fails
validation and the whole group is released back, as is a group whose
extents resolve to two regions, which the add path refuses (a Linux
choice, documented in cxl-driver.rst).

[...]
[S17]
> [Severity: High]
> Can a concurrent region detach or reset while cxl_dax_region_probe() runs
> cause cxl_region_add_existing_extents() to race with decoder reuse, memdev
> teardown, or cache invalidation?
>
> In cxl_decoder_detach(), __cxl_decoder_detach() runs under cxl_rwsem.region
> write lock, disables the decoder, and clears cxled->cxld.region = NULL and
> p->targets[0] = NULL before dropping cxl_rwsem.region and calling
> device_release_driver(&detach->dev) -> cxlr_dax_unregister(), which waits on
> device_lock(&cxlr_dax->dev) for cxl_dax_region_probe() to finish. Because
> cxl_region_add_existing_extents() passes only cxled to
> cxl_process_extent_list() and runs without cxl_rwsem.region held across the
> scan, it looks like several races can occur once __cxl_decoder_detach()
> drops cxl_rwsem.region:
>
> 1. If cxled is reattached to a new region (cxlr2 / cxlr_dax2) while the old
>    cxlr_dax1 probe is in cxl_read_extent_list(), cxl_add_pending() ->
>    cxl_realize_group() -> cxl_add_extent() -> cxl_validate_extent() resolves
>    start_dpa via cxl_dpa_to_region(cxlmd, start_dpa, &cxled) to cxlr_dax2
>    without checking that cxlr->cxlr_dax == cxlr_dax1. Because existing is
>    true, cxl_validate_extent() bypasses the extents_scanned gate and
>    online_tag_group() attaches devres actions to cxlr_dax2->dev before
>    cxlr_dax2 has probed, causing really_probe() on cxlr_dax2 to fail with
>    -EBUSY ("Resources present before probing") and leak the tag groups.
> 2. Similarly, cxled->dpa_res can be freed and reallocated to a different DPA
>    range via cxl_dpa_free() / cxl_dpa_alloc() before
>    __cxl_process_extent_list() (or one of its -EAGAIN retries) reads
>    cxled->dpa_res under cxl_rwsem.dpa, causing it to scan and release
>    extents in the new DPA range via cxl_release_recovered().
> 3. Once detach_target() clears cxled->cxld.region = NULL, a concurrent
>    memdev/PCI unbind running cxld_unregister() -> cxl_decoder_detach() sees
>    cxled->cxld.region == NULL and returns NULL without waiting for
>    cxlr_dax1's probe. Holding get_device(&cxled->cxld.dev) only pins the
>    decoder device, not cxlmd->cxlds, which cxl_memdev_shutdown() sets to
>    NULL before cxl_pci devres frees mds while cxl_process_extent_list() is
>    dereferencing cxled_to_mds(cxled).
> 4. During commit_store() reset (or cxl_decoder_detach()),
>    cxlr_dax_unpublish() clears cxlr->cxlr_dax = NULL before waiting for
>    cxl_dax_region_probe() (and in commit_store(), before
>    cxl_region_decode_reset() invalidates CPU caches). When the in-flight
>    scan sees !cxlr->cxlr_dax, cxl_validate_extent() returns -ENXIO and
>    cxl_realize_group() calls cxl_release_recovered(), sending
>    CXL_MBOX_OP_RELEASE_DC while CPU caches may still hold dirty lines or
>    before the region teardown has finished.
>
> Should cxl_region_add_existing_extents() pass cxlr_dax into the scan, verify
> under cxl_rwsem.region and cxl_rwsem.dpa that cxled->cxld.region ==
> cxlr_dax->cxlr and cxlr->cxlr_dax == cxlr_dax, and avoid calling
> cxl_release_recovered() when aborting due to a concurrent detach/unpublish?

In v2 the region and DPA read locks are held from the list read
through online; the decoder is the dax region's pinned reference;
-ENXIO if it left the region.

Thanks,
Anisa
```

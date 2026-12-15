# Sashiko review r21f: findings

Generated 2026-12-15 01:15 UTC from the sashiko logs `/tmp/claude-0/s/907188311055/scratchpad/sashiko-run/cxl-r21f.log`, `/tmp/claude-0/s/907188311055/scratchpad/sashiko-run/dax-r21f.log`. All wording below is the tool's own; titles come from the tool's "Findings" summary, explanations and quoted context from its "Inline Review", in inline-review order. "Location" is derived mechanically by matching the quoted context against the commit diff.

| Half | Range | Patches | Exit code | Critical | High | Medium | Low | Findings in inline review |
|---|---|---|---|---|---|---|---|---|
| CXL | `6628e7d4c6..cxl-half-r21f` | 20 | 0 | 0 | 0 | 15 | 26 | 41 |
| DAX | `cxl-half-r21f..squashed-r21f` | 9 | 0 | 0 | 0 | 5 | 8 | 13 |


## CXL half: `6628e7d4c6..cxl-half-r21f` (20 patches, exit 0)

Tool token line: `Tokens: 55299289 in / 1498179 out / 42035550 cached`

### Tool summary (verbatim)

```
  Critical: 0  High: 0  Medium: 15  Low: 26

  --- Patch [1] cxl/core: Return endpoint decoder information from region search ---
  [Low] cxl: cxl_dpa_to_region() cxled out-param lacks lifetime/locking doc

  --- Patch [4] cxl/mem: Introduce DC event handlers ---
  [Medium] cxl/mem: cxl_handle_dcd_event_records() panics on any Forced Capacity Release record
  [Low] cxl/mem: cxl_drop_dc_chain() splits an in-flight DC chain on memdev unbind
  [Medium] cxl/mem: handle_dcd_chain_event() stages DC records while cxl_mem is unbound
  [Low] cxl/mem: handle_dcd_chain_event() stages More-chained DC records with no length cap

  --- Patch [5] cxl/extent: Handle DC Add Capacity events ---
  [Medium] cxl: cxl_dax_region_release_groups() holds global cxl_rwsem.region write across mailbox I/O
  [Low] cxl: cxl_dax_region_release_groups() rescans host-wide cxl_dc_groups per group
  [Low] cxl/extent: quadratic overlap scan in cxlr_dax_classify_extent() under global locks
  [Medium] cxl/extent: dc_extent_build() mixes normalized endpoint HPA with region SPA base
  [Medium] cxl/mbox: cxl_add_pending() discards groups already accepted by earlier More-chained response chunks

  --- Patch [6] cxl/mem: Drop misaligned DCD extent groups ---
  [Low] cxl/extent: cxl_validate_extent() duplicates the DPA-to-HPA translation in dc_extent_build()

  --- Patch [9] cxl/extent: Enforce cross-region tag uniqueness ---
  [Low] cxl/extent: same tag-refusal warning added twice, extra warning in cxl_online_group()

  --- Patch [10] cxl/extent: Handle DC Release Capacity events ---
  [Medium] cxl: mbox.c calls cxl_region_invalidate_memregion() with no !CONFIG_CXL_REGION stub
  [Medium] cxl/extent: cxl_rm_pending() puts untracked acks in the same Release DC as torn-down groups

  --- Patch [11] cxl/region: Read existing extents on cxl_dax region probe ---
  [Low] cxl/mbox: cxl_read_extent_list() rescans the whole outside list per recovered extent
  [Low] cxl/mbox: cxl_build_tag_group() drops self-overlapping recovered group without Release DC
  [Medium] cxl/mbox: cxl_build_tag_group() strands recovered capacity on a host-wide tag hit
  [Medium] cxl/mbox: recovered DC extents released without cxl_region_invalidate_memregion()
  [Medium] cxl/dax: cxl_dax_region_probe() releases recovered extents if seed dax creation fails

  --- Patch [13] cxl/mem: Read the extent list when the DC event log overflows ---
  [Medium] cxl/mem: overflow chain abort deferred to cxl_dc_resync() lets a broken DC chain close
  [Medium] cxl/mem: cxl_dc_resync() drops the resync for good if the extent list read fails
  [Low] cxl/extent: cxl_unlisted_group() does an O(E*L) scan under global cxl_dc_group_lock

  --- Patch [15] cxl/mem: Expose dynamic ram 1 partition in sysfs ---
  [Low] cxl: cxl_dcd_dsmas_missing() refresh duplicates cxl_endpoint_parse_cdat() refresh
  [Low] cxl/pci: memdev lock does not serialize cxl_memdev_update_perf() with endpoint port bind

  --- Patch [19] tools/testing/cxl: Make event logs dynamic ---
  [Medium] cxl/test: mes_del_event() indexes log->events[] with unchecked clear handles
  [Low] cxl/test: mock_clear_event() no longer rejects over-clear; test coverage lost
  [Medium] cxl/test: mock_clear_event() indexes log->events[] with unchecked handles

  --- Patch [20] tools/testing/cxl: Add DC Regions to mock mem data ---
  [Low] cxl/test: cxl_mock_mem_probe() ignores cxl_configure_dcd() failure, DCD stays forced on
  [Low] cxl/test: cxl_extent_data.shared is never read; dc_inject_shared_extent is a no-op alias
  [Low] cxl/test: undisclosed serial change and shareable fixture on memdev 0
  [Low] cxl/test: mock_add_dc_response() commits earlier extents when a later entry fails
  [Low] cxl/test: dc_accept_extent() returns -ENOMEM for an extent never offered
  [Medium] cxl/test: dc_force_del_extent attribute makes the host panic()
  [Low] cxl/test: offer_seq assigned apart from event queueing in mark_extent_sent()
  [Low] cxl/test: pre_ext_info and dcd_event_rec_template missing static
  [Low] cxl/test: __dc_inject_extent_store() logs an add for an extent deleted concurrently
  [Low] cxl/test: mark_extent_sent() swallows an xa_insert failure; duplicate offer sent
  [Low] cxl/test: failed log_dc_event() leaves extent stuck in dc_sent_extents
  [Low] cxl/test: dc_response_out_of_order() rejects host's shared_extn_seq sorted Add-DC response
  [Low] cxl/test: dc_lose_extent_store() overflow bump can be cleared before host sees it
  [Low] cxl/test: mock DC mailbox handlers use payload_in without checking size_in
```

### Findings (inline-review order)

#### CXL #1: Patch [1] cxl/core: Return endpoint decoder information from region search

- Severity: **Low**
- Title: cxl: cxl_dpa_to_region() cxled out-param lacks lifetime/locking doc
- Commit: 0c617b38c0c374b34c521b536118d6ec99d80143
- Location: drivers/cxl/core/region.c:3079-3089 (in __cxl_dpa_to_region())
- Hunk: `@@ -3078,15 +3079,21 @@ static int __cxl_dpa_to_region(struct device *dev, void *arg)`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/region.c b/drivers/cxl/core/region.c
> index a048bd5c0..f4a9839c7 100644
> --- a/drivers/cxl/core/region.c
> +++ b/drivers/cxl/core/region.c
[ ... ]
> @@ -3078,15 +3079,21 @@ static int __cxl_dpa_to_region(struct device *dev, void *arg)
>  			dev_name(dev));
> 
>  	ctx->cxlr = cxlr;
> +	ctx->cxled = cxled;
> 
>  	return 1;
>  }
> 
> -struct cxl_region *cxl_dpa_to_region(const struct cxl_memdev *cxlmd, u64 dpa)
> +/* @cxled receives the decoder mapping @dpa, if any, even with no region. */
> +struct cxl_region *cxl_dpa_to_region(const struct cxl_memdev *cxlmd, u64 dpa,
> +				     struct cxl_endpoint_decoder **cxled)
```

- Explanation (verbatim):

```
This isn't a bug, but should this comment also say how long *cxled stays
valid?

__cxl_dpa_to_region() stores the decoder during device_for_each_child()
without taking get_device(). The returned pointer is therefore borrowed.
It is only valid while the caller holds cxl_rwsem.region and
cxl_rwsem.dpa. Nothing on cxl_dpa_to_region() says this. The region lock
is checked only indirectly, by the lockdep_assert_held() in
cxl_num_decoders_committed().

Later in the series, the DC extent code in drivers/cxl/core/extent.c is
the only caller that passes a non-NULL pointer. It documents the locking
requirement at its own call site, not on this function.
```

#### CXL #2: Patch [4] cxl/mem: Introduce DC event handlers

- Severity: **Low**
- Title: cxl/mem: cxl_drop_dc_chain() splits an in-flight DC chain on memdev unbind
- Commit: f585f45029ed2c21e340ca18eb18e95a0dd6c3fc
- Location: drivers/cxl/core/mbox.c:1244-1255 (in cxl_drop_dc_chain())
- Hunk: `@@ -1100,6 +1103,262 @@ static int cxl_clear_event_record(struct cxl_memdev_state *mds,`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index 13a68f5ce..96d51a22a 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
[ ... ]
> @@ -1100,6 +1103,262 @@ static int cxl_clear_event_record(struct cxl_memdev_state *mds,
[ ... ]
> +static void clear_pending_extents(void *_mds)
> +{
> +	struct cxl_memdev_state *mds = _mds;
> +	struct cxl_extent_list_node *pos, *tmp;
> +
> +	list_for_each_entry_safe(pos, tmp, &mds->dc_chain.pending_extents, list)
> +		delete_extent_node(pos);
> +	mds->dc_chain.discard = false;
> +}
[ ... ]
> +/*
> + * Drop a chain left open when the memdev driver detaches (unbind, reset
> + * recovery): the device may no longer know it, and a rebind must not flush it.
> + */
> +void cxl_drop_dc_chain(void *_mds)
> +{
> +	struct cxl_memdev_state *mds = _mds;
> +
> +	if (!list_empty(&mds->dc_chain.pending_extents) ||
> +	    mds->dc_chain.discard)
> +		cxl_dc_chain_abort(mds);
> +}
```

- Explanation (verbatim):

```
Can a plain cxl_mem unbind split a chain that is still in flight?

The event IRQ belongs to cxl_pci, so cxl_event_thread() keeps draining
the DC log after cxl_mem unbinds. handle_dcd_chain_event() takes the
device lock separately for each record, so the unbind can land between
two records of one chain:

cxl_event_thread()                    sysfs unbind of cxl_mem
handle_dcd_chain_event() rec 1, More=1
  stage extent, return
                                      cxl_drop_dc_chain()
                                        cxl_dc_chain_abort()
                                          empty Add DC Response
                                          clear_pending_extents()
                                            discard = false
handle_dcd_chain_event() rec 2, More=0
  list empty, !discard: new chain
  cxl_send_dc_response()
                                      <-- second response, same op

The device gets an extra Add DC Response for an operation that was
already answered. For a release chain, it gets a Release DC that lists
only the tail of the tag group. The commit message drops a failed chain
at its closing record so that the rest of the group is not taken for a
new chain. This path reintroduces exactly that behaviour, and the
device has not forgotten the chain because cxl_pci is still bound.
```

#### CXL #3: Patch [4] cxl/mem: Introduce DC event handlers

- Severity: **Medium**
- Title: cxl/mem: handle_dcd_chain_event() stages DC records while cxl_mem is unbound
- Commit: f585f45029ed2c21e340ca18eb18e95a0dd6c3fc
- Location: drivers/cxl/core/mbox.c:1270-1288 (in handle_dcd_chain_event())
- Hunk: `@@ -1100,6 +1103,262 @@ static int cxl_clear_event_record(struct cxl_memdev_state *mds,`
- Quoted context (as printed by the tool):

```
> +
> +static int stage_pending_extent(struct list_head *pending,
> +				struct cxl_extent *to_add)
> +{
[ ... ]
> +static int handle_dcd_chain_event(struct cxl_memdev_state *mds,
> +				  struct cxl_event_dcd *event)
> +{
> +	struct cxl_dc_event_chain *chain = &mds->dc_chain;
> +	struct device *dev = mds->cxlds.dev;
> +	LIST_HEAD(none);
> +	int rc;
> +
> +	/*
> +	 * Hold the memdev's device lock so that an Add or Release chain
> +	 * cannot race the memdev driver's unbind, which tears down the
> +	 * endpoint the extents resolve through and drops the open chain
> +	 * (cxl_drop_dc_chain()).
> +	 */
> +	guard(device)(&mds->cxlds.cxlmd->dev);
> +
> +	/* Chained records share one event type (CXL r4.0 Table 8-229) */
> +	if (list_empty(&chain->pending_extents) && !chain->discard) {
> +		chain->event_type = event->event_type;
```

- Explanation (verbatim):

```
Does this need to check cxlmd->dev.driver after taking the lock?

The lock orders this function against the unbind, but a record handled
after the unbind still opens a new chain. No devres action exists to
drop it, and cxl_mem_probe() does not clear it. With AER recovery:

cxl_event_thread()                    AER recovery
                                      cxl_error_detected()
handle_dcd_chain_event() More=1
  guard(device)  <-- waits
                                        device_release_driver()
                                          cxl_drop_dc_chain()
  stage extent, return 0
                                      cxl_slot_reset()
                                        device_attach()
                                          cxl_mem_probe()
                                      <-- stale extent kept

The pre-reset extent then merges into the device's next chain of the
same type, and the host responds to the merged list at its More=0
record. A Release DC can then name an extent that belongs to no current
device operation, so the device can reject the real release. This is
the case the commit message says a later bind must not flush.

Skipping or dropping records when no driver is bound would avoid this.
So would clearing the chain in cxl_mem_probe().
```

#### CXL #4: Patch [4] cxl/mem: Introduce DC event handlers

- Severity: **Low**
- Title: cxl/mem: handle_dcd_chain_event() stages More-chained DC records with no length cap
- Commit: f585f45029ed2c21e340ca18eb18e95a0dd6c3fc
- Location: drivers/cxl/core/mbox.c:1297-1309 (in handle_dcd_chain_event())
- Hunk: `@@ -1100,6 +1103,262 @@ static int cxl_clear_event_record(struct cxl_memdev_state *mds,`
- Quoted context (as printed by the tool):

```
> +	/*
> +	 * A record failed to stage, so its tag group is incomplete and the
> +	 * host cannot tell which one.  Refuse the whole chain at its closing
> +	 * record.
> +	 */
> +	if (chain->discard ||
> +	    stage_pending_extent(&chain->pending_extents, &event->extent))
> +		chain->discard = true;
> +
> +	if (event->flags & CXL_DCD_EVENT_MORE) {
> +		dev_dbg(dev, "more bit set; delay processing of extent\n");
> +		return 0;
> +	}
```

- Explanation (verbatim):

```
Is there any limit on how many records an open chain can stage?

Each More=1 record allocates one cxl_extent_list_node. The node stays
on pending_extents until a More=0 record arrives. A non-conforming
device that never closes a chain makes the event thread keep
allocating, because cxl_mem_get_records_log() keeps issuing
Get/Clear Event Records cycles. Capping the chain, for example against
num_avail_extents or a fixed maximum, and dropping it when the cap is
reached would bound this.
```

#### CXL #5: Patch [4] cxl/mem: Introduce DC event handlers

- Severity: **Medium**
- Title: cxl/mem: cxl_handle_dcd_event_records() panics on any Forced Capacity Release record
- Commit: f585f45029ed2c21e340ca18eb18e95a0dd6c3fc
- Location: drivers/cxl/core/mbox.c:1342-1348 (in cxl_handle_dcd_event_records())
- Hunk: `@@ -1100,6 +1103,262 @@ static int cxl_clear_event_record(struct cxl_memdev_state *mds,`
- Quoted context (as printed by the tool):

```
> +	switch (event->event_type) {
> +	case DCD_ADD_CAPACITY:
> +	case DCD_RELEASE_CAPACITY:
> +		rc = handle_dcd_chain_event(mds, event);
> +		break;
> +	case DCD_FORCED_CAPACITY_RELEASE:
> +		panic("%s: DC capacity forcibly released\n", dev_name(dev));
```

- Explanation (verbatim):

```
Should a Forced Capacity Release panic the host when no DC capacity can
be in use?

This patch refuses every Add chain with an empty response, so the host
never accepts any extent. The commit message's reason for the panic is
that the capacity may have been in use, and that cannot be true here.

cxl_event_config() now drains the DC log during cxl_pci probe. A
forced-release record already in the log therefore panics the host at
boot, before any region exists. The panic also runs before
cxl_clear_event_record(), so the record is never cleared.

The panic is still unconditional at the end of the series. There it
should only fire when the released range overlaps capacity the host
has accepted, the same check the series' overflow path makes before
it panics.
```

#### CXL #6: Patch [5] cxl/extent: Handle DC Add Capacity events

- Severity: **Low**
- Title: cxl/extent: quadratic overlap scan in cxlr_dax_classify_extent() under global locks
- Commit: 3af21699104d28f590da6bd7bf94879436dcd116
- Location: drivers/cxl/core/extent.c:223-255 (in cxlr_dax_classify_extent())
- Hunk: `@@ -0,0 +1,538 @@`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/extent.c b/drivers/cxl/core/extent.c
> new file mode 100644
> index 000000000..ab234e61d
> --- /dev/null
> +++ b/drivers/cxl/core/extent.c
> @@ -0,0 +1,538 @@
[ ... ]
> +static enum cxl_extent_class
> +cxlr_dax_classify_extent(struct cxl_memdev_state *mds,
> +			 struct cxl_dax_region *cxlr_dax,
> +			 const struct range *ext_range)
> +{
> +	struct cxl_dc_event_chain *chain = &mds->dc_chain;
> +	enum cxl_extent_class class;
> +	struct cxl_dc_tag_group *group;
> +
> +	if (chain->group) {
> +		class = tag_group_classify_extent(chain->group, ext_range);
> +		if (class != CXL_EXT_NEW)
> +			return class;
> +	}
> +
> +	list_for_each_entry(group, &chain->tag_groups, pending_online) {
> +		if (group->cxlr_dax != cxlr_dax)
> +			continue;
> +		class = tag_group_classify_extent(group, ext_range);
> +		if (class != CXL_EXT_NEW)
> +			return class;
> +	}
> +
> +	guard(mutex)(&cxl_dc_group_lock);
> +	list_for_each_entry(group, &cxl_dc_groups, node) {
> +		if (group->cxlr_dax != cxlr_dax)
> +			continue;
> +		class = tag_group_classify_extent(group, ext_range);
> +		if (class != CXL_EXT_NEW)
> +			return class;
> +	}
> +	return CXL_EXT_NEW;
> +}
```

- Explanation (verbatim):

```
Can a large tag group hold the global CXL rwsems for a long time here?

Each new extent is compared linearly against every member of the group
under construction, then the chain's pending groups, then every online
group on the host under cxl_dc_group_lock.  Building one group of n
extents is O(n^2), and the only cap is the U16_MAX + 1 check in
cxl_build_tag_group(), so the largest allowed group is around 2e9 range
comparisons.

handle_dcd_chain_event() runs all of this with cxl_rwsem.region and
cxl_rwsem.dpa held for read, so region create, commit and teardown and
DPA allocation on every CXL device wait for it.  extract_tag_group() also
rescans the pending list once per distinct tag.

A DPA-indexed lookup (an interval tree, or an xarray keyed by DPA) would
avoid the linear walks.
```

#### CXL #7: Patch [5] cxl/extent: Handle DC Add Capacity events

- Severity: **Medium**
- Title: cxl/extent: dc_extent_build() mixes normalized endpoint HPA with region SPA base
- Commit: 3af21699104d28f590da6bd7bf94879436dcd116
- Location: drivers/cxl/core/extent.c:261-276 (in dc_extent_build())
- Hunk: `@@ -0,0 +1,538 @@`
- Quoted context (as printed by the tool):

```
> +static struct cxl_dc_extent *
> +dc_extent_build(struct cxl_endpoint_decoder *cxled,
> +		struct cxl_dax_region *cxlr_dax,
> +		struct cxl_extent *extent,
> +		const struct range *ext_range, u16 seq_num)
> +{
> +	resource_size_t dpa_offset = ext_range->start - cxled->dpa_res->start;
> +	resource_size_t hpa = cxled->cxld.hpa_range.start + dpa_offset;
> +	struct cxl_dc_extent *dc_extent;
> +
> +	dc_extent = kzalloc_obj(*dc_extent);
> +	if (!dc_extent)
> +		return ERR_PTR(-ENOMEM);
> +
> +	dc_extent->dpa_range = *ext_range;
> +	dc_extent->hpa_range.start = hpa - cxlr_dax->hpa_range.start;
```

- Explanation (verbatim):

```
Does this underflow when the region uses normalized addressing?

With PRM address translation, cxl_prm_setup_root() translates only
ctx->hpa_range to SPA.  The endpoint decoder's cxld.hpa_range stays
normalized (equal to dpa_res->start).  For an auto-discovered region, the
CXL_REGION_F_AUTO branch of cxl_region_attach() returns before it
rewrites cxled->cxld.hpa_range from p->res.  construct_region() accepts a
DYNAMIC_RAM partition in that mode as long as the translated ways is 1.

cxlr_dax->hpa_range.start is then the SPA p->res->start, so a normalized
address minus an SPA base gives a huge offset outside the dax region.
Later patches expose that offset in sysfs and use it to carve DAX ranges.

cxl_dpa_to_hpa() already returns ULLONG_MAX when
CXL_REGION_F_NORMALIZED_ADDRESSING is set.  For a non-interleaved DC
region the region-relative offset could be derived from the DPA offset
alone, without cxld.hpa_range.
```

#### CXL #8: Patch [5] cxl/extent: Handle DC Add Capacity events

- Severity: **Medium**
- Title: cxl: cxl_dax_region_release_groups() holds global cxl_rwsem.region write across mailbox I/O
- Commit: 3af21699104d28f590da6bd7bf94879436dcd116
- Location: drivers/cxl/core/extent.c:454-477 (in cxl_dax_region_release_groups())
- Hunk: `@@ -0,0 +1,538 @@`
- Quoted context (as printed by the tool):

```
> +void cxl_dax_region_release_groups(struct cxl_dax_region *cxlr_dax)
> +{
> +	struct cxl_memdev *cxlmd = cxlr_dax->cxlmd;
> +	struct cxl_memdev_state *mds = NULL;
> +	struct cxl_dc_tag_group *group;
> +
> +	/* Lock order: cxl_memdev_rwsem, then cxl_rwsem.region; the scan does the same */
> +	guard(rwsem_read)(&cxl_memdev_rwsem);
> +	guard(rwsem_write)(&cxl_rwsem.region);
> +	group = cxlr_dax_first_group(cxlr_dax);
> +	if (!group)
> +		return;
> +	if (cxlmd->cxlds)
> +		mds = to_cxl_memdev_state(cxlmd->cxlds);
> +	if (!mds)
> +		dev_dbg(&cxlr_dax->dev, "%s gone; dropping its groups unreleased\n",
> +			dev_name(&cxlmd->dev));
> +	cxl_region_invalidate_memregion(cxlr_dax->cxlr);
> +	do {
> +		if (mds)
> +			cxl_send_group_release(mds, group);
> +		cxl_rm_tag_group(group);
> +	} while ((group = cxlr_dax_first_group(cxlr_dax)));
> +}
```

- Explanation (verbatim):

```
Is it necessary to hold cxl_rwsem.region for write across the cache
flush and the mailbox commands?

cxl_region_invalidate_memregion() is wbinvd_on_all_cpus() on x86.  Each
cxl_send_group_release() can send several chained Release DC commands,
and each one waits for the doorbell with a timeout of up to seconds.
Until every group is released, all region sysfs accesses, commits,
decoder attach/detach, poison listing and handle_dcd_chain_event() on
every other memdev are blocked.  cxl_memdev_rwsem held for read also
blocks cxl_memdev_shutdown() on all memdevs.

Before this patch, cxlr_dax_unregister() only called device_unregister().
The write lock keeps the Release DC chain from interleaving with an Add
response, but that ordering only matters per mailbox.  A per-memdev lock
would give the same ordering without stalling the whole subsystem.
```

#### CXL #9: Patch [5] cxl/extent: Handle DC Add Capacity events

- Severity: **Low**
- Title: cxl: cxl_dax_region_release_groups() rescans host-wide cxl_dc_groups per group
- Commit: 3af21699104d28f590da6bd7bf94879436dcd116
- Location: drivers/cxl/core/extent.c:454-477 (in cxl_dax_region_release_groups())
- Hunk: `@@ -0,0 +1,538 @@`
- Quoted context: same as the previous finding (the tool printed this finding directly after the previous one, with no new quote):

```
> +void cxl_dax_region_release_groups(struct cxl_dax_region *cxlr_dax)
> +{
> +	struct cxl_memdev *cxlmd = cxlr_dax->cxlmd;
> +	struct cxl_memdev_state *mds = NULL;
> +	struct cxl_dc_tag_group *group;
> +
> +	/* Lock order: cxl_memdev_rwsem, then cxl_rwsem.region; the scan does the same */
> +	guard(rwsem_read)(&cxl_memdev_rwsem);
> +	guard(rwsem_write)(&cxl_rwsem.region);
> +	group = cxlr_dax_first_group(cxlr_dax);
> +	if (!group)
> +		return;
> +	if (cxlmd->cxlds)
> +		mds = to_cxl_memdev_state(cxlmd->cxlds);
> +	if (!mds)
> +		dev_dbg(&cxlr_dax->dev, "%s gone; dropping its groups unreleased\n",
> +			dev_name(&cxlmd->dev));
> +	cxl_region_invalidate_memregion(cxlr_dax->cxlr);
> +	do {
> +		if (mds)
> +			cxl_send_group_release(mds, group);
> +		cxl_rm_tag_group(group);
> +	} while ((group = cxlr_dax_first_group(cxlr_dax)));
> +}
```

- Explanation (verbatim):

```
The do/while also rescans the host-wide cxl_dc_groups list from the head
through cxlr_dax_first_group() after each group is removed, retaking
cxl_dc_group_lock and skipping other regions' groups each time.  That
makes the drain O(groups in region * groups on host) and lengthens the
write-lock hold above.  Splicing this region's groups onto a local list
in one pass would avoid it.
```

#### CXL #10: Patch [5] cxl/extent: Handle DC Add Capacity events

- Severity: **Medium**
- Title: cxl/mbox: cxl_add_pending() discards groups already accepted by earlier More-chained response chunks
- Commit: 3af21699104d28f590da6bd7bf94879436dcd116
- Location: drivers/cxl/core/mbox.c:1505-1511 (in cxl_add_pending())
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index 96d51a22a..c99a88049 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
[ ... ]
> +static int cxl_add_pending(struct cxl_memdev_state *mds,
> +			   struct list_head *pending)
> +{
[ ... ]
> +	list_splice(&accepted, pending);
> +
> +	rc = cxl_send_dc_response(mds, CXL_MBOX_OP_ADD_DC_RESPONSE, pending);
> +	if (rc) {
> +		discard_chain_groups(chain);
> +		return rc;
> +	}
```

- Explanation (verbatim):

```
If the response is split into More-chained chunks and a later chunk
fails, does this drop groups the device has already accepted?

cxl_send_dc_response() splits the list when it exceeds the mailbox
payload (about 15 extents at the minimum 256-byte payload).  It returns
the error from the first failing send_one_response() and does not say
how many chunks went through.  The series' own device model,
mock_add_dc_response(), accepts every extent of each chunk as it
arrives, including chunks sent with More=1.

discard_chain_groups() then removes those groups without a Release DC.
The device still counts that capacity as the host's, and it is stranded
until a device reset.  cxl_online_group() handles the same situation by
releasing the group.  One fix is for cxl_send_dc_response() to report how
far it got, so the groups that were already sent can be onlined or
released.
```

#### CXL #11: Patch [6] cxl/mem: Drop misaligned DCD extent groups

- Severity: **Low**
- Title: cxl/extent: cxl_validate_extent() duplicates the DPA-to-HPA translation in dc_extent_build()
- Commit: 5f8f2c5d6a2d396d54e02a61653f639cf121306e
- Location: drivers/cxl/core/extent.c:180-187 (in cxl_validate_extent())
- Hunk: `@@ -178,6 +180,18 @@ static int cxl_validate_extent(struct cxl_memdev_state *mds,`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/extent.c b/drivers/cxl/core/extent.c
> index ab234e61d..ed638b942 100644
> --- a/drivers/cxl/core/extent.c
> +++ b/drivers/cxl/core/extent.c
[ ... ]
> @@ -178,6 +180,18 @@ static int cxl_validate_extent(struct cxl_memdev_state *mds,
>  		.start = cxled->dpa_res->start,
>  		.end = cxled->dpa_res->end,
>  	};
> +	/*
> +	 * The dax region maps extents at PMD granularity in HPA.  A DC region
> +	 * is 1-way interleaved, so the DPA offset maps linearly.
> +	 */
> +	hpa = cxled->cxld.hpa_range.start + (start_dpa - cxled->dpa_res->start);
```

- Explanation (verbatim):

```
This isn't a bug, but this duplicates the DPA to HPA translation that
dc_extent_build() already does, and dc_extent_build() is where the
recorded HPA comes from:

drivers/cxl/core/extent.c:dc_extent_build() {
	resource_size_t dpa_offset = ext_range->start - cxled->dpa_res->start;
	resource_size_t hpa = cxled->cxld.hpa_range.start + dpa_offset;
    ...
}

Both copies agree today. Nothing ties the HPA checked here to the HPA
that ends up in dc_extent->hpa_range, though. If a later change adjusts
only one copy (for example an offset for p->cache_size), the check would
validate one address while a different one gets mapped. That brings back
the broken dax_resource case this patch is trying to prevent.

Could the HPA be computed once, either in a small helper used by both
functions or by having cxl_validate_extent() pass it on to
dc_extent_build()?
```

#### CXL #12: Patch [9] cxl/extent: Enforce cross-region tag uniqueness

- Severity: **Low**
- Title: cxl/extent: same tag-refusal warning added twice, extra warning in cxl_online_group()
- Commit: 3625a8ddf201c610b8056c1b5511dd2bc4b89b0b
- Location: drivers/cxl/core/mbox.c:1421-1431 (in cxl_build_tag_group())
- Hunk: `@@ -1421,6 +1421,15 @@ static int cxl_build_tag_group(struct cxl_memdev_state *mds, const uuid_t *tag,`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/extent.c b/drivers/cxl/core/extent.c
> index 4c3ca9d1f..ed1df197c 100644
> --- a/drivers/cxl/core/extent.c
> +++ b/drivers/cxl/core/extent.c
[ ... ]
>  static int register_tag_group(struct cxl_dc_tag_group *group)
>  {
>  	guard(mutex)(&cxl_dc_group_lock);
> +	if (tag_online(&group->uuid)) {
> +		dev_warn_ratelimited(&group->cxlr_dax->dev,
> +				     "Tag %pUb already online on this host; refusing the group\n",
> +				     &group->uuid);
> +		return -EBUSY;
> +	}
>  	list_add_tail(&group->node, &cxl_dc_groups);
>  	return 0;
>  }
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index d92f16a65..1687bfe5a 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
> @@ -1421,6 +1421,15 @@ static int cxl_build_tag_group(struct cxl_memdev_state *mds, const uuid_t *tag,
>  		goto err_discard;
>  	}
> 
> +	/* A tag names one allocation: a repeated one is refused in the response */
> +	if (cxl_tag_online(tag)) {
> +		dev_warn_ratelimited(dev,
> +				     "Tag %pUb already online on this host; refusing the group\n",
> +				     tag);
> +		rc = -EBUSY;
> +		goto err_discard;
> +	}
```

- Explanation (verbatim):

```
This isn't a bug, but the same check and the same warning string are
added twice, here and in register_tag_group(). Could the message live
in one place next to cxl_dc_group_lock, for example in tag_online() or
cxl_tag_online()?

In the race case, one refusal also prints two warnings.
register_tag_group() warns and returns -EBUSY, and then the caller in
cxl_online_group() prints its own warning:

drivers/cxl/core/mbox.c:cxl_online_group() {
    ...
	rc = cxl_online_tag_group(group);
	if (rc) {
		dev_warn(dev, "Tag %pUb: failed to online tag group (%d)\n",
			 &tag, rc);
    ...
}
```

#### CXL #13: Patch [10] cxl/extent: Handle DC Release Capacity events

- Severity: **Medium**
- Title: cxl: mbox.c calls cxl_region_invalidate_memregion() with no !CONFIG_CXL_REGION stub
- Commit: 58aa32aea1b2277119f6a61d635b6ca6e7451572
- Location: drivers/cxl/core/mbox.c:1636-1647 (in invalidate_group_regions())
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index 1687bfe5a..f6a452f9c 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
[ ... ]
> +static void invalidate_group_regions(struct device *dev,
> +				     struct cxl_dc_tag_group **groups,
> +				     unsigned int n)
> +{
> +	for (unsigned int i = 0; i < n; i++) {
> +		struct cxl_region *cxlr;
> +		int rc;
> +
> +		if (!groups[i] || region_invalidated(groups, i))
> +			continue;
> +		cxlr = groups[i]->cxlr_dax->cxlr;
> +		rc = cxl_region_invalidate_memregion(cxlr);
```

- Explanation (verbatim):

```
Does this break the cxl_core build with CONFIG_CXL_REGION=n?

mbox.o is always built. cxl_region_invalidate_memregion() is declared in
core.h only inside the #ifdef CONFIG_CXL_REGION block, and it is defined
in region.o, which is built only under CONFIG_CXL_REGION. The #else branch
has stubs for cxl_resolve_extent() and cxl_rm_tag_group(), but none for
this function. With that config the build fails on an implicit
declaration, and the link would also fail.

Adding a static inline stub in the #else branch would fix this. That stub
never runs, because cxl_resolve_extent() always returns -ENXIO there.
```

#### CXL #14: Patch [10] cxl/extent: Handle DC Release Capacity events

- Severity: **Medium**
- Title: cxl/extent: cxl_rm_pending() puts untracked acks in the same Release DC as torn-down groups
- Commit: 58aa32aea1b2277119f6a61d635b6ca6e7451572
- Location: drivers/cxl/core/mbox.c:1732-1750 (in cxl_rm_pending())
- Quoted context (as printed by the tool):

```
> +	list_for_each_entry_safe(pos, tmp, pending, list) {
> +		struct cxl_dc_tag_group *group;
> +		struct range r;
> +
> +		rc = cxl_resolve_extent(mds, &pos->extent, &group);
> +		if (rc == -ENXIO) {	/* nothing owned in range */
> +			list_move_tail(&pos->list, &acks);
> +			continue;
> +		}
[ ... ]
> +	/* Members are queued before cxl_rm_tag_group() frees them */
> +	for (i = 0; i < ngroups; i++) {
> +		if (!groups[i])
> +			continue;
> +		rc = stage_group_release(groups[i], &acks);
> +		if (rc < 0) {
> +			dev_dbg(dev, "DC release of tag %pUb deferred: %d\n",
> +				&groups[i]->uuid, rc);
> +			continue;
> +		}
> +		cxl_rm_tag_group(groups[i]);
> +	}
> +
> +	rc = send_dc_response(cxl_mbox, CXL_MBOX_OP_RELEASE_DC, &acks, response,
> +			      max_extents);
> +	if (rc)
> +		dev_err(dev,
> +			"Failed to release %zu extents (%d); capacity stays assigned to the host\n",
> +			list_count_nodes(&acks), rc);
```

- Explanation (verbatim):

```
Can one untracked entry make the device refuse this whole Release DC after
the owned groups are already torn down?

Ranges that resolve to -ENXIO are echoed into the same acks list as the
members of the groups that were just freed. Nothing checks whether the
device still holds those ranges as allocated to the host. A device that
follows the spec fails the whole command on an Invalid Physical Address.
The in-tree mock does the same: mock_dc_release() checks every entry
against dc_accepted_exts before applying any of them.

One way to hit this:

- The FM releases extent X, and the device logs a Release Capacity record.
- Before the host handles that record, a region teardown releases X's
  group through its own Release DC, and the device frees X.
- The chain then names X and Y, where Y belongs to a group the host still
  owns.

X resolves to -ENXIO and is echoed. Y's group goes through
cxl_rm_tag_group(), and the combined command fails because of X. The host
has already freed Y's group, but the device still counts that capacity as
the host's. It stays stranded until the FM releases it again.

Would it be better to send the untracked acks in a separate Release DC,
so they cannot fail the command that carries the torn-down groups?
```

#### CXL #15: Patch [11] cxl/region: Read existing extents on cxl_dax region probe

- Severity: **Low**
- Title: cxl/mbox: cxl_build_tag_group() drops self-overlapping recovered group without Release DC
- Commit: 5ba704086a17615ce21e044ec1b58f5e51aee216
- Location: drivers/cxl/core/extent.c:464-470 (in cxl_add_extent())
- Hunk: `@@ -451,7 +464,7 @@ int cxl_add_extent(struct cxl_memdev_state *mds, struct cxl_extent *extent,`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/extent.c b/drivers/cxl/core/extent.c
> index c5b159ab2..29906da09 100644
> --- a/drivers/cxl/core/extent.c
> +++ b/drivers/cxl/core/extent.c
[ ... ]
> @@ -451,7 +464,7 @@ int cxl_add_extent(struct cxl_memdev_state *mds, struct cxl_extent *extent,
>  				     &ext_range);
>  		return -EEXIST;
>  	case CXL_EXT_OVERLAP:
> -		return -ENXIO;
> +		return -EEXIST;
>  	case CXL_EXT_NEW:
>  		break;
>  	}
```

- Explanation (verbatim):

```
Can this strand a recovered group whose own extents overlap each other?

cxlr_dax_classify_extent() checks chain->group first, and that is the
group cxl_build_tag_group() is building right now. Suppose a buggy device
lists two overlapping extents under one tag. The second extent then
classifies as CXL_EXT_OVERLAP (or DUPLICATE) against its own group, and
that now returns -EEXIST. cxl_build_tag_group() then tears the group down
and takes the "repeats a tag or range the host holds" branch, so no
Release DC is sent.

The host holds none of that capacity, but the device still counts it as
accepted. Every later rebind reads the same list and drops the group
again, so no path ever returns the capacity. Before this change an
overlap returned -ENXIO and would have gone through
cxl_release_recovered().

Could a conflict with chain->group be told apart from a conflict with an
online or pending group, and released (with the duplicate ranges
removed)?
```

#### CXL #16: Patch [11] cxl/region: Read existing extents on cxl_dax region probe

- Severity: **Medium**
- Title: cxl/mbox: recovered DC extents released without cxl_region_invalidate_memregion()
- Commit: 5ba704086a17615ce21e044ec1b58f5e51aee216
- Location: drivers/cxl/core/mbox.c:1425-1432 (in cxl_release_recovered())
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index f6a452f9c..07cb04bf4 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
[ ... ]
> +/*
> + * Recovered extents are already the host's: a group the host will not keep
> + * goes back to the device rather than leaking there.
> + */
> +static void cxl_release_recovered(struct cxl_memdev_state *mds,
> +				  const uuid_t *tag, struct list_head *group)
> +{
> +	int rc = cxl_send_dc_response(mds, CXL_MBOX_OP_RELEASE_DC, group);
```

- Explanation (verbatim):

```
Should the CPU caches for the region be invalidated before this Release
DC?

Every other path that releases host-owned capacity invalidates first.
cxl_rm_pending() calls invalidate_group_regions() and does not release a
group whose invalidation failed. cxl_dax_region_release_groups() calls
cxl_region_invalidate_memregion(). Recovered extents can have been
mapped and written by the previous kernel, and kexec does not always
flush caches. On x86, relocate_kernel only runs wbinvd when
RELOC_KERNEL_CACHE_INCOHERENT is set. An auto-discovered region also
never goes through __commit(), which is where region setup invalidates.

So if a recovered group is refused (misaligned, a shared_extn_seq
error, -ENOMEM), the DPA is handed back while stale lines for its HPA
may still be cached. A later write-back can then reach capacity that the
device has already reassigned. Recovered groups that fail to online hit
the same problem, because the Release DC in cxl_online_group() does not
invalidate either.

cxl_region_add_existing_extents() already refuses hosts without
cpu_cache_has_invalidate_memregion(). So it should be cheap to call
cxl_region_invalidate_memregion() and check its result before both
releases.
```

#### CXL #17: Patch [11] cxl/region: Read existing extents on cxl_dax region probe

- Severity: **Medium**
- Title: cxl/mbox: cxl_build_tag_group() strands recovered capacity on a host-wide tag hit
- Commit: 5ba704086a17615ce21e044ec1b58f5e51aee216
- Location: drivers/cxl/core/mbox.c:1504-1518 (in cxl_build_tag_group())
- Hunk: `@@ -1488,6 +1504,16 @@ static int cxl_build_tag_group(struct cxl_memdev_state *mds, const uuid_t *tag,`
- Quoted context (as printed by the tool):

```
> @@ -1488,6 +1504,16 @@ static int cxl_build_tag_group(struct cxl_memdev_state *mds, const uuid_t *tag,
>  	mds->dc_chain.group = NULL;
>  	if (tag_group)
>  		cxl_rm_tag_group(tag_group);
> +	/* A fresh group is simply left out of the Add response */
> +	if (!existing)
> +		return rc;
> +	/* A Release DC for what the host holds would free capacity in use */
> +	if (rc == -EEXIST || rc == -EBUSY)
> +		dev_err(dev,
> +			"Tag %pUb: recovered group repeats a tag or range the host holds; dropping it\n",
> +			tag);
> +	else
> +		cxl_release_recovered(mds, tag, group);
>  	return rc;
>  }
```

- Explanation (verbatim):

```
Does the -EBUSY case really mean the host holds this capacity?

The only reachable -EBUSY here comes from cxl_tag_online(). That
function compares uuids against the host-wide cxl_dc_groups list and does
not check the memdev or the DPA. Take two memdevs carrying the same tag,
for example two heads of a multi-headed device with one shared
allocation. When the second memdev scans, its recovered group is dropped
with no Release DC. Yet the Release DC would only name this device's DPA
ranges, which the host does not hold. That capacity stays accepted on
the device, and nothing on the host tracks it or can ever release it.

The policy also differs from the later check. register_tag_group() runs
the same host-wide tag test from cxl_online_tag_group(). On that -EBUSY,
cxl_online_group() sends a Release DC. Scans of different memdevs
only hold cxl_rwsem.region for read and use different dc_chain locks. So
the same collision gets a release or a silent drop, depending on which
check catches it.

Would it be better to drop without a release only when the online group
that collides belongs to this memdev, and to release otherwise?
```

#### CXL #18: Patch [11] cxl/region: Read existing extents on cxl_dax region probe

- Severity: **Low**
- Title: cxl/mbox: cxl_read_extent_list() rescans the whole outside list per recovered extent
- Commit: 5ba704086a17615ce21e044ec1b58f5e51aee216
- Location: drivers/cxl/core/mbox.c:2504-2509 (in cxl_read_extent_list())
- Hunk: `@@ -2350,6 +2389,217 @@ int cxl_dev_dc_identify(struct cxl_mailbox *mbox,`
- Quoted context (as printed by the tool):

```
> @@ -2350,6 +2389,217 @@ int cxl_dev_dc_identify(struct cxl_mailbox *mbox,
>  }
>  EXPORT_SYMBOL_NS_GPL(cxl_dev_dc_identify, "CXL");
[ ... ]
> +	/* A tag group is recovered whole or released whole: complete each one */
> +	list_for_each_entry(pos, recovered, list) {
> +		import_uuid(&tag, pos->extent.uuid);
> +		if (!uuid_is_null(&tag))
> +			extract_tag_group(outside, &tag, recovered);
> +	}
```

- Explanation (verbatim):

```
Is this quadratic in the extent count? extract_tag_group() walks all of
outside for every tagged entry on recovered. That includes repeated tags
and the entries it has just moved to the tail of recovered. A group of k
extents scans outside k times or more. All of this runs with
cxl_memdev_rwsem, dc_chain.lock, cxl_rwsem.region and cxl_rwsem.dpa
held. Scanning outside once per distinct tag would make it linear.
```

#### CXL #19: Patch [11] cxl/region: Read existing extents on cxl_dax region probe

- Severity: **Medium**
- Title: cxl/dax: cxl_dax_region_probe() releases recovered extents if seed dax creation fails
- Commit: 5ba704086a17615ce21e044ec1b58f5e51aee216
- Location: drivers/dax/cxl.c:66-72 (in cxl_dax_region_probe())
- Hunk: `@@ -42,12 +66,20 @@ static int cxl_dax_region_probe(struct device *dev)`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/dax/cxl.c b/drivers/dax/cxl.c
> index 43eb18c8a..ce919113e 100644
> --- a/drivers/dax/cxl.c
> +++ b/drivers/dax/cxl.c
[ ... ]
> @@ -29,11 +41,23 @@ static int cxl_dax_region_probe(struct device *dev)
>  	if (!dax_region)
>  		return -ENOMEM;
>  
> -	if (cxlr->mode == CXL_PARTMODE_DYNAMIC_RAM)
> +	if (cxlr->mode == CXL_PARTMODE_DYNAMIC_RAM) {
> +		/* Unbind returns the groups after the DAX devices, before dax_region */
> +		rc = devm_add_action_or_reset(dev, cxl_dax_region_release_extents,
> +					      cxlr_dax);
> +		if (rc)
> +			goto err_remove;
> +
> +		/* Recover extents the device still holds for this region */
> +		rc = cxl_region_add_existing_extents(cxlr_dax);
> +		if (rc)
> +			goto err_remove;
> +
>  		/* Add empty seed dax device */
>  		dev_size = 0;
> -	else
> +	} else {
>  		dev_size = range_len(&cxlr_dax->hpa_range);
> +	}
>  
>  	data = (struct dev_dax_data) {
>  		.dax_region = dax_region,
> @@ -42,12 +66,20 @@ static int cxl_dax_region_probe(struct device *dev)
>  		.memmap_on_memory = true,
>  	};
>  
> -	return PTR_ERR_OR_ZERO(devm_create_dev_dax(&data));
> +	rc = PTR_ERR_OR_ZERO(devm_create_dev_dax(&data));
> +	if (rc)
> +		goto err_remove;
> +	return 0;
```

- Explanation (verbatim):

```
If devm_create_dev_dax() fails here, does the probe give back all the
capacity it just recovered?

By this point cxl_region_add_existing_extents() has brought the
recovered groups online. A failure in creating the seed device fails the
probe. devres then runs cxl_dax_region_release_extents(), and through
cxl_dax_region_release_groups() that sends Release DC for every group.
The device no longer lists those extents for this host, so the next
probe cannot recover them. The data the patch set out to keep is gone
after an allocation or device_add failure.

The seed device does not depend on the recovered groups. Creating it
before the scan would leave the extents on the device for the next
probe. Dropping the groups without a Release DC when probe fails would
also do that.
```

#### CXL #20: Patch [13] cxl/mem: Read the extent list when the DC event log overflows

- Severity: **Low**
- Title: cxl/extent: cxl_unlisted_group() does an O(E*L) scan under global cxl_dc_group_lock
- Commit: 52a94a74902befe1e882e1b36703608d911c34f0
- Location: drivers/cxl/core/extent.c:548-568 (in cxl_unlisted_group())
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/extent.c b/drivers/cxl/core/extent.c
> index 29906da09..1b0f332d4 100644
> --- a/drivers/cxl/core/extent.c
> +++ b/drivers/cxl/core/extent.c
[ ... ]
> +struct cxl_dc_tag_group *cxl_unlisted_group(struct cxl_memdev_state *mds,
> +					    struct list_head *listed)
> +{
> +	struct cxl_extent_list_node *pos;
> +	struct cxl_dc_extent *dc_extent;
> +	struct cxl_dc_tag_group *group;
> +	unsigned long idx;
> +
> +	lockdep_assert_held(&cxl_rwsem.region);
> +
> +	guard(mutex)(&cxl_dc_group_lock);
> +	list_for_each_entry(group, &cxl_dc_groups, node) {
> +		if (group->cxlr_dax->cxlmd != mds->cxlds.cxlmd)
> +			continue;
> +		xa_for_each(&group->dc_extents, idx, dc_extent) {
> +			struct range *r = &dc_extent->dpa_range;
> +
> +			list_for_each_entry(pos, listed, list)
> +				if (le64_to_cpu(pos->extent.start_dpa) == r->start &&
> +				    le64_to_cpu(pos->extent.length) == range_len(r))
> +					break;
```

- Explanation (verbatim):

```
This scan walks the whole device list once for every host extent, so it
costs O(E * L), and it has no cond_resched().

It runs under the global cxl_dc_group_lock. The caller,
cxl_dc_resync(), also holds the memdev device lock, dc_chain.lock and
cxl_rwsem.region. While it runs, DC group work on every other memdev
and all region writers have to wait.

The device sets L through total_extent_count, and
cxl_read_extent_list() does not cap it. Could listed be sorted, or each
host extent be looked up by start_dpa, so that the scan stays near
linear?
```

#### CXL #21: Patch [13] cxl/mem: Read the extent list when the DC event log overflows

- Severity: **Medium**
- Title: cxl/mem: overflow chain abort deferred to cxl_dc_resync() lets a broken DC chain close
- Commit: 52a94a74902befe1e882e1b36703608d911c34f0
- Location: drivers/cxl/core/mbox.c:1955-1960 (in cxl_mem_get_records_log())
- Hunk: `@@ -1950,6 +1955,8 @@ static void cxl_mem_get_records_log(struct cxl_memdev_state *mds,`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index 08e741a27..56a891233 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
[ ... ]
> @@ -1937,8 +1940,10 @@ static void cxl_mem_get_records_log(struct cxl_memdev_state *mds,
>  				cxl_handle_dcd_event_records(mds, &payload->records[i]);
>  		}
>  
> -		if (payload->flags & CXL_GET_EVENT_FLAG_OVERFLOW)
> +		if (payload->flags & CXL_GET_EVENT_FLAG_OVERFLOW) {
>  			trace_cxl_overflow(cxlmd, type, payload);
> +			resync |= type == CXL_EVENT_TYPE_DCD;
> +		}
>  
>  		rc = cxl_clear_event_record(mds, type, payload);
>  		if (rc) {
> @@ -1950,6 +1955,8 @@ static void cxl_mem_get_records_log(struct cxl_memdev_state *mds,
>  	} while (nr_rec);
>  
>  	mutex_unlock(&mds->event.log_lock);
> +	if (resync)
> +		cxl_dc_resync(mds);
>  }
```

- Explanation (verbatim):

```
Can a chain that lost records to the overflow still be closed and
onlined before cxl_dc_resync() gets to abort it?

The overflow only sets a local flag here. cxl_clear_event_record() then
frees log space, so the device can log new records, and this same
do/while loop drains them. Suppose a page ends with Add A1 (More set),
A2 is lost to the overflow, and A3 (More clear) is logged once space is
free. handle_dcd_chain_event() only rejects a type mismatch, so A3 joins
the stale chain:

	if (list_empty(&chain->pending_extents) && !chain->discard) {
		chain->event_type = event->event_type;
	} else if (chain->event_type != event->event_type) {

A3 then closes the chain. The host accepts and onlines a tag group that
is missing A2, and A2 is left pending on the device. By the time
cxl_dc_resync() runs, pending_extents is empty and discard is false, so
the new abort does nothing. cxl_unlisted_group() does not catch this
either.

Should the open chain be aborted, or chain->discard be set, as soon as a
DCD page reports overflow, before the next page is handled?
```

#### CXL #22: Patch [13] cxl/mem: Read the extent list when the DC event log overflows

- Severity: **Medium**
- Title: cxl/mem: cxl_dc_resync() drops the resync for good if the extent list read fails
- Commit: 52a94a74902befe1e882e1b36703608d911c34f0
- Location: drivers/cxl/core/mbox.c:2639-2645 (in cxl_dc_resync())
- Hunk: `@@ -1950,6 +1955,8 @@ static void cxl_mem_get_records_log(struct cxl_memdev_state *mds,`
- Quoted context (as printed by the tool):

```
> +static void cxl_dc_resync(struct cxl_memdev_state *mds)
> +{
[ ... ]
> +	do {
> +		drop_extent_group(&listed);
> +		rc = cxl_read_extent_list(mds, &all, &listed, &unused);
> +	} while (rc == -EAGAIN && --retry);
> +
> +	if (rc)
> +		dev_err(dev, "DC extent list not read after log overflow: %d\n", rc);
```

- Explanation (verbatim):

```
Is the resync lost for good when this read fails?

The overflowed records were already cleared, so no later drain reports
the overflow again, and no pending-resync state is kept. If a Forced
Capacity Release was among the lost records, the host keeps using DPA
capacity the device may have given to someone else. When that record is
seen, this patch panics.

The most likely failure is -EAGAIN after CXL_READ_EXTENT_LIST_RETRY
attempts. The generation number changes most while capacity is being
reassigned. Could a failed resync be recorded and retried later, instead
of only being logged?
```

#### CXL #23: Patch [15] cxl/mem: Expose dynamic ram 1 partition in sysfs

- Severity: **Low**
- Title: cxl: cxl_dcd_dsmas_missing() refresh duplicates cxl_endpoint_parse_cdat() refresh
- Commit: 9099a9ead81bfe702fff831008ef9e675144b250
- Location: drivers/cxl/core/cdat.c:499-505 (in cxl_endpoint_parse_cdat())
- Hunk: `@@ -496,6 +499,8 @@ void cxl_endpoint_parse_cdat(struct cxl_port *port)`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/cdat.c b/drivers/cxl/core/cdat.c
> index f5f86b69c..fc2a83154 100644
> --- a/drivers/cxl/core/cdat.c
> +++ b/drivers/cxl/core/cdat.c
> @@ -290,6 +290,8 @@ static void cxl_dcd_dsmas_missing(struct cxl_dev_state *cxlds, const char *why)
>  	dev_warn(cxlds->dev, "DC partition has no valid DSMAS entry (%s), disabling DCD\n",
>  		 why);
>  	cxl_disable_dcd(mds);
> +	/* The memdev is already registered; hide its dynamic_ram_1 group */
> +	cxl_memdev_update_perf(cxlds->cxlmd);
>  }
[ ... ]
> @@ -496,6 +499,8 @@ void cxl_endpoint_parse_cdat(struct cxl_port *port)
>  	if (rc) {
>  		dev_dbg(&port->dev, "Failed to do perf coord calculations.\n");
>  		cxl_memdev_apply_dsmas(cxlds, dsmas_xa, CXL_DSMAS_APPLY_FLAGS);
> +		/* The DC partition's flags are known now; show them */
> +		cxl_memdev_update_perf(cxlmd);
>  		return;
>  	}
```

- Explanation (verbatim):

```
Is the refresh in cxl_dcd_dsmas_missing() meant to duplicate the one in
cxl_endpoint_parse_cdat()?

When no DC DSMAS entry matches, cxl_memdev_apply_dsmas() calls
cxl_dcd_dsmas_missing(), which now calls cxl_memdev_update_perf(). Both
callers of cxl_memdev_apply_dsmas() then call cxl_memdev_update_perf()
again, so the ram, pmem and dynamic_ram_1 groups are rebuilt twice in a
row.

On the normal path the first refresh also runs before
cxl_qos_class_verify(), so ram/pmem qos_class files can briefly appear for
an unverified class until the second refresh hides them.

Could the refresh live only in the callers, with cxl_memdev_update_perf()
added to the "no CDAT" and "CDAT parse failed" early returns instead?
```

#### CXL #24: Patch [15] cxl/mem: Expose dynamic ram 1 partition in sysfs

- Severity: **Low**
- Title: cxl/pci: memdev lock does not serialize cxl_memdev_update_perf() with endpoint port bind
- Commit: 9099a9ead81bfe702fff831008ef9e675144b250
- Location: drivers/cxl/pci.c:1029-1044 (in cxl_pci_probe())
- Hunk: `@@ -1029,10 +1029,20 @@ static int cxl_pci_probe(struct pci_dev *pdev, const struct pci_device_id *id)`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/pci.c b/drivers/cxl/pci.c
> index 29541b8f7..ad59ef757 100644
> --- a/drivers/cxl/pci.c
> +++ b/drivers/cxl/pci.c
[ ... ]
> @@ -1029,10 +1029,20 @@ static int cxl_pci_probe(struct pci_dev *pdev, const struct pci_device_id *id)
>  	if (rc)
>  		dev_dbg(&pdev->dev, "No CXL FWCTL setup\n");
>  
> +	dcd_supported = cxl_dcd_supported(mds);
>  	rc = cxl_event_config(host_bridge, mds, irq_avail);
>  	if (rc)
>  		return rc;
>  
> +	/*
> +	 * cxl_event_config() may have disabled DCD; dynamic_ram_1 is keyed on
> +	 * it.  The memdev lock serializes the refresh with the endpoint probe's.
> +	 */
> +	if (dcd_supported && !cxl_dcd_supported(mds)) {
> +		scoped_guard(device, &cxlmd->dev)
> +			cxl_memdev_update_perf(cxlmd);
> +	}
```

- Explanation (verbatim):

```
Does the memdev lock actually serialize this with the endpoint probe?

That only holds when cxl_mem_probe() adds the endpoint synchronously.
cxl_port_driver does not set suppress_bind_attrs, and the endpoint port's
parent is the parent cxl_port, not the memdev. So if root binds the
endpoint port through /sys/bus/cxl/drivers/cxl_port/bind,
cxl_endpoint_port_probe() -> cxl_endpoint_parse_cdat() ->
cxl_memdev_update_perf() runs with only the port device lock held, and
can race with this call.

sysfs_update_group() has no internal locking. In create_files() each
attribute is removed and then re-added; if the two updates interleave,
one can get -EEXIST, and the error path calls remove_files() for the whole
group. The result can be an empty dynamic_ram_1, ram or pmem directory, or
dynamic_ram_1 left visible with DCD disabled.

Should the comment be corrected, or cxl_memdev_update_perf() be serialized
with a dedicated lock instead of the memdev device lock?
```

#### CXL #25: Patch [19] tools/testing/cxl: Make event logs dynamic

- Severity: **Medium**
- Title: cxl/test: mes_del_event() indexes log->events[] with unchecked clear handles
- Commit: f697fbdbca00496bee80d8d94ebb1d3519abfc17
- Location: tools/testing/cxl/test/mem.c:201.. (hunk start; quoted lines not matched in commit diff)
- Hunk: `@@ -193,56 +201,67 @@ static struct mock_event_log *event_find_log(struct device *dev, int log_type)`
- Quoted context (as printed by the tool):

```
> diff --git a/tools/testing/cxl/test/mem.c b/tools/testing/cxl/test/mem.c
> index c740372bd..b6147fa3c 100644
> --- a/tools/testing/cxl/test/mem.c
> +++ b/tools/testing/cxl/test/mem.c
[ ... ]
> @@ -193,56 +201,67 @@ static struct mock_event_log *event_find_log(struct device *dev, int log_type)
[ ... ]
> +static void mes_del_event(struct device *dev,
> +			  struct mock_event_log *log,
> +			  u16 handle)
> +{
> +	struct cxl_event_record_raw *record;
> +
> +	lockdep_assert_held(&log->lock);
> +
> +	dev_dbg(dev, "Clearing event %u; record %u\n",
> +		handle, log->current_handle);
> +	record = log->events[handle];
> +	if (!record) {
> +		dev_err(dev, "Mock event index %u empty?\n", handle);
> +		return;
> +	}
> +
> +	log->events[handle] = NULL;
> +	log->current_handle = event_inc_handle(log->current_handle);
> +	devm_kfree(dev, record);
> +}
```

- Explanation (verbatim):

```
Can handle index past the 17-entry events[] array here?

The handle comes straight from the Clear Event Records payload. The order
check in mock_clear_event() stops at log->last_handle, so any handles
beyond the pending count reach mes_del_event() without being checked.

One example is a raw CLEAR_EVENT_RECORD command (it is not in
cxl_disabled_raw_commands[]) with nr_recs = 1 and handles[0] = 0x1000,
sent to an empty log. The check loop never runs.

In that case the read lands in the following mock_logs[] entries or in
other cxl_mockmem_data fields. If that word is non-NULL, it is set to
NULL, passed to devm_kfree(), and current_handle advances even though no
pending event was removed.

An in-range handle whose slot is non-NULL but is not the next pending
event also desynchronises the ring.

One fix would be for mock_clear_event() to return -EINVAL when the check
loop ends with nr < pl->nr_recs, and for mes_del_event() to reject handles
outside 1 .. CXL_TEST_EVENT_ARRAY_SIZE - 1.
```

#### CXL #26: Patch [19] tools/testing/cxl: Make event logs dynamic

- Severity: **Low**
- Title: cxl/test: mock_clear_event() no longer rejects over-clear; test coverage lost
- Commit: f697fbdbca00496bee80d8d94ebb1d3519abfc17
- Location: tools/testing/cxl/test/mem.c:358-366 (in mock_clear_event())
- Hunk: `@@ -329,23 +358,19 @@ static int mock_clear_event(struct device *dev, struct cxl_mbox_cmd *cmd)`
- Quoted context (as printed by the tool):

```
> @@ -329,23 +358,19 @@ static int mock_clear_event(struct device *dev, struct cxl_mbox_cmd *cmd)
>  	if (!log)
>  		return 0; /* No mock data in this log */
> 
> -	/*
> -	 * This check is technically not invalid per the specification AFAICS.
> -	 * (The host could 'guess' handles and clear them in order).
> -	 * However, this is not good behavior for the host so test it.
> -	 */
> -	if (log->clear_idx + pl->nr_recs > log->cur_idx) {
> -		dev_err(dev,
> -			"Attempting to clear more events than returned!\n");
> -		return -EINVAL;
> -	}
> +	guard(write_lock)(&log->lock);
> 
>  	/* Check handle order prior to clearing events */
> -	for (nr = 0, handle = event_get_clear_handle(log);
> -	     nr < pl->nr_recs;
> -	     nr++, handle++) {
> +	handle = log->current_handle;
> +	for (nr = 0; nr < pl->nr_recs && handle != log->last_handle;
> +	     nr++, handle = event_inc_handle(handle)) {
```

- Explanation (verbatim):

```
Is dropping the over-clear check intended? The old code failed on
purpose when a host cleared more events than Get Event Records had
returned, so that host driver bugs would be caught.

mock_get_event() no longer advances current_handle, so the mock does not
track what was returned. A clear with more handles than are queued now
ends this loop early. mes_del_event() then logs "Mock event index %u
empty?" for each extra handle, and the command returns 0.

As a result, a host regression that over-clears would no longer fail
cxl_test. The commit message does not mention that this check was
removed.
```

#### CXL #27: Patch [19] tools/testing/cxl: Make event logs dynamic

- Severity: **Medium**
- Title: cxl/test: mock_clear_event() indexes log->events[] with unchecked handles
- Commit: f697fbdbca00496bee80d8d94ebb1d3519abfc17
- Location: tools/testing/cxl/test/mem.c:382-383 (in mock_clear_event())
- Hunk: `@@ -354,25 +379,12 @@ static int mock_clear_event(struct device *dev, struct cxl_mbox_cmd *cmd)`
- Quoted context (as printed by the tool):

```
> @@ -354,25 +379,12 @@ static int mock_clear_event(struct device *dev, struct cxl_mbox_cmd *cmd)
>  		log->nr_overflow = 0;
> 
>  	/* Clear events */
> -	log->clear_idx += pl->nr_recs;
[ ... ]
> +	for (nr = 0; nr < pl->nr_recs; nr++)
> +		mes_del_event(dev, log, le16_to_cpu(pl->handles[nr]));
```

- Explanation (verbatim):

```
Can this loop read pl->handles[] past the end of the input payload?

mock_clear_event() only checks that cmd->size_in >= sizeof(*pl). It does
not check size_in against nr_recs, and cxl_payload_from_user_allowed()
has no CLEAR_EVENT_RECORD case.

So a raw command with a short payload and nr_recs up to 255 makes this
loop read handles beyond the input buffer. Every one of those handles
skips the order check and goes to mes_del_event(), which uses it as an
index into events[] as described above. The result is an out-of-bounds
read, an out-of-bounds NULL store, and a devm_kfree() of an unrelated
pointer.

The old code limited nr_recs to the number of returned events before it
read any handles.
```

#### CXL #28: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: dc_accept_extent() returns -ENOMEM for an extent never offered
- Commit: 753e3edf632c7a3455d5771f77b00f1d5fd8ff84
- Location: tools/testing/cxl/test/mem.c:743-749 (in dc_accept_extent())
- Hunk: `@@ -622,6 +666,247 @@ static int cxl_mock_event_trigger(struct device *dev)`
- Quoted context (as printed by the tool):

```
> diff --git a/tools/testing/cxl/test/mem.c b/tools/testing/cxl/test/mem.c
> index b6147fa3c..ec08b17d3 100644
> --- a/tools/testing/cxl/test/mem.c
> +++ b/tools/testing/cxl/test/mem.c
[ ... ]
> @@ -622,6 +666,247 @@ static int cxl_mock_event_trigger(struct device *dev)
[ ... ]
> +static int dc_accept_extent(struct device *dev, u64 start, u64 length)
> +{
[ ... ]
> +	/* Only an offered extent may be accepted (CXL r4.0 8.2.10.9.9.3) */
> +	ext = xa_load(&mdata->dc_sent_extents, start);
> +	if (!ext || ext->length != length) {
> +		dev_err(dev, "Extent %#llx-%#llx not found\n",
> +			start, start + length);
> +		return -ENOMEM;
> +	}
```

- Explanation (verbatim):

```
Is -ENOMEM the right errno for an extent that was never offered? This is
invalid input, and the overlap check below returns -EINVAL. The value
goes back to the host as the Add DC Response mailbox result, so the host
and the test logs report an allocation failure for a protocol error.
```

#### CXL #29: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: pre_ext_info and dcd_event_rec_template missing static
- Commit: 753e3edf632c7a3455d5771f77b00f1d5fd8ff84
- Location: tools/testing/cxl/test/mem.c:787-792
- Hunk: `@@ -622,6 +666,247 @@ static int cxl_mock_event_trigger(struct device *dev)`
- Quoted context (as printed by the tool):

```
> +/* Pretend to have some previous accepted extents */
> +struct pre_ext_info {
> +	u64 offset;
> +	u64 length;
> +	const char *tag;
> +} pre_ext_info[] = {
```

- Explanation (verbatim):

```
This isn't a bug, but should pre_ext_info be static const? It is only
used in this file and is never written. The same applies to
dcd_event_rec_template further down, and sparse warns about both.
```

#### CXL #30: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: mock DC mailbox handlers use payload_in without checking size_in
- Commit: 753e3edf632c7a3455d5771f77b00f1d5fd8ff84
- Location: tools/testing/cxl/test/mem.c:1898-1910 (in mock_get_supported_features())
- Hunk: `@@ -1613,6 +1898,265 @@ static int mock_get_supported_features(struct cxl_mockmem_data *mdata,`
- Quoted context (as printed by the tool):

```
> @@ -1613,6 +1898,265 @@ static int mock_get_supported_features(struct cxl_mockmem_data *mdata,
>  	return 0;
>  }
> 
> +static int mock_get_dc_config(struct device *dev,
> +			      struct cxl_mbox_cmd *cmd)
> +{
> +	struct cxl_mbox_get_dc_config_in *dc_config = cmd->payload_in;
> +	struct cxl_mockmem_data *mdata = dev_get_drvdata(dev);
> +	u8 partition_requested, partition_start_idx, partition_ret_cnt;
> +	struct cxl_mbox_get_dc_config_out *resp;
> +	int i;
> +
> +	partition_requested = min(dc_config->partition_count, NUM_MOCK_DC_REGIONS);
```

- Explanation (verbatim):

```
Can a RAW GET_DC_CONFIG with in.size 0 oops here? cxl_mbox_cmd_ctor()
leaves payload_in NULL when in_size is 0. GET_DC_CONFIG is not in
cxl_disabled_raw_commands, so with CONFIG_CXL_MEM_RAW_COMMANDS this
read of dc_config->partition_count is a NULL pointer dereference.

mock_get_dc_extent_list() has the same problem when it reads
get->extent_cnt, and it reads out of bounds when size_in is too short.
mock_add_dc_response() and mock_dc_release() loop over extent_list_size
without bounding it by size_in, which can be reached with raw_allow_all.
Other handlers in this file, such as mock_get_event() and
mock_get_lsa(), check size_in before they read the payload.
```

#### CXL #31: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: dc_response_out_of_order() rejects host's shared_extn_seq sorted Add-DC response
- Commit: 753e3edf632c7a3455d5771f77b00f1d5fd8ff84
- Location: tools/testing/cxl/test/mem.c:2033-2044 (in dc_response_out_of_order())
- Hunk: `@@ -1613,6 +1898,265 @@ static int mock_get_supported_features(struct cxl_mockmem_data *mdata,`
- Quoted context (as printed by the tool):

```
> +static bool dc_response_out_of_order(struct cxl_mockmem_data *mdata,
> +				     struct cxl_mbox_dc_response *req, int i,
> +				     struct cxl_extent_data *ext)
> +{
> +	while (i-- > 0) {
> +		struct cxl_extent_data *prev = dc_response_extent(mdata, req, i);
> +
> +		if (prev && uuid_equal(&prev->uuid, &ext->uuid))
> +			return prev->offer_seq > ext->offer_seq;
> +	}
> +	return false;
> +}
```

- Explanation (verbatim):

```
Does this reject a valid response for shareable extents that were
injected out of seq order? offer_seq follows injection order, but the
host sorts each tag group by shared_extn_seq before it responds:

drivers/cxl/core/mbox.c:cxl_add_pending() {
    ...
	list_sort(NULL, &group, extent_seq_compare);
    ...
}

Inject seq=1 (more=1) and then seq=0 (more=0) on the shareable memdev.
cxl_validate_extent() only checks that the sorted group is dense, so it
accepts this. The host then sends [seq0, seq1]. The seq0 extent has
offer_seq 1 and the seq1 extent has offer_seq 0, so this returns true.

mock_add_dc_response() then fails with -EINVAL, but it has already
accepted the seq0 extent. The host discards the group. The mock keeps
seq0 accepted and leaves seq1 in dc_sent_extents, so later tests start
from a mock state that does not match the host.
```

#### CXL #32: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: mock_add_dc_response() commits earlier extents when a later entry fails
- Commit: 753e3edf632c7a3455d5771f77b00f1d5fd8ff84
- Location: tools/testing/cxl/test/mem.c:2068-2071 (in mock_add_dc_response())
- Hunk: `@@ -1613,6 +1898,265 @@ static int mock_get_supported_features(struct cxl_mockmem_data *mdata,`
- Quoted context (as printed by the tool):

```
> +static int mock_add_dc_response(struct device *dev,
> +				struct cxl_mbox_cmd *cmd)
> +{
[ ... ]
> +		rc = dc_accept_extent(dev, start, length);
> +		if (rc)
> +			return rc;
> +	}
```

- Explanation (verbatim):

```
When a later entry fails, do the earlier entries of this response stay
in dc_accepted_exts? dc_accept_extent() has already moved them and bumped
dc_ext_generation, and dc_clear_sent() is skipped.

When the response fails, cxl_add_pending() calls discard_chain_groups(),
so the host owns none of these extents. Get DC Extent List still reports
them, though, and new_extent_valid() refuses a new inject at those
starts. mock_dc_release() validates the whole list before it changes
anything. Should the add path do the same?
```

#### CXL #33: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: undisclosed serial change and shareable fixture on memdev 0
- Commit: 753e3edf632c7a3455d5771f77b00f1d5fd8ff84
- Location: tools/testing/cxl/test/mem.c:2385-2390 (in cxl_mock_mem_probe())
- Hunk: `@@ -1813,9 +2373,19 @@ static int cxl_mock_mem_probe(struct platform_device *pdev)`
- Quoted context (as printed by the tool):

```
> @@ -1813,9 +2373,19 @@ static int cxl_mock_mem_probe(struct platform_device *pdev)
[ ... ]
>  	if (pdev->id == 7)
>  		serial = 0x8a34567890abcdef;
> +	else if (pdev->id == 0)
> +		serial = MOCK_DC_SHAREABLE_SERIAL;
>  	else
>  		serial = pdev->id + 1;
```

- Explanation (verbatim):

```
Should the commit message mention that memdev 0 changes from serial 1 to
0xdcdc? The serial is visible through sysfs and cxl list. Through
mock_cxl_endpoint_parse_cdat(), the change also makes that memdev's DC
partition shareable, and cxl_mock_dc_partition_setup() skips the
pre-injected extents on it.

The commit message does not cover any of that. It also leaves out the
dc_inject_shared_extent and dc_force_del_extent attributes.

The fixture is picked by two separate keys: pdev->id == 0 here and in
cxl_mock_dc_partition_setup(), and the serial in cxl.c. The comments say
these have to be kept in sync by hand.
```

#### CXL #34: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: cxl_mock_mem_probe() ignores cxl_configure_dcd() failure, DCD stays forced on
- Commit: 753e3edf632c7a3455d5771f77b00f1d5fd8ff84
- Location: tools/testing/cxl/test/mem.c:2437-2439 (in cxl_mock_mem_probe())
- Hunk: `@@ -1859,6 +2429,15 @@ static int cxl_mock_mem_probe(struct platform_device *pdev)`
- Quoted context (as printed by the tool):

```
> @@ -1859,6 +2429,15 @@ static int cxl_mock_mem_probe(struct platform_device *pdev)
[ ... ]
> +	mds->dcd_supported = true;
> +	if (cxl_dcd_supported(mds))
> +		cxl_configure_dcd(mds, &range_info);
```

- Explanation (verbatim):

```
Should the return value of cxl_configure_dcd() be checked here?
cxl_pci_probe() calls cxl_disable_dcd() when it fails. Here,
dcd_supported stays true with no dynamic RAM partition in range_info.
The DCD event and extent paths then run in a state the real driver never
allows.

Also, the cxl_dcd_supported() check right after dcd_supported is set is
always true.
```

#### CXL #35: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: offer_seq assigned apart from event queueing in mark_extent_sent()
- Commit: 753e3edf632c7a3455d5771f77b00f1d5fd8ff84
- Location: tools/testing/cxl/test/mem.c:2650-2651 (in mark_extent_sent())
- Hunk: `@@ -1968,11 +2547,392 @@ static ssize_t sanitize_timeout_store(struct device *dev,`
- Quoted context (as printed by the tool):

```
> @@ -1968,11 +2547,392 @@ static ssize_t sanitize_timeout_store(struct device *dev,
[ ... ]
> +static void mark_extent_sent(struct device *dev, unsigned long long start)
> +{
[ ... ]
> +	/* Record the order extents are offered to the host (event order). */
> +	ext->offer_seq = mdata->dc_offer_seq++;
```

- Explanation (verbatim):

```
Can offer_seq end up in a different order from the queued Add Capacity
records? ext_lock is dropped before log_dc_event() queues the record, so
two writers injecting with the same tag can interleave:

CPU0 (inject A, tag T)            CPU1 (inject B, tag T)
mark_extent_sent()
  A->offer_seq = 0
                                  mark_extent_sent()
                                    B->offer_seq = 1
                                  log_dc_event()
                                    mes_add_event(B)
log_dc_event()
  mes_add_event(A)                <-- queued after B

The host answers the group in arrival order, B then A.
dc_response_out_of_order() then sees 1 > 0 and refuses a valid response
with -EINVAL. Assigning offer_seq and queueing the event under one lock
would keep the two orders the same.
```

#### CXL #36: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: mark_extent_sent() swallows an xa_insert failure; duplicate offer sent
- Commit: 753e3edf632c7a3455d5771f77b00f1d5fd8ff84
- Location: tools/testing/cxl/test/mem.c:2652-2656 (in mark_extent_sent())
- Hunk: `@@ -1968,11 +2547,392 @@ static ssize_t sanitize_timeout_store(struct device *dev,`
- Quoted context (as printed by the tool):

```
> +	if (xa_insert(&mdata->dc_sent_extents, ext->dpa_start, ext, GFP_KERNEL)) {
> +		dev_err(dev, "Failed to mark extent %#llx sent\n", ext->dpa_start);
> +		kfree(ext);
> +	}
> +}
```

- Explanation (verbatim):

```
Does this failure get lost? mark_extent_sent() returns void, so its
caller still logs the Add Capacity record. Two writers injecting the
same start hit this:

CPU0 (inject start S)             CPU1 (inject start S)
new_extent_valid() -> true
                                  new_extent_valid() -> true
add_fm_extent()
mark_extent_sent()
  fm -> sent
                                  add_fm_extent() -> succeeds
                                  mark_extent_sent()
                                    xa_insert() fails, kfree()
                                  log_dc_event()
                                  <-- duplicate offer for S

The host gets a second offer for a DPA the mock already tracks, possibly
with a different length or tag, and the store returns success. If
mark_extent_sent() returned an error, the store could bail out before
log_dc_event().
```

#### CXL #37: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: __dc_inject_extent_store() logs an add for an extent deleted concurrently
- Commit: 753e3edf632c7a3455d5771f77b00f1d5fd8ff84
- Location: tools/testing/cxl/test/mem.c:2752-2754 (in __dc_inject_extent_store())
- Hunk: `@@ -1968,11 +2547,392 @@ static ssize_t sanitize_timeout_store(struct device *dev,`
- Quoted context (as printed by the tool):

```
> +	mark_extent_sent(dev, start);
> +	rc = log_dc_event(mdata, DCD_ADD_CAPACITY, start, length, uuid_str,
> +			  shared_extn_seq, more);
```

- Explanation (verbatim):

```
Can this offer an extent the mock no longer tracks? A concurrent
dc_del_extent write can free the FM extent between add_fm_extent() and
mark_extent_sent():

CPU0 (dc_inject_extent)           CPU1 (dc_del_extent)
add_fm_extent()
                                  dc_delete_extent()
                                    kfree(xa_erase(fm, start))
mark_extent_sent()
  xa_erase() returns NULL
log_dc_event(DCD_ADD_CAPACITY)    <-- offers untracked extent

mark_extent_sent() notices this ("A concurrent delete may have removed
it"), but the record is still logged and the store returns count. The
host's Add DC Response for the extent then fails in dc_accept_extent().
```

#### CXL #38: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: failed log_dc_event() leaves extent stuck in dc_sent_extents
- Commit: 753e3edf632c7a3455d5771f77b00f1d5fd8ff84
- Location: tools/testing/cxl/test/mem.c:2755-2758 (in __dc_inject_extent_store()) (ambiguous match; first hunk-consistent one used)
- Hunk: `@@ -1968,11 +2547,392 @@ static ssize_t sanitize_timeout_store(struct device *dev,`
- Quoted context (as printed by the tool):

```
> +	if (rc) {
> +		dev_err(dev, "Failed to add event %d\n", rc);
> +		return rc;
> +	}
```

- Explanation (verbatim):

```
If log_dc_event() fails, for example because devm_kmemdup() fails, is
the extent left in dc_sent_extents even though the host never saw it?
new_extent_valid() then refuses a retry at the same start with -EINVAL.
That lasts until an unrelated Add DC Response without More runs
dc_clear_sent().
```

#### CXL #39: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: cxl_extent_data.shared is never read; dc_inject_shared_extent is a no-op alias
- Commit: 753e3edf632c7a3455d5771f77b00f1d5fd8ff84
- Location: tools/testing/cxl/test/mem.c:2771-2777 (in dc_inject_shared_extent_store())
- Hunk: `@@ -1968,11 +2547,392 @@ static ssize_t sanitize_timeout_store(struct device *dev,`
- Quoted context (as printed by the tool):

```
> +static ssize_t dc_inject_shared_extent_store(struct device *dev,
> +					     struct device_attribute *attr,
> +					     const char *buf, size_t count)
> +{
> +	return __dc_inject_extent_store(dev, attr, buf, count, true);
> +}
> +static DEVICE_ATTR_WO(dc_inject_shared_extent);
```

- Explanation (verbatim):

```
Is the shared argument used anywhere? __add_extent() stores it in
extent->shared, but nothing reads that field. A write to
dc_inject_shared_extent therefore gives the same records and extent
state as a write to dc_inject_extent. Shareable behaviour actually comes
from the partition flag on the MOCK_DC_SHAREABLE_SERIAL memdev and from
the seq field.
```

#### CXL #40: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Medium**
- Title: cxl/test: dc_force_del_extent attribute makes the host panic()
- Commit: 753e3edf632c7a3455d5771f77b00f1d5fd8ff84
- Location: tools/testing/cxl/test/mem.c:2885-2892 (in dc_force_del_extent_store())
- Hunk: `@@ -1968,11 +2547,392 @@ static ssize_t sanitize_timeout_store(struct device *dev,`
- Quoted context (as printed by the tool):

```
> +static ssize_t dc_force_del_extent_store(struct device *dev,
> +					 struct device_attribute *attr,
> +					 const char *buf, size_t count)
> +{
> +	return __dc_del_extent_store(dev, attr, buf, count,
> +				     DCD_FORCED_CAPACITY_RELEASE);
> +}
> +static DEVICE_ATTR_WO(dc_force_del_extent);
```

- Explanation (verbatim):

```
Does any write to dc_force_del_extent panic the test kernel?
log_dc_event() calls cxl_mem_get_event_records() synchronously, and the
host's DCD record handling in drivers/cxl/core/mbox.c does:

	case DCD_FORCED_CAPACITY_RELEASE:
		panic("%s: DC capacity forcibly released\n", dev_name(dev));

So the only host path this attribute can exercise is the panic. A test
script that uses it brings the machine down instead of reporting a
result.
```

#### CXL #41: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: dc_lose_extent_store() overflow bump can be cleared before host sees it
- Commit: 753e3edf632c7a3455d5771f77b00f1d5fd8ff84
- Location: tools/testing/cxl/test/mem.c:2916-2921 (in dc_lose_extent_store())
- Hunk: `@@ -1968,11 +2547,392 @@ static ssize_t sanitize_timeout_store(struct device *dev,`
- Quoted context (as printed by the tool):

```
> +/* Remove an accepted extent with no record of it and overflow the DC log */
> +static ssize_t dc_lose_extent_store(struct device *dev,
> +				    struct device_attribute *attr,
> +				    const char *buf, size_t count)
> +{
[ ... ]
> +	scoped_guard(write_lock, &log->lock)
> +		log->nr_overflow++;
> +
> +	/* The host only sees the overflow flag along with a record */
> +	rc = log_dc_event(mdata, DCD_REGION_CONFIGURATION_UPDATED, 0, 0, "", 0,
> +			  false);
```

- Explanation (verbatim):

```
Can the overflow be cleared before the host ever sees it? The increment
does not take mds->event.log_lock, so it can land between another
reader's get and clear:

CPU0 (dc_inject_extent)           CPU1 (dc_lose_extent)
cxl_mem_get_event_records()
  mock_get_event()
    nr_overflow == 0, no flag
                                  log->nr_overflow++
  mock_clear_event()
    log->nr_overflow = 0          <-- overflow lost
                                  log_dc_event(...)

The next get returns the configuration-updated record without
CXL_GET_EVENT_FLAG_OVERFLOW. The host never resyncs the extent list, so
the lose-extent test flakes.

Moving the increment next to the queued record only narrows the window.
mock_clear_event() would need to clear only an overflow it has actually
reported.
```


## DAX half: `cxl-half-r21f..squashed-r21f` (9 patches, exit 0)

Tool token line: `Tokens: 23111115 in / 578452 out / 17804476 cached`

### Tool summary (verbatim)

```
  Critical: 0  High: 0  Medium: 5  Low: 8

  --- Patch [1] cxl + dax: Surface dax_resources on DCD Add Capacity events ---
  [Low] dax/cxl: cxl_dax_group_add() uses high-order kmalloc_array() for temporary specs

  --- Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events ---
  [Medium] cxl: __cxl_dc_resync() panics on -ENOMEM from cxl_dax_group_rm()
  [Medium] cxl: cxl_rm_pending() drops dax_resources before steps that can still defer
  [Low] cxl: __cxl_dc_resync() invalidates region caches once per removed group
  [Low] dax: dax_region_rm_resources() duplicates __dax_region_rm_resource()
  [Low] cxl: __cxl_dc_resync() rescans every group via cxl_unlisted_group() per removal
  [Medium] cxl: forced DC release ignored when __cxl_dc_resync() cannot read extent list

  --- Patch [6] dax/bus: Tag-aware uuid claim and show on DC dax devices ---
  [Low] dax/bus: matching logic repeated in find/collect/count_uuid_extent()
  [Low] dax/bus: high-order kmalloc_array() for tag-group sort array in uuid_claim_tagged()

  --- Patch [7] dax: Refuse writable opens of read-only dynamic capacity ---
  [Low] dax: fsdev read-only check gates only open mode, fs_dax_get() holders still write

  --- Patch [8] Documentation/cxl: Document DC-backed DAX regions ---
  [Medium] cxl/dax: -ENOMEM in cxl_dax_group_rm() escalates to panic in __cxl_dc_resync()
  [Low] Documentation/cxl: DC release doc treats post-DAX-commit failures as a refusal

  --- Patch [9] cxl/mem: Enable dynamic capacity support ---
  [Medium] cxl: endpoint CDAT probe clears dcd_supported after cxl_event_config() armed DCD
```

### Findings (inline-review order)

#### DAX #1: Patch [1] cxl + dax: Surface dax_resources on DCD Add Capacity events

- Severity: **Low**
- Title: dax/cxl: cxl_dax_group_add() uses high-order kmalloc_array() for temporary specs
- Commit: 51ebe55b979c333079592130b6e0e7f566f9b009
- Location: drivers/dax/cxl.c:5-22 (in cxl_dax_group_add())
- Hunk: `@@ -5,6 +5,74 @@`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/dax/cxl.c b/drivers/dax/cxl.c
> index ce919113e..8584b1395 100644
> --- a/drivers/dax/cxl.c
> +++ b/drivers/dax/cxl.c
> @@ -5,6 +5,74 @@
>  
>  #include "../cxl/cxl.h"
>  #include "bus.h"
> +#include "dax-private.h"
> +
> +static int cxl_dax_group_add(struct dax_region *dax_region,
> +			     struct cxl_dc_tag_group *group)
> +{
> +	struct dax_resource_spec *specs;
> +	struct cxl_dc_extent *dc_extent;
> +	unsigned long index;
> +	unsigned int n = 0;
> +	int rc;
> +
> +	if (!group->nr_extents)
> +		return 0;
> +
> +	specs = kmalloc_array(group->nr_extents, sizeof(*specs), GFP_KERNEL);
```

- Explanation (verbatim):

```
Could this be a high-order allocation? The device sets nr_extents
through More-chained DC Add records. The only limit is the
U16_MAX + 1 check in cxl_build_tag_group(), and with 32-byte specs
that allows about 2 MiB of contiguous memory (order 9).

On a fragmented system the allocation can stall in compaction, or it
can fail. If it fails, cxl_online_group() calls cxl_rm_tag_group() and
sends a Release DC, so the whole group of capacity is lost.

specs is only a temporary staging array, so kvmalloc_array() and
kvfree() would be enough. The release path added in the next patch in
the series has a similar kmalloc_array() for its devs array.
```

#### DAX #2: Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events

- Severity: **Medium**
- Title: cxl: cxl_rm_pending() drops dax_resources before steps that can still defer
- Commit: 87b1c90d62ed406818b734fc7586c818f0f53149
- Location: drivers/cxl/core/mbox.c:1817-1830 (in cxl_rm_pending())
- Hunk: `@@ -1782,6 +1817,16 @@ static int cxl_rm_pending(struct cxl_memdev_state *mds)`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index b4722edab..66f68422d 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
[ ... ]
> @@ -1782,6 +1817,16 @@ static int cxl_rm_pending(struct cxl_memdev_state *mds)
>  			groups[ngroups++] = group;
>  	}
> 
> +	/* Capacity in use cannot be released; wait for device to retry */
> +	for (i = 0; i < ngroups; i++) {
> +		rc = cxlr_notify_extent(groups[i], DCD_RELEASE_CAPACITY);
> +		if (!rc)
> +			continue;
> +		dev_dbg(dev, "DC release of tag %pUb deferred: %d\n",
> +			&groups[i]->uuid, rc);
> +		groups[i] = NULL;
> +	}
> +
>  	invalidate_group_regions(dev, groups, ngroups);
```

- Explanation (verbatim):

```
Once the dax notify has succeeded, can a group still be deferred with its
dax_resources already gone?

dax_region_rm_resources() has already released each member's region and
cleared its drvdata at this point. invalidate_group_regions() can still
set groups[j] = NULL, for example when cxl_region_invalidate_memregion()
returns -ENXIO. stage_group_release() can also fail with -ENOMEM below.

In both cases the cxl tag group stays registered and the device is not
acked. The dax side, though, is torn down and nothing re-adds it. So the
capacity still counts as the host's, but no dev_dax can claim it. A
device retry also passes the dax notify trivially, because every drvdata
is NULL.

Before this patch the notify was a stub, so a deferral left both layers
consistent. Could the dax notify run after invalidation and staging have
succeeded?
```

#### DAX #3: Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events

- Severity: **Medium**
- Title: cxl: forced DC release ignored when __cxl_dc_resync() cannot read extent list
- Commit: 87b1c90d62ed406818b734fc7586c818f0f53149
- Location: drivers/cxl/core/mbox.c:2708-2714 (in __cxl_dc_resync())
- Hunk: `@@ -2655,13 +2708,60 @@ static void cxl_dc_resync(struct cxl_memdev_state *mds)`
- Quoted context (as printed by the tool):

```
> @@ -1865,8 +1916,16 @@ static int handle_dcd_chain_event(struct cxl_memdev_state *mds,
>  		guard(rwsem_read)(&cxl_rwsem.dpa);
>  		/* Fresh add events: extents are not yet accepted (not existing). */
>  		rc = cxl_add_pending(mds, &chain->pending_extents, false);
> -	} else {
> +	} else if (event->event_type == DCD_RELEASE_CAPACITY) {
>  		rc = cxl_rm_pending(mds);
> +	} else {
> +		/*
> +		 * Forced: the device has taken the capacity back and wants
> +		 * none of it returned.  Its extent list, not these records,
> +		 * says what the host lost.
> +		 */
> +		__cxl_dc_resync(mds);
> +		rc = 0;
>  	}
>  	clear_pending_extents(mds);
>  	return rc;
[ ... ]
> @@ -2655,13 +2708,60 @@ static void cxl_dc_resync(struct cxl_memdev_state *mds)
>  		rc = cxl_read_extent_list(mds, &all, &listed, &unused);
>  	} while (rc == -EAGAIN && --retry);
> 
> -	if (rc)
> -		dev_err(dev, "DC extent list not read after log overflow: %d\n", rc);
> -	else if (cxl_unlisted_group(mds, &listed))
> -		panic("%s: DC capacity forcibly released\n", dev_name(dev));
> +	if (rc) {
> +		dev_err(dev, "DC extent list not read: %d\n", rc);
> +		goto out;
> +	}
```

- Explanation (verbatim):

```
Can a forced release be silently lost here?

Suppose cxl_read_extent_list() fails, for example with -ENOMEM from the
payload kvmalloc(), a mailbox error, or -EAGAIN after all retries. Then
the forced chain only logs this message. handle_dcd_chain_event() returns
0, and clear_pending_extents() frees the only records that named the
revoked ranges.

The host keeps its tag groups, dax_resources and any dev_dax mappings
over DPA the device has already reclaimed. Loads can hit poison and
stores are lost. The device does not resend a forced release, so the
"next overflow or forced release" in the documentation is not guaranteed
to come.

Before this patch every forced release panicked, so the host could never
keep using revoked capacity. Should the pending records, or the old
panic, act as the fallback when the list cannot be read?
```

#### DAX #4: Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events

- Severity: **Low**
- Title: cxl: __cxl_dc_resync() rescans every group via cxl_unlisted_group() per removal
- Commit: 87b1c90d62ed406818b734fc7586c818f0f53149
- Location: drivers/cxl/core/mbox.c:2715-2716 (in __cxl_dc_resync())
- Hunk: `@@ -2655,13 +2708,60 @@ static void cxl_dc_resync(struct cxl_memdev_state *mds)`
- Quoted context (as printed by the tool):

```
> +
> +	while ((group = cxl_unlisted_group(mds, &listed))) {
```

- Explanation (verbatim):

```
Each call to cxl_unlisted_group() takes the global cxl_dc_group_lock and
walks cxl_dc_groups from the head. For every extent it scans the whole
listed list. Using it as the loop condition rechecks every fully listed
group once per removed group, while holding a mutex shared by all
memdevs. Could the unlisted groups be collected in a single pass instead?
```

#### DAX #5: Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events

- Severity: **Medium**
- Title: cxl: __cxl_dc_resync() panics on -ENOMEM from cxl_dax_group_rm()
- Commit: 87b1c90d62ed406818b734fc7586c818f0f53149
- Location: drivers/cxl/core/mbox.c:2717-2727 (in __cxl_dc_resync())
- Hunk: `@@ -2655,13 +2708,60 @@ static void cxl_dc_resync(struct cxl_memdev_state *mds)`
- Quoted context (as printed by the tool):

```
> +		LIST_HEAD(acks);
> +		uuid_t tag;
> +		int cnt;
> +
> +		/* Stage first: the removal frees @group */
> +		uuid_copy(&tag, &group->uuid);
> +		cnt = stage_listed_members(group, &listed, &acks);
> +		/* The dax layer refuses only capacity in use, which is gone */
> +		if (cxlr_notify_extent(group, DCD_RELEASE_CAPACITY))
> +			panic("%s: DC capacity forcibly released\n",
> +			      dev_name(dev));
```

- Explanation (verbatim):

```
Does this panic on any notify error, not only on capacity in use?

cxl_dax_group_rm() returns -ENOMEM when its kmalloc_array() of devs
fails. That happens before dax_region_rm_resources() ever looks at
use_cnt. So under memory pressure, a forced release or log overflow
panics the host even when no dev_dax maps the group. That contradicts
the comment above and the commit message.

Panicking only on -EBUSY, or removing the allocation from the release
path, would avoid this.
```

#### DAX #6: Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events

- Severity: **Low**
- Title: cxl: __cxl_dc_resync() invalidates region caches once per removed group
- Commit: 87b1c90d62ed406818b734fc7586c818f0f53149
- Location: drivers/cxl/core/mbox.c:2728 (in __cxl_dc_resync())
- Hunk: `@@ -2655,13 +2708,60 @@ static void cxl_dc_resync(struct cxl_memdev_state *mds)`
- Quoted context (as printed by the tool):

```
> +		rc = cxl_region_invalidate_memregion(group->cxlr_dax->cxlr);
```

- Explanation (verbatim):

```
This invalidates the region's caches once per removed group. On x86 that
is wbinvd_on_all_cpus() each time. cxl_rm_pending() instead invalidates
once per region through invalidate_group_regions(). A resync that removes
N groups of one region does N global cache flushes and sends N Release DC
commands, all under cxl_rwsem.region and the memdev device lock. Could
the groups be collected first, the caches invalidated once per region,
and the acks batched?
```

#### DAX #7: Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events

- Severity: **Low**
- Title: dax: dax_region_rm_resources() duplicates __dax_region_rm_resource()
- Commit: 87b1c90d62ed406818b734fc7586c818f0f53149
- Location: drivers/dax/bus.c:342-351 (in dax_region_rm_resources())
- Quoted context (as printed by the tool):

```
> +		if (rc)
> +			dev_err(dev,
> +				"Tag %pUb: cache invalidation failed (%d); the device took the capacity back regardless\n",
> +				&tag, rc);
> +		cxl_rm_tag_group(group);
[ ... ]
> diff --git a/drivers/dax/bus.c b/drivers/dax/bus.c
> index 1e81d4bbd..d4cf78a85 100644
> --- a/drivers/dax/bus.c
> +++ b/drivers/dax/bus.c
[ ... ]
> +	for (i = 0; i < n; i++) {
> +		struct dax_resource *r = dev_get_drvdata(devs[i]);
> +
> +		if (!r)
> +			continue;
> +		__dax_release_resource(r);
> +		dev_set_drvdata(devs[i], NULL);
> +	}
> +	return 0;
> +}
```

- Explanation (verbatim):

```
This isn't a bug, but this second pass duplicates the existing
__dax_region_rm_resource(). That helper already skips a NULL drvdata,
releases the resource and clears drvdata, and the rollback in
dax_region_add_resources() already uses it. The first pass has checked
use_cnt under the same write lock, so the loop could just call
__dax_region_rm_resource(dax_region, devs[i]).
```

#### DAX #8: Patch [6] dax/bus: Tag-aware uuid claim and show on DC dax devices

- Severity: **Low**
- Title: dax/bus: matching logic repeated in find/collect/count_uuid_extent()
- Commit: 43e40952ea1cccec7036f18bbc14497fc95f7cbc
- Location: drivers/dax/bus.c:1447-1483 (in collect_uuid_extent())
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/dax/bus.c b/drivers/dax/bus.c
> index 1b1c02e33..dfa7c641e 100644
> --- a/drivers/dax/bus.c
> +++ b/drivers/dax/bus.c
[ ... ]
> +static int find_uuid_extent(struct device *dev, void *data)
> +{
> +	struct dax_uuid_match *match = data;
> +	struct dax_resource *dax_resource;
> +
> +	if (!match->dax_region->dc_ops->is_extent(dev))
> +		return 0;
> +
> +	dax_resource = dev_get_drvdata(dev);
> +	if (!dax_resource || dax_resource_in_use(dax_resource))
> +		return 0;
> +	if (!uuid_equal(&dax_resource->uuid, match->uuid))
> +		return 0;
> +
> +	match->found = get_device(dev);
> +	return 1;
> +}
[ ... ]
> +static int collect_uuid_extent(struct device *dev, void *data)
> +{
> +	struct dax_tag_collect *c = data;
> +	struct dax_resource *dax_resource;
> +
> +	if (!c->dax_region->dc_ops->is_extent(dev))
> +		return 0;
> +
> +	dax_resource = dev_get_drvdata(dev);
> +	if (!dax_resource || dax_resource_in_use(dax_resource))
> +		return 0;
> +	if (!uuid_equal(&dax_resource->uuid, c->uuid))
> +		return 0;
> +
> +	if (c->count == c->cap)
> +		return -ENOSPC;
> +	c->arr[c->count++] = dax_resource;
> +	return 0;
> +}
> +
> +static int count_uuid_extent(struct device *dev, void *data)
> +{
> +	struct dax_tag_collect *c = data;
> +	struct dax_resource *dax_resource;
> +
> +	if (!c->dax_region->dc_ops->is_extent(dev))
> +		return 0;
> +
> +	dax_resource = dev_get_drvdata(dev);
> +	if (!dax_resource || dax_resource_in_use(dax_resource))
> +		return 0;
> +	if (!uuid_equal(&dax_resource->uuid, c->uuid))
> +		return 0;
> +
> +	c->count++;
> +	return 0;
> +}
```

- Explanation (verbatim):

```
This isn't a bug, but find_uuid_extent(), collect_uuid_extent() and
count_uuid_extent() repeat the same matching code. Each one runs the
is_extent() check, dev_get_drvdata(), the in-use check and uuid_equal().
Only the action on a match differs. Could the matching move into one
helper that returns the free dax_resource or NULL?

The -ENOSPC path in collect_uuid_extent() also looks unreachable. Both
walks in uuid_claim_tagged() run with dax_region_rwsem held for write.
Adding or removing extents needs that same lock, so the count cannot
change between the two walks.
```

#### DAX #9: Patch [6] dax/bus: Tag-aware uuid claim and show on DC dax devices

- Severity: **Low**
- Title: dax/bus: high-order kmalloc_array() for tag-group sort array in uuid_claim_tagged()
- Commit: 43e40952ea1cccec7036f18bbc14497fc95f7cbc
- Location: drivers/dax/bus.c:1782-1797 (in uuid_claim_tagged())
- Quoted context (as printed by the tool):

```
> +static ssize_t uuid_claim_tagged(struct dax_region *dax_region,
> +				 struct dev_dax *dev_dax, const uuid_t *uuid)
> +{
> +	struct dax_tag_collect c = {
> +		.dax_region = dax_region,
> +		.uuid = uuid,
> +	};
> +	unsigned int i;
> +	ssize_t rc;
> +
> +	/* Two-pass: count, then collect into a sized array. */
> +	dax_region_walk_extents(dax_region, &c, count_uuid_extent);
> +	if (!c.count)
> +		return -ENOENT;
> +
> +	c.arr = kmalloc_array(c.count, sizeof(*c.arr), GFP_KERNEL);
```

- Explanation (verbatim):

```
Can this become a high-order allocation for a large tag group?

On the cxl side, cxl_build_tag_group() only rejects groups larger than
U16_MAX + 1 extents. A group of 65536 extents needs a 512 KiB contiguous
pointer array, which is order 7. The allocation is made with the global
dax_region_rwsem held for write. Under fragmentation the claim can fail
with -ENOMEM even when plenty of memory is free. It can also stall in
compaction and block other dax sysfs operations and cxl extent
notifications meanwhile.

The array is only a temporary list of pointers for sort(), so
kvmalloc_array() and kvfree() would work here.
```

#### DAX #10: Patch [7] dax: Refuse writable opens of read-only dynamic capacity

- Severity: **Low**
- Title: dax: fsdev read-only check gates only open mode, fs_dax_get() holders still write
- Commit: 07795fad9302551a4b8525e08bc40d318f613142
- Location: drivers/dax/fsdev.c:217-224 (in fsdev_open())
- Hunk: `@@ -217,6 +217,11 @@ static int fsdev_open(struct inode *inode, struct file *filp)`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/dax/fsdev.c b/drivers/dax/fsdev.c
> index 910665c1f..41eb5f872 100644
> --- a/drivers/dax/fsdev.c
> +++ b/drivers/dax/fsdev.c
> @@ -217,6 +217,11 @@ static int fsdev_open(struct inode *inode, struct file *filp)
>  	struct dax_device *dax_dev = inode_dax(inode);
>  	struct dev_dax *dev_dax = dax_get_private(dax_dev);
> 
> +	/* The device drops writes to read-only capacity; fail loudly instead */
> +	if ((filp->f_mode & FMODE_WRITE) &&
> +	    (dev_dax->region->res.flags & IORESOURCE_DAX_READONLY))
> +		return -EROFS;
> +
```

- Explanation (verbatim):

```
Does this check protect anything on the fsdev path? fsdev_fops only has
llseek, open and release, so the open mode does not control any data
access.

An O_RDONLY fd passes fsdev_open(). fuse_backing_open_file() then turns
it into a writable fs-dax backing:

fs/fuse/backing.c:fuse_backing_open_file() {
    ...
	daxdev = fsdev_dax_from_file(file);
    ...
		err = fs_dax_get(daxdev, fb, &fuse_dax_holder_ops);
    ...
}

fsdev_dax_from_file() only checks file->f_op == &fsdev_fops. After that,
fsdev_dax_direct_access(), fsdev_dax_zero_page_range() and
fsdev_dax_recovery_write() all write without checking
IORESOURCE_DAX_READONLY. The device then silently drops those stores,
which is the data loss this patch is meant to prevent.

The commit message says famfs has to mount such capacity read-only.
Even so, the only in-tree user of the fsdev chardev gets no kernel
enforcement, because the read-only state is kept only on the private
dax_region resource. Could fsdev_dax_from_file() or fs_dax_get() refuse
read-only regions instead? Another option is a DAXDEV read-only flag that
the dax operations and holders can check.
```

#### DAX #11: Patch [8] Documentation/cxl: Document DC-backed DAX regions

- Severity: **Low**
- Title: Documentation/cxl: DC release doc treats post-DAX-commit failures as a refusal
- Commit: 3df2c5e6134fed771263fb26f9df999d3f81e2e8
- Location: Documentation/driver-api/cxl/linux/cxl-driver.rst:814-822
- Hunk: `@@ -805,11 +814,12 @@ of a closed chain is handled as follows:`
- Quoted context (as printed by the tool):

```
> diff --git a/Documentation/driver-api/cxl/linux/cxl-driver.rst b/Documentation/driver-api/cxl/linux/cxl-driver.rst
> index 73b4f8b56..d8734aefd 100644
> --- a/Documentation/driver-api/cxl/linux/cxl-driver.rst
> +++ b/Documentation/driver-api/cxl/linux/cxl-driver.rst
[ ... ]
> @@ -805,11 +814,12 @@ of a closed chain is handled as follows:
>  
>  * An extent whose range lies within an extent the host holds releases
>    that extent's group (the host cannot split an extent, so a record for
> -  part of one names the whole of it): the region's cached lines are
> -  invalidated, once for all of the chain's groups in that region, and
> -  the group's devices are removed.  If the invalidation fails the group
> -  is left out of the response, so the host keeps the capacity and the
> -  device may retry.
> +  part of one names the whole of it): the DAX layer is asked to let the
> +  capacity go, the region's cached lines are invalidated, once for all
> +  of the chain's groups in that region, and the group's devices are
> +  removed.  If the DAX layer refuses because the capacity is still in
> +  use, or the invalidation fails, the group is left out of the
> +  response, so the host keeps the capacity and the device may retry.
```

- Explanation (verbatim):

```
Is this accurate when the invalidation fails?

In cxl_rm_pending(), cxlr_notify_extent(..., DCD_RELEASE_CAPACITY) runs
before invalidate_group_regions() and stage_group_release(). By the time
either of those runs, dax_region_rm_resources() has already released
every member's dax_resource and cleared its drvdata. Nothing adds them
back when the group is deferred.

So if invalidation or staging fails, the group stays online on the CXL
side, but find_uuid_extent() and the other claim walkers skip it. A uuid
claim then returns -ENOENT until the device retries the release. When the
DAX layer refuses, the resources stay intact and can still be claimed.
The two cases end in different states.

The new release paragraph in dax-driver.rst ("Only when the removal
commits does the CXL core invalidate ...") has the same gap. It never
says what state the group is in after a failure that follows the commit.
```

#### DAX #12: Patch [8] Documentation/cxl: Document DC-backed DAX regions

- Severity: **Medium**
- Title: cxl/dax: -ENOMEM in cxl_dax_group_rm() escalates to panic in __cxl_dc_resync()
- Commit: 3df2c5e6134fed771263fb26f9df999d3f81e2e8
- Location: Documentation/driver-api/cxl/linux/dax-driver.rst:146-150
- Hunk: `@@ -27,6 +27,185 @@ CXL capacity in the task's page tables.`
- Quoted context (as printed by the tool):

```
> diff --git a/Documentation/driver-api/cxl/linux/dax-driver.rst b/Documentation/driver-api/cxl/linux/dax-driver.rst
> index 72c85a0f8..5fd986ae3 100644
> --- a/Documentation/driver-api/cxl/linux/dax-driver.rst
> +++ b/Documentation/driver-api/cxl/linux/dax-driver.rst
> @@ -27,6 +27,185 @@ CXL capacity in the task's page tables.
[ ... ]
> +A Forced Capacity Release, and capacity missing from the device's
> +extent list after a DC event log overflow, cannot be refused: the
> +device has already taken the capacity back.  The group is removed the
> +same way, and a group the bridge cannot remove panics the host, which
> +would otherwise go on mapping memory that no longer exists.
```

- Explanation (verbatim):

```
Does the bridge refuse here only when the capacity is in use?

cxl_dax_group_rm() allocates a temporary array before
dax_region_rm_resources() checks use_cnt:

drivers/dax/cxl.c:cxl_dax_group_rm() {
	devs = kmalloc_array(group->nr_extents, sizeof(*devs), GFP_KERNEL);
	if (!devs)
		return -ENOMEM;
	...
}

__cxl_dc_resync() panics on any non-zero return from
cxlr_notify_extent(group, DCD_RELEASE_CAPACITY). Under memory pressure, a
Forced Capacity Release can therefore panic the host even when no DAX
device has claimed the capacity. Both this paragraph and the comment
there ("The dax layer refuses only capacity in use, which is gone")
assume -EBUSY is the only possible failure.

The code was added earlier in this series, and this patch documents the
panic as policy. Could the removal walk the group's extents under
dax_region_rwsem without the temporary array, or could the panic be
limited to -EBUSY?
```

#### DAX #13: Patch [9] cxl/mem: Enable dynamic capacity support

- Severity: **Medium**
- Title: cxl: endpoint CDAT probe clears dcd_supported after cxl_event_config() armed DCD
- Commit: e01d6232a2f6ce177acfcf03672e0814c219e901
- Location: drivers/cxl/core/mbox.c:829-834 (in cxl_walk_cel())
- Hunk: `@@ -829,12 +829,9 @@ static void cxl_walk_cel(struct cxl_memdev_state *mds, size_t size, u8 *cel)`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index 66f68422d..ffae0d306 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
> @@ -829,12 +829,9 @@ static void cxl_walk_cel(struct cxl_memdev_state *mds, size_t size, u8 *cel)
>  	}
> 
>  	set_features_cap(cxl_mbox, ro_cmds, wr_cmds);
> -	/*
> -	 * Disabled until event handling implemented.
> -	 */
> -	if (bitmap_full(dcd_cmds, CXL_DCD_ENABLED_MAX))
> -		dev_dbg(dev, "Device supports DCD; capability disabled\n");
> -	mds->dcd_supported = false;
> +	/* Extents can only be surfaced through a region */
> +	mds->dcd_supported = IS_ENABLED(CONFIG_CXL_REGION) &&
> +			     bitmap_full(dcd_cmds, CXL_DCD_ENABLED_MAX);
```

- Explanation (verbatim):

```
With DCD now enabled on real hardware, can the endpoint probe clear
dcd_supported after cxl_pci_probe() has already armed the DCD interrupt?

cxl_pci_probe() registers the memdev with devm_cxl_add_classdev() before
it calls cxl_event_config(). If the port topology is not ready yet,
cxl_mem_probe() fails. The memdev is attached again later from
cxl_acpi's cxl_bus_rescan(), and that path takes only the memdev's
device_lock, not the pdev lock:

cxl_pci_probe                     cxl_bus_wq
  devm_cxl_add_classdev()
    cxl_mem_probe() fails
  cxl_event_config()
    cxl_event_config_msgnums()
      dcd_settings = MSI_MSIX
    cxl_irqsetup()
      request DCD vector
                                  cxl_rescan_attach()
                                    device_attach(memdev)
                                      cxl_mem_probe()
                                        ...
                                        cxl_endpoint_port_probe()
                                          cxl_dcd_dsmas_missing()
                                            cxl_disable_dcd()
<DCD interrupt>
cxl_event_thread()
  cxl_event_drain_mask()
    no CXLDEV_EVENT_STATUS_DCD    <-- DCD log never drained

The device's DCD interrupt policy stays at MSI/MSI-X, and nothing writes
CXL_INT_NONE back. cxl_mem_get_event_records() also skips the DCD log,
so pending add and release events are never read, cleared or answered.
This needs a DCD device whose CDAT has no DSMAS for the DC partition.

If the clear lands during cxl_event_config() instead, the policy can be
armed by cxl_event_config_msgnums(), and then cxl_irqsetup() sees false.
It then neither requests the vector nor reverts the policy, unlike its
own failure branch.

The comment in cxl_pci_probe() says the memdev lock serializes the
sysfs refresh with the endpoint probe. That lock does not cover the
dcd_supported reads in cxl_event_config(), cxl_irqsetup() or
cxl_event_thread(). cxl_disable_dcd() is also a plain store with no
lock or WRITE_ONCE, so these accesses are a data race.

One option is to finish the DSMAS check before cxl_event_config() runs.
Another is to have the late disable also revert the device's interrupt
policy, under a lock shared with the readers.
```


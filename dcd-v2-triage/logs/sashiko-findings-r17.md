# Sashiko review r17: findings

Generated 2026-12-12 01:16 UTC from the sashiko logs `/tmp/claude-0/s/801040892204/scratchpad/sashiko-run/cxl-r17.log`, `/tmp/claude-0/s/801040892204/scratchpad/sashiko-run/dax-r17.log`. All wording below is the tool's own; titles come from the tool's "Findings" summary, explanations and quoted context from its "Inline Review", in inline-review order. "Location" is derived mechanically by matching the quoted context against the commit diff.

| Half | Range | Patches | Exit code | Critical | High | Medium | Low | Findings in inline review |
|---|---|---|---|---|---|---|---|---|
| CXL | `6628e7d4c6..cxl-half-r17` | 20 | 0 | 0 | 0 | 12 | 30 | 42 |
| DAX | `cxl-half-r17..squashed-r17` | 10 | 0 | 0 | 0 | 6 | 18 | 24 |


## CXL half: `6628e7d4c6..cxl-half-r17` (20 patches, exit 0)

Tool token line: `Tokens: 51261353 in / 1490610 out / 38532727 cached`

### Tool summary (verbatim)

```
  Critical: 0  High: 0  Medium: 12  Low: 30

  --- Patch [4] cxl/mem: Introduce DC event handlers ---
  [Low] cxl/mem: cxl_drop_dc_chain() sends Add DC Response to frozen device on AER
  [Medium] cxl/mem: cxl_handle_dcd_event_records() panics on any Forced Capacity Release
  [Low] cxl/mem: cxl_drop_dc_chain() mid-chain leaves the chain tail to be handled as a new chain
  [Low] cxl/mem: cxl_dc_chain_abort() resets chain state, so the chain tail is taken as a new chain
  [Low] cxl/mem: no cap on pending_extents while the device keeps CXL_DCD_EVENT_MORE set
  [Low] cxl/mbox: cxl_send_dc_response() uses kzalloc for payload-sized buffer, not kvzalloc
  [Low] cxl/mbox: cxl_send_dc_response() leaves a More-chained response open on mid-sequence failure
  [Low] cxl: unannotated lockless read of mds->dcd_supported in event IRQ thread

  --- Patch [5] cxl/extent: Handle DC Add Capacity events ---
  [Low] cxl: int group_cnt truncated to u16 seq_num in cxl_build_tag_group()
  [Low] cxl/mbox: cxl_add_pending() drops all groups after a partly sent Add DC Response
  [Low] cxl: cxl_dax_region_release_groups() rescans global group list per group
  [Low] cxl/extent: cxl_dax_region_release_groups() sends one Release DC per group under region write lock

  --- Patch [10] cxl/extent: Handle DC Release Capacity events ---
  [Medium] cxl/extent: cxl_rm_pending() flushes the whole region once per released tag group
  [Medium] cxl/extent: cxl_flush_rm_tag_group() can never release DC capacity on a platform without cache invalidation

  --- Patch [11] cxl/region: Read existing extents when the dax region probes ---
  [Medium] cxl: cxl_read_extent_list() trusts device total_extent_count without bound
  [Low] cxl/region: cache-invalidation gate in cxl_region_add_existing_extents() fails probe with no log
  [Medium] cxl/mbox: cxl_release_recovered() releases DPA still held by a sibling recovered group
  [Medium] cxl/mbox: recovered-group release can return capacity a sibling region holds online

  --- Patch [13] cxl/mem: Read the extent list when the DC event log overflows ---
  [Medium] cxl/mem: cxl_dc_resync() runs after the drain, so post-overflow records join the stale chain
  [Medium] cxl/mem: cxl_dc_resync() refuses a valid in-progress Add chain open at drain end
  [Low] cxl/mem: cxl_dc_resync() only logs extent list read failure, never retries
  [Low] cxl/mem: cxl_dc_resync() holds global cxl_rwsem.region across all retries
  [Medium] cxl/mem: cxl_dc_resync() runs outside event.log_lock and aborts a live chain

  --- Patch [14] Documentation/cxl: Document DCD extent handling ---
  [Low] Documentation/cxl: teardown text omits deleted-memdev drop and silent invalidation failure
  [Low] Documentation/cxl: chain-refusal list omits overflow abort in cxl_dc_resync()
  [Low] Documentation/cxl: release rules hide that cxl_resolve_extent() matches sub-ranges

  --- Patch [15] cxl/mem: Expose dynamic ram 1 partition in sysfs ---
  [Medium] cxl/pci: unserialized cxl_memdev_update_perf() from cxl_pci_probe() races endpoint probe

  --- Patch [16] cxl/region/extent: Expose dc_extent information in sysfs ---
  [Low] cxl/extent: dc_extent_visible() reads memdev cxlds->part instead of cxlr->shareable

  --- Patch [19] tools/testing/cxl: Make event logs dynamic ---
  [Medium] cxl/test: mock_clear_event() passes unchecked handles to mes_del_event() OOB index
  [Low] cxl/test: mock_clear_event() drops the over-clear check; excess clear succeeds
  [Low] cxl/test: CXL_TEST_EVENT_CNT_MAX of 16 does not match the 15-entry ring

  --- Patch [20] tools/testing/cxl: Add DC Regions to mock mem data ---
  [Low] cxl/test: mock_add_dc_response() commits accepted extents partially on mid-list error
  [Low] cxl/test: cxl_mock_mem_probe() ignores cxl_configure_dcd() failure
  [Low] cxl/test: dc_inject_shared_extent is a no-op, extent->shared never read
  [Medium] cxl/test: dc_force_del_extent sysfs write panics kernel via forced-release event
  [Low] cxl/test: mock_add_dc_response() ignores More flag, drops pending offers
  [Low] cxl/test: dc_accept_extent() returns -ENOMEM for an unoffered extent
  [Low] cxl/test: pre_ext_info and dcd_event_rec_template lack static
  [Low] cxl/test: __dc_inject_extent_store() comment contradicts the parsed format
  [Low] cxl/test: inject path logs Add Capacity event after mark_extent_sent() drops it
  [Low] cxl/test: dc_clear_sent() frees concurrently injected not-yet-reported offers
  [Low] cxl/test: new DC mock mailbox handlers never validate cmd->size_in
```

### Findings (inline-review order)

#### CXL #1: Patch [4] cxl/mem: Introduce DC event handlers

- Severity: **Low**
- Title: cxl/mbox: cxl_send_dc_response() uses kzalloc for payload-sized buffer, not kvzalloc
- Commit: aeddf668c93146cd121c8f8f32d2b247cad1dbe2
- Location: drivers/cxl/core/mbox.c:1147-1154 (in cxl_send_dc_response())
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index 13a68f5cef..a47963b15f 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
[ ... ]
> +static int cxl_send_dc_response(struct cxl_memdev_state *mds, int opcode,
> +				struct list_head *extent_list)
> +{
[ ... ]
> +	struct cxl_mbox_dc_response *response __free(kfree) =
> +						kzalloc(pl_size, GFP_KERNEL);
> +	if (!response) {
> +		struct cxl_mbox_dc_response empty = { };
> +
> +		/* An empty Release DC is invalid (CXL r4.0 Table 8-352) */
> +		if (opcode == CXL_MBOX_OP_RELEASE_DC)
> +			return -ENOMEM;
```

- Explanation (verbatim):

```
Should this be kvzalloc() with __free(kvfree)?

pl_size can grow up to payload_size, which cxl_pci_setup_mailbox() clamps
to SZ_1M, so this can be an order-8 contiguous allocation.  The buffer is
only copied to mailbox MMIO.  The other payload-sized buffers in this file,
such as the one in cxl_clear_event_record(), already use kvzalloc().

When this fails for a release chain, no Release DC is sent.
handle_dcd_chain_event() then clears the staged extents anyway, and the
records are cleared from the log.  The release is never acknowledged.
```

#### CXL #2: Patch [4] cxl/mem: Introduce DC event handlers

- Severity: **Low**
- Title: cxl/mbox: cxl_send_dc_response() leaves a More-chained response open on mid-sequence failure
- Commit: aeddf668c93146cd121c8f8f32d2b247cad1dbe2
- Location: drivers/cxl/core/mbox.c:1165-1178 (in cxl_send_dc_response())
- Quoted context (as printed by the tool):

```
> +	pl_index = 0;
> +	list_for_each_entry(pos, extent_list, list) {
> +		extent = &pos->extent;
> +		response->extent_list[pl_index].dpa_start = extent->start_dpa;
> +		response->extent_list[pl_index].length = extent->length;
> +		pl_index++;
> +
> +		if (pl_index != max_extents)
> +			continue;
> +
> +		rc = send_one_response(cxl_mbox, response, opcode, pl_index,
> +				       pl_index < cnt ? CXL_DCD_EVENT_MORE : 0);
> +		if (rc)
> +			return rc;
```

- Explanation (verbatim):

```
What happens on the device side if a chunk after the first one fails here?

Earlier chunks already went out with CXL_DCD_EVENT_MORE set.  The function
returns without sending a closing More=0 response, and the caller calls
clear_pending_extents().  The device can be left in the middle of a
response sequence.  The next Add DC Response or Release DC may then be
taken as a continuation of it.

Here only Release DC can be split, because add responses are always empty.
Later in the series, non-empty add responses go through this same path.
```

#### CXL #3: Patch [4] cxl/mem: Introduce DC event handlers

- Severity: **Low**
- Title: cxl/mem: cxl_dc_chain_abort() resets chain state, so the chain tail is taken as a new chain
- Commit: aeddf668c93146cd121c8f8f32d2b247cad1dbe2
- Location: drivers/cxl/core/mbox.c:1229-1240 (in cxl_dc_chain_abort())
- Quoted context (as printed by the tool):

```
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
> +static void cxl_dc_chain_abort(struct cxl_memdev_state *mds)
> +{
> +	struct cxl_dc_event_chain *chain = &mds->dc_chain;
> +	struct device *dev = mds->cxlds.dev;
> +	LIST_HEAD(none);
> +
> +	if (chain->event_type == DCD_ADD_CAPACITY &&
> +	    cxl_send_dc_response(mds, CXL_MBOX_OP_ADD_DC_RESPONSE, &none))
> +		dev_dbg(dev, "Failed to refuse add chain\n");
> +
> +	clear_pending_extents(mds);
> +}
```

- Explanation (verbatim):

```
After an abort before the closing record, what consumes the rest of the
aborted chain?

clear_pending_extents() sets discard back to false.  The later records of
the same operation, up to More=0, are still in the device log.  When they
arrive, handle_dcd_chain_event() sees an empty list with !discard and
opens a new chain.  At their closing record the device gets a second
response for one operation: another empty Add DC Response, or a Release
DC that lists only the tail extents.

The commit message says the discard flag exists "so that the rest of the
group is not taken for a new chain", but both abort paths (detach and the
type-mismatch branch) clear that state.  For detach, the message also says
"the device may no longer know the chain".  That holds after an AER reset,
but not after a plain sysfs unbind, where nothing resets the device and
it still holds the tail.
```

#### CXL #4: Patch [4] cxl/mem: Introduce DC event handlers

- Severity: **Low**
- Title: cxl/mem: cxl_drop_dc_chain() sends Add DC Response to frozen device on AER
- Commit: aeddf668c93146cd121c8f8f32d2b247cad1dbe2
- Location: drivers/cxl/core/mbox.c:1242-1253 (in cxl_drop_dc_chain())
- Quoted context (as printed by the tool):

```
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
Does this send a mailbox command to a frozen device during AER recovery?

On pci_channel_io_frozen, cxl_error_detected() calls
device_release_driver() on the memdev, which runs this devres action.  For
an open add chain, cxl_dc_chain_abort() goes on to cxl_internal_send_cmd(),
with no pci_channel_offline() check.  On a frozen link the MMIO reads
return all ones, the doorbell looks busy, and the command fails with a
mailbox error logged.  The slot reset clears the device chain anyway.

In that case, clearing only the host-side state seems enough.
```

#### CXL #5: Patch [4] cxl/mem: Introduce DC event handlers

- Severity: **Low**
- Title: cxl/mem: cxl_drop_dc_chain() mid-chain leaves the chain tail to be handled as a new chain
- Commit: aeddf668c93146cd121c8f8f32d2b247cad1dbe2
- Location: drivers/cxl/core/mbox.c:1268-1286 (in handle_dcd_chain_event())
- Quoted context (as printed by the tool):

```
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
The device lock is taken per record, not per chain.  Can an unbind run
between two records of the same chain?

The cxl_pci event thread keeps draining the DCD log whether or not cxl_mem
is bound.  So an unbind can take the memdev lock between two records, even
inside one Get Event Records batch:

cxl_event_thread                    sysfs unbind
handle_dcd_chain_event(rec1, More=1)
  guard(device)
  stage rec1
                                    device_release_driver(memdev)
                                      cxl_drop_dc_chain()
                                        empty Add DC Response
handle_dcd_chain_event(rec2, More=0)
  list_empty && !discard
  -> new chain
  Add DC Response
                       <-- second response for one operation

Nothing records that the device chain is still in progress, so the tail
is not skipped until More=0.  The device will most likely reject the
extra response, and that is logged as "dcd event failed".  For a release
chain, the host acknowledges only part of the release.
```

#### CXL #6: Patch [4] cxl/mem: Introduce DC event handlers

- Severity: **Low**
- Title: cxl/mem: no cap on pending_extents while the device keeps CXL_DCD_EVENT_MORE set
- Commit: aeddf668c93146cd121c8f8f32d2b247cad1dbe2
- Location: drivers/cxl/core/mbox.c:1300-1307 (in handle_dcd_chain_event())
- Quoted context (as printed by the tool):

```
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
Is there a bound on how many records a chain can stage?

Each record kmalloc()s a node, and the chain stays open while the device
keeps More set.  num_avail_extents and num_avail_tags are never read, and
there is no fixed maximum.  cxl_mem_get_records_log() clears each batch
before it reads the next one, so the device log never fills up.  A device
that never sends More=0 grows pending_extents until memory runs low.

A cap, based on the device extent or tag limits or a fixed maximum, past
which the chain is marked discard would prevent this.
```

#### CXL #7: Patch [4] cxl/mem: Introduce DC event handlers

- Severity: **Medium**
- Title: cxl/mem: cxl_handle_dcd_event_records() panics on any Forced Capacity Release
- Commit: aeddf668c93146cd121c8f8f32d2b247cad1dbe2
- Location: drivers/cxl/core/mbox.c:1340-1346 (in cxl_handle_dcd_event_records())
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
Should any Forced Capacity Release panic the host while every add is
refused?

The commit message says the panic is because the released capacity "may
have been in use".  At this commit, handle_dcd_chain_event() refuses every
Add chain, so the host never holds DC capacity.  Nothing checks whether
the extent overlaps accepted capacity, or looks at Host ID or Validity
Flags.

This handler runs before cxl_clear_event_record(), so the record stays in
the device log.  cxl_event_config() now drains the DCD log at probe time.
If the device keeps its log across a warm reset or kexec, every boot that
loads cxl_pci panics again.

Logging and ignoring the event until extents are tracked, then panicking
only when it overlaps an accepted extent, would avoid this.
```

#### CXL #8: Patch [4] cxl/mem: Introduce DC event handlers

- Severity: **Low**
- Title: cxl: unannotated lockless read of mds->dcd_supported in event IRQ thread
- Commit: aeddf668c93146cd121c8f8f32d2b247cad1dbe2
- Location: drivers/cxl/pci.c:517-527 (in cxl_event_drain_mask())
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/pci.c b/drivers/cxl/pci.c
> index 3ed7c3e700..29541b8f79 100644
> --- a/drivers/cxl/pci.c
> +++ b/drivers/cxl/pci.c
[ ... ]
> +static u32 cxl_event_drain_mask(struct pci_host_bridge *host_bridge,
> +				struct cxl_memdev_state *mds)
>  {
> +	u32 mask = 0;
> +
>  	if (host_bridge->native_cxl_error)
> -		return CXLDEV_EVENT_STATUS_STANDARD_LOGS;
> -	return 0;
> +		mask |= CXLDEV_EVENT_STATUS_STANDARD_LOGS;
> +	if (cxl_dcd_supported(mds))
> +		mask |= CXLDEV_EVENT_STATUS_DCD;
> +	return mask;
>  }
```

- Explanation (verbatim):

```
This adds a lockless read of mds->dcd_supported from the event IRQ thread,
here and in cxl_mem_get_event_records().  It races with plain writes
through cxl_disable_dcd().  One is in cxl_irqsetup(), after the native
event IRQs are already requested.  Another is in cxl_dcd_dsmas_missing()
during endpoint CDAT parsing.

The effect is benign (at most one extra DCD drain), but KCSAN can report
it.  Should cxl_dcd_supported() and cxl_disable_dcd() use READ_ONCE() and
WRITE_ONCE()?
```

#### CXL #9: Patch [5] cxl/extent: Handle DC Add Capacity events

- Severity: **Low**
- Title: cxl: cxl_dax_region_release_groups() rescans global group list per group
- Commit: ced4edb67f895891a00ac1c832a02d01e5c80d5d
- Location: drivers/cxl/core/extent.c:436-459 (in cxl_dax_region_release_groups())
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/extent.c b/drivers/cxl/core/extent.c
> new file mode 100644
> index 0000000000..9bdc94240e
> --- /dev/null
> +++ b/drivers/cxl/core/extent.c
[ ... ]
> +/* First online group of @cxlr_dax, or NULL */
> +static struct cxl_dc_tag_group *
> +cxlr_dax_first_group(struct cxl_dax_region *cxlr_dax)
> +{
> +	struct cxl_dc_tag_group *group;
> +
> +	guard(mutex)(&cxl_dc_group_lock);
> +	list_for_each_entry(group, &cxl_dc_groups, node)
> +		if (group->cxlr_dax == cxlr_dax)
> +			return group;
> +	return NULL;
> +}
[ ... ]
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
Does this drain rescan the host-wide cxl_dc_groups list from its head for
every group?  cxlr_dax_first_group() starts over on each call, so the
groups of other regions that sit ahead of this region's groups are walked
again on every iteration.  That makes the teardown O(groups in region *
groups total), and all of it runs with cxl_rwsem.region held for write.

Group onlining and release both run under cxl_rwsem.region, so this
region's groups cannot change while the write lock is held.  One walk
that collects them would be enough.
```

#### CXL #10: Patch [5] cxl/extent: Handle DC Add Capacity events

- Severity: **Low**
- Title: cxl/extent: cxl_dax_region_release_groups() sends one Release DC per group under region write lock
- Commit: ced4edb67f895891a00ac1c832a02d01e5c80d5d
- Location: drivers/cxl/core/extent.c:436-459 (in cxl_dax_region_release_groups())
- Quoted context: same as the previous finding (the tool printed this finding directly after the previous one, with no new quote):

```
> diff --git a/drivers/cxl/core/extent.c b/drivers/cxl/core/extent.c
> new file mode 100644
> index 0000000000..9bdc94240e
> --- /dev/null
> +++ b/drivers/cxl/core/extent.c
[ ... ]
> +/* First online group of @cxlr_dax, or NULL */
> +static struct cxl_dc_tag_group *
> +cxlr_dax_first_group(struct cxl_dax_region *cxlr_dax)
> +{
> +	struct cxl_dc_tag_group *group;
> +
> +	guard(mutex)(&cxl_dc_group_lock);
> +	list_for_each_entry(group, &cxl_dc_groups, node)
> +		if (group->cxlr_dax == cxlr_dax)
> +			return group;
> +	return NULL;
> +}
[ ... ]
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
Each iteration also sends its own Release DC mailbox sequence through
cxl_send_group_release().  Every untagged extent is a group of its own.
So a region with many groups holds the global region write lock for that
many mailbox round trips.  During that time it blocks all other region
operations and the DC Add event path.

cxl_send_dc_response() can already pack many extents into one command
and chain the commands with More.  Could the groups be staged onto one
acks list and released with a single call?
```

#### CXL #11: Patch [5] cxl/extent: Handle DC Add Capacity events

- Severity: **Low**
- Title: cxl: int group_cnt truncated to u16 seq_num in cxl_build_tag_group()
- Commit: ced4edb67f895891a00ac1c832a02d01e5c80d5d
- Location: drivers/cxl/core/mbox.c:1390-1392 (in cxl_build_tag_group())
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index a47963b15f..a5c215380f 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
[ ... ]
> +static int cxl_build_tag_group(struct cxl_memdev_state *mds, const uuid_t *tag,
> +			       struct list_head *group)
> +{
[ ... ]
> +	/* Each extent gets a dense dax-side seq_num, 0..n-1 */
> +	list_for_each_entry(pos, group, list) {
> +		rc = cxl_add_extent(mds, &pos->extent, group_cnt);
```

- Explanation (verbatim):

```
Can group_cnt grow past U16_MAX here?  cxl_add_extent() takes a u16
seq_num.  Nothing in extract_tag_group() or in the chain staging limits
how many extents can share one tag.

Suppose a device reports more than 65536 extents under a single tag.
seq_num then wraps back to 0, and xa_insert() in
tag_group_insert_extent() returns -EBUSY.  The dev_WARN_ONCE() "duplicate
seq_num" fires, which means device input reaches a WARN.  The
shared_extn_seq check added later in the series compares against the
already wrapped seq_num, so it does not catch this either.  Rejecting an
oversized group before adding it, without a WARN, would avoid this.
```

#### CXL #12: Patch [5] cxl/extent: Handle DC Add Capacity events

- Severity: **Low**
- Title: cxl/mbox: cxl_add_pending() drops all groups after a partly sent Add DC Response
- Commit: ced4edb67f895891a00ac1c832a02d01e5c80d5d
- Location: drivers/cxl/core/mbox.c:1495-1501 (in cxl_add_pending())
- Quoted context (as printed by the tool):

```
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
Can this drop groups that the device already counts as the host's?

When the accepted list is too big for one payload, cxl_send_dc_response()
splits it into chunks.  Every chunk except the last has
CXL_DCD_EVENT_MORE set, and the function returns at the first chunk that
fails.  By then the earlier chunks may already have completed.
discard_chain_groups() then removes every built group without sending a
Release DC.

If the device commits a More=1 chunk when it receives it, that capacity
stays assigned to the host with nothing tracking it.  It stays stranded
until a later release or rescan.  The changelog says the discarded groups
are ones the device has not been told are the host's.  That no longer
holds once a More=1 chunk has gone out.
```

#### CXL #13: Patch [10] cxl/extent: Handle DC Release Capacity events

- Severity: **Medium**
- Title: cxl/extent: cxl_flush_rm_tag_group() can never release DC capacity on a platform without cache invalidation
- Commit: 5f3a90b766b4481ac4d05986224c6d81f8b14aae
- Location: drivers/cxl/core/extent.c:515-527 (in cxl_flush_rm_tag_group())
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/extent.c b/drivers/cxl/core/extent.c
> index 2a66f0775d..ed0a176b8f 100644
> --- a/drivers/cxl/core/extent.c
> +++ b/drivers/cxl/core/extent.c
[ ... ]
> +int cxl_flush_rm_tag_group(struct cxl_dc_tag_group *group)
> +{
> +	int rc;
> +
> +	/*
> +	 * Invalidate CPU caches for the region before releasing the capacity
> +	 * back to the device so it cannot reassign the range while stale
> +	 * cached data lingers.  On failure do not release: leave the tag
> +	 * group intact and let the device retry.
> +	 */
> +	rc = cxl_region_invalidate_memregion(group->cxlr_dax->cxlr);
> +	if (rc)
> +		return rc;
```

- Explanation (verbatim):

```
Can a release ever succeed on a platform that cannot invalidate CPU
caches?

On an x86 guest, cpu_cache_has_invalidate_memregion() is always false.
There, cxl_region_invalidate_memregion() calls dev_WARN() and returns
-ENXIO on every call. A DC region can still reach this point:
auto-assembled regions are set to CXL_CONFIG_COMMIT in
cxl_region_attach() without going through __commit(). __commit() is the
only other place that checks for invalidation support.

When the flush fails, the group is kept and left out of the Release DC,
and the only log is a dev_dbg. Each retry by the device hits the same
permanent failure and prints another unratelimited WARN backtrace. The
host never returns the capacity.

cxl_dax_region_release_groups() ignores this same failure and releases
anyway. So a release the device asks for is refused forever, while a
teardown the host starts goes through. Should the two paths use the same
policy?
```

#### CXL #14: Patch [10] cxl/extent: Handle DC Release Capacity events

- Severity: **Medium**
- Title: cxl/extent: cxl_rm_pending() flushes the whole region once per released tag group
- Commit: 5f3a90b766b4481ac4d05986224c6d81f8b14aae
- Location: drivers/cxl/core/mbox.c:1686-1692 (in cxl_rm_pending())
- Quoted context (as printed by the tool):

```
> +
> +	cxl_rm_tag_group(group);
> +	return 0;
> +}
[ ... ]
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index 9625336f00..afd3867178 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
[ ... ]
> +static int cxl_rm_pending(struct cxl_memdev_state *mds)
> +{
[ ... ]
> +	list_for_each_entry(pos, pending, list) {
> +		struct cxl_dc_tag_group *group;
> +		struct range r;
> +
> +		rc = cxl_resolve_extent(mds, &pos->extent, &group);
[ ... ]
> +		rc = cxl_queue_group_release(group, &acks);
> +		if (rc < 0) {
> +			dev_dbg(dev, "DC release of tag %pUb deferred: %d\n",
> +				&group->uuid, rc);
> +			continue;
> +		}
> +	}
```

- Explanation (verbatim):

```
Does this flush the whole region once for every tag group in the chain?

cxl_flush_rm_tag_group() invalidates the full resource of
group->cxlr_dax->cxlr, not just the group's own range. On x86,
cpu_cache_invalidate_memregion() calls wbinvd_on_all_cpus() whatever
range it is given.

So a chain that names K groups in one dax region runs K broadcast
WBINVDs, and every one after the first is redundant. All of them run
under the memdev device lock and with cxl_rwsem.region held for read.
Any region create, commit or teardown on the host waits until they
finish. A deferred group is retried by the device and flushes again
each time.

cxl_dax_region_release_groups() invalidates once and then removes every
group. Could cxl_rm_pending() first resolve the groups, then invalidate
each distinct cxlr_dax once, and only then call cxl_rm_tag_group() on
each group?
```

#### CXL #15: Patch [11] cxl/region: Read existing extents when the dax region probes

- Severity: **Medium**
- Title: cxl/mbox: recovered-group release can return capacity a sibling region holds online
- Commit: 2268b8f7f61a1247300959881cdb93e76121a829
- Location: drivers/cxl/core/mbox.c:1485-1492 (in cxl_build_tag_group())
- Hunk: `@@ -1469,6 +1485,9 @@ static int cxl_build_tag_group(struct cxl_memdev_state *mds, const uuid_t *tag,`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index afd3867178..04318d1a29 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
[ ... ]
> @@ -1469,6 +1485,9 @@ static int cxl_build_tag_group(struct cxl_memdev_state *mds, const uuid_t *tag,
>  	mds->dc_chain.group = NULL;
>  	if (tag_group)
>  		cxl_rm_tag_group(tag_group);
> +	/* A fresh group is simply left out of the Add response */
> +	if (existing)
> +		cxl_release_recovered(mds, tag, group);
>  	return rc;
>  }
```

- Explanation (verbatim):

```
Can this release DPA that a group built earlier in the same scan still
holds?

When existing is true, a group that builds is queued on
dc_chain.tag_groups. It is only onlined at the end of cxl_add_pending().
Say the device lists the same range, or an overlapping one, under a
second tag, or as two untagged extents. cxlr_dax_classify_extent() then
matches it against the queued group and cxl_add_extent() returns -EEXIST
or -ENXIO.

That error sends Release DC for the whole failed group, including the
shared range. cxl_add_pending() then onlines the first group over
capacity the device was just told to take back. If that capacity is
handed to another host, both hosts use the same memory. On the fresh-add
path, the same failure only leaves the group out of the Add response.

Could ranges owned by a built or online group be filtered out before the
release, the way cxl_rm_pending() does with cxl_resolve_extent()?
```

#### CXL #16: Patch [11] cxl/region: Read existing extents when the dax region probes

- Severity: **Medium**
- Title: cxl: cxl_read_extent_list() trusts device total_extent_count without bound
- Commit: 2268b8f7f61a1247300959881cdb93e76121a829
- Location: drivers/cxl/core/mbox.c:2386-2400 (in cxl_read_extent_list())
- Hunk: `@@ -1469,6 +1485,9 @@ static int cxl_build_tag_group(struct cxl_memdev_state *mds, const uuid_t *tag,`
- Quoted context (as printed by the tool):

```
> +		/* Save initial data */
> +		if (first) {
> +			total_expected = le32_to_cpu(extents->total_extent_count);
> +			initial_gen_num = le32_to_cpu(extents->generation_num);
> +			first = false;
> +		}
> +
> +		nr_returned = le32_to_cpu(extents->returned_extent_count);
> +		if (nr_returned > max_extent_count ||
> +		    struct_size(extents, extent, nr_returned) > mbox_cmd.size_out) {
> +			dev_err(dev, "Extent list returned %u extents, asked for %u in %zu bytes\n",
> +				nr_returned, max_extent_count, mbox_cmd.size_out);
> +			return -EIO;
> +		}
> +		total_read += nr_returned;
```

- Explanation (verbatim):

```
Is total_extent_count from the device bounded anywhere?

The value comes from the first reply and is only compared with later
replies. A device can keep returning max_extent_count extents with the
same generation and total. That allows up to about 4G mailbox commands,
and stage_pending_extent() allocates one node per extent, all kept until
the loop ends.

All of this runs under cxl_memdev_rwsem, dc_chain.lock and
cxl_rwsem.region/dpa. Region detach, commit, teardown and the DC event
path all stall until the scan finishes or the system runs out of memory.

The u32 total_read += nr_returned is not clamped to
total_expected - total_read either, so it can wrap near U32_MAX and the
loop keeps going. The tag-group completion pass after the loop costs
O(recovered * outside) over the same device-sized lists.

Clamping total_expected to num_extents_supported from Get DC Config, and
rejecting nr_returned > total_expected - total_read, would bound this.
```

#### CXL #17: Patch [11] cxl/region: Read existing extents when the dax region probes

- Severity: **Medium**
- Title: cxl/mbox: cxl_release_recovered() releases DPA still held by a sibling recovered group
- Commit: 2268b8f7f61a1247300959881cdb93e76121a829
- Location: drivers/cxl/core/mbox.c:2443-2448 (in cxl_read_extent_list())
- Hunk: `@@ -1469,6 +1485,9 @@ static int cxl_build_tag_group(struct cxl_memdev_state *mds, const uuid_t *tag,`
- Quoted context (as printed by the tool):

```
> +	/* A tag group is recovered whole or released whole: complete each one */
> +	list_for_each_entry(pos, recovered, list) {
> +		import_uuid(&tag, pos->extent.uuid);
> +		if (!uuid_is_null(&tag))
> +			extract_tag_group(outside, &tag, recovered);
> +	}
```

- Explanation (verbatim):

```
Can this pull in extents that a sibling DC region on the same memdev has
online?

The extents moved from outside are not checked for ownership. Suppose
one of them belongs to a group online in another region. cxl_add_extent()
fails on it, either with CXL_EXT_DUPLICATE or with the cxlr_dax mismatch
in tag_group_insert_extent(). cxl_build_tag_group() ->
cxl_release_recovered() then sends Release DC for the whole list, which
includes the sibling's live extents.

One sequence that gets there:

1. Region A has tag T online. A's unbind fails its Release DC, so T stays
   accepted on the device while the host drops the group.
2. An Add for T inside region B's range passes register_tag_group() and
   T goes online in B.
3. A's dax driver rebinds. The scan finds T in A's range and pulls B's T
   extents into recovered.

The device then treats B's DPA as free and can reassign it. B's
dc_extent devices and any DAX mapping over them stay live. The Release
Capacity event path filters through cxl_resolve_extent() before it
acknowledges anything. This release path has no such filter.
```

#### CXL #18: Patch [11] cxl/region: Read existing extents when the dax region probes

- Severity: **Low**
- Title: cxl/region: cache-invalidation gate in cxl_region_add_existing_extents() fails probe with no log
- Commit: 2268b8f7f61a1247300959881cdb93e76121a829
- Location: drivers/cxl/core/region_dax.c:138-145 (in cxl_region_add_existing_extents())
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/region_dax.c b/drivers/cxl/core/region_dax.c
> index 8c8cb332e0..676aa0787a 100644
> --- a/drivers/cxl/core/region_dax.c
> +++ b/drivers/cxl/core/region_dax.c
[ ... ]
> +int cxl_region_add_existing_extents(struct cxl_dax_region *cxlr_dax)
> +{
> +	int rc;
> +
> +	/* Capacity that cannot be invalidated could never be given back */
> +	if (!cpu_cache_has_invalidate_memregion() &&
> +	    !IS_ENABLED(CONFIG_CXL_REGION_INVALIDATION_TEST))
> +		return -ENXIO;
```

- Explanation (verbatim):

```
Should this early return log why it fails?

On a host without memregion invalidation, such as an x86 guest, the DC
dax_region probe fails with -ENXIO. The return happens before the
dev_err() below, so the only trace is the generic driver core probe
failure. Every later Add event for the region is then refused with "dax
driver not ready, refusing", which points the admin at the wrong cause.
```

#### CXL #19: Patch [13] cxl/mem: Read the extent list when the DC event log overflows

- Severity: **Medium**
- Title: cxl/mem: cxl_dc_resync() runs after the drain, so post-overflow records join the stale chain
- Commit: 4c4040f522acaec79d61a659f43ab227852efece
- Location: drivers/cxl/core/mbox.c:1882-1888 (in cxl_mem_get_records_log())
- Hunk: `@@ -1879,8 +1882,10 @@ static void cxl_mem_get_records_log(struct cxl_memdev_state *mds,`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index 39d1020d40..0c835c8d19 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
[ ... ]
> @@ -1879,8 +1882,10 @@ static void cxl_mem_get_records_log(struct cxl_memdev_state *mds,
>  				cxl_handle_dcd_event_records(mds, &payload->records[i]);
>  		}
>  
> -		if (payload->flags & CXL_GET_EVENT_FLAG_OVERFLOW)
> +		if (payload->flags & CXL_GET_EVENT_FLAG_OVERFLOW) {
>  			trace_cxl_overflow(cxlmd, type, payload);
> +			resync |= type == CXL_EVENT_TYPE_DCD;
> +		}
```

- Explanation (verbatim):

```
Can records read later in this same drain still join the chain that the
overflow cut short?

This hunk only sets the local resync flag, and the loop keeps going.
After cxl_clear_event_record() frees space, the device can log a new Add
chain, and the same do/while loop reads it. handle_dcd_chain_event()
stages a record of the same type onto whatever chain is open. The new
chain's closing record then runs cxl_add_pending() over both chains and
clears them. When cxl_dc_resync() runs later, it finds no open chain, so
its abort never fires.

The host then sends one Add DC Response for both chains. It either
accepts a partial tag group from the truncated chain, or loses the valid
new chain too if the device rejects the merged response. Could the open
chain be aborted as soon as an overflow-flagged payload is seen, before
the following records are handled?
```

#### CXL #20: Patch [13] cxl/mem: Read the extent list when the DC event log overflows

- Severity: **Medium**
- Title: cxl/mem: cxl_dc_resync() runs outside event.log_lock and aborts a live chain
- Commit: 4c4040f522acaec79d61a659f43ab227852efece
- Location: drivers/cxl/core/mbox.c:1897-1902 (in cxl_mem_get_records_log())
- Hunk: `@@ -1892,6 +1897,8 @@ static void cxl_mem_get_records_log(struct cxl_memdev_state *mds,`
- Quoted context (as printed by the tool):

```
>  
>  		rc = cxl_clear_event_record(mds, type, payload);
>  		if (rc) {
> @@ -1892,6 +1897,8 @@ static void cxl_mem_get_records_log(struct cxl_memdev_state *mds,
>  	} while (nr_rec);
>  
>  	mutex_unlock(&mds->event.log_lock);
> +	if (resync)
> +		cxl_dc_resync(mds);
>  }
```

- Explanation (verbatim):

```
Is it safe to run the resync after event.log_lock is dropped? Another
drainer can start a new, valid chain before cxl_dc_resync() runs, and
the resync then aborts it.

More than one context can drain the DCD log. Each event vector's
cxl_event_thread() reads the whole status register and drains the DCD log
when CXLDEV_EVENT_STATUS_DCD is set. The probe-time drain in
cxl_event_config() also runs after cxl_irqsetup() has armed the vectors.
Only event.log_lock serializes a whole drain. The memdev device lock and
dc_chain.lock are held only for one record at a time.

IRQ thread A                        IRQ thread B
cxl_mem_get_records_log(DCD)
  sees OVERFLOW, resync = true
  mutex_unlock(&event.log_lock)
                                    cxl_mem_get_records_log(DCD)
                                      handle_dcd_chain_event()
                                        stages new Add, MORE set
cxl_dc_resync()
  pending_extents not empty
  cxl_dc_chain_abort()
    empty ADD_DC_RESPONSE
                                    <-- valid chain refused
                                      handle_dcd_chain_event()
                                        tail starts a fresh chain
                                        cxl_add_pending(tail only)

The device's offer is refused, and then the tail is accepted on its own
as an incomplete tag group. Host and device no longer agree on which
extents the host owns.

There is a related problem in the same path. Suppose an earlier batch
set resync and a later Get or Clear Event Records call fails and takes a
break path. The rest of the open chain is still in the log, not lost, but
the resync aborts the chain anyway. The next drain then treats the tail
as a new, partial chain.
```

#### CXL #21: Patch [13] cxl/mem: Read the extent list when the DC event log overflows

- Severity: **Medium**
- Title: cxl/mem: cxl_dc_resync() refuses a valid in-progress Add chain open at drain end
- Commit: 4c4040f522acaec79d61a659f43ab227852efece
- Location: drivers/cxl/core/mbox.c:2559-2574 (in cxl_dc_resync())
- Hunk: `@@ -1892,6 +1897,8 @@ static void cxl_mem_get_records_log(struct cxl_memdev_state *mds,`
- Quoted context (as printed by the tool):

```
> +static void cxl_dc_resync(struct cxl_memdev_state *mds)
> +{
> +	struct range all = { .end = U64_MAX };
> +	int retry = CXL_READ_EXTENT_LIST_RETRY;
> +	struct device *dev = mds->cxlds.dev;
> +	LIST_HEAD(listed);
> +	LIST_HEAD(unused);
> +	int rc;
> +
> +	guard(device)(&mds->cxlds.cxlmd->dev);
> +	guard(mutex)(&mds->dc_chain.lock);
> +
> +	/* The lost records may be the rest of an open chain: drop it too */
> +	if (!list_empty(&mds->dc_chain.pending_extents) ||
> +	    mds->dc_chain.discard)
> +		cxl_dc_chain_abort(mds);
```

- Explanation (verbatim):

```
Does an open chain at the end of the drain prove that the chain lost
records? Even with only one drainer, this check can refuse a valid Add
offer.

Chains stay open across drains by design: handle_dcd_chain_event() just
returns 0 when CXL_DCD_EVENT_MORE is set. Suppose that after the overflow
the device logs the head records of a new Add chain, and the drain reads
them before the device logs the closing record. This code then calls
cxl_dc_chain_abort(), which sends an empty Add DC Response.

When the tail records arrive, pending_extents is empty, so a fresh chain
starts and cxl_add_pending() accepts only the tail. That breaks the
all-or-none tag group rule. The device can also get a second Add
response for the same offer.
```

#### CXL #22: Patch [13] cxl/mem: Read the extent list when the DC event log overflows

- Severity: **Low**
- Title: cxl/mem: cxl_dc_resync() holds global cxl_rwsem.region across all retries
- Commit: 4c4040f522acaec79d61a659f43ab227852efece
- Location: drivers/cxl/core/mbox.c:2575-2581 (in cxl_dc_resync())
- Hunk: `@@ -1892,6 +1897,8 @@ static void cxl_mem_get_records_log(struct cxl_memdev_state *mds,`
- Quoted context (as printed by the tool):

```
> +
> +	guard(rwsem_read)(&cxl_rwsem.region);
> +
> +	do {
> +		drop_extent_group(&listed);
> +		rc = cxl_read_extent_list(mds, &all, &listed, &unused);
> +	} while (rc == -EAGAIN && --retry);
```

- Explanation (verbatim):

```
Does this need to hold the global cxl_rwsem.region, plus the memdev
device lock and dc_chain.lock, across every retry? Each full extent list
read can take several mailbox commands. Region writers on every CXL
device (commit, decode reset, detach, DC region teardown) stall for the
whole sequence.

cxl_process_extent_list() retries outside __cxl_process_extent_list(),
so it drops the locks between attempts. This loop could do the same.
```

#### CXL #23: Patch [13] cxl/mem: Read the extent list when the DC event log overflows

- Severity: **Low**
- Title: cxl/mem: cxl_dc_resync() only logs extent list read failure, never retries
- Commit: 4c4040f522acaec79d61a659f43ab227852efece
- Location: drivers/cxl/core/mbox.c:2582-2586 (in cxl_dc_resync())
- Hunk: `@@ -1892,6 +1897,8 @@ static void cxl_mem_get_records_log(struct cxl_memdev_state *mds,`
- Quoted context (as printed by the tool):

```
> +
> +	if (rc)
> +		dev_err(dev, "DC extent list not read after log overflow: %d\n", rc);
> +	else if (cxl_unlisted_group(mds, &listed))
> +		panic("%s: DC capacity forcibly released\n", dev_name(dev));
```

- Explanation (verbatim):

```
If cxl_read_extent_list() still fails after the retries, is the
forced-release check lost for good?

resync is a local variable in cxl_mem_get_records_log(), and the
overflowed records have already been cleared. Nothing in mds records that
a resync is still owed, so later drains without an overflow never repeat
the check. A Forced Capacity Release lost to the overflow then goes
unnoticed, and the host keeps using DPA capacity the device has revoked.
Getting -EAGAIN on every retry is plausible here, because the generation
number is likely to keep changing during the burst of DC activity that
caused the overflow.
```

#### CXL #24: Patch [14] Documentation/cxl: Document DCD extent handling

- Severity: **Low**
- Title: Documentation/cxl: chain-refusal list omits overflow abort in cxl_dc_resync()
- Commit: 2d9f4afdc9970c0da68bce0755704385c06a1ece
- Location: Documentation/driver-api/cxl/linux/cxl-driver.rst:737-741
- Hunk: `@@ -654,6 +654,170 @@ from HPA to DPA.  This is why they must be aware of the entire interleave set.`
- Quoted context (as printed by the tool):

```
> diff --git a/Documentation/driver-api/cxl/linux/cxl-driver.rst b/Documentation/driver-api/cxl/linux/cxl-driver.rst
> index 212df4fb8d..22b0aecfa7 100644
> --- a/Documentation/driver-api/cxl/linux/cxl-driver.rst
> +++ b/Documentation/driver-api/cxl/linux/cxl-driver.rst
> @@ -654,6 +654,170 @@ from HPA to DPA.  This is why they must be aware of the entire interleave set.
[ ... ]
> +A chain that cannot be completed is refused as a whole with an empty
> +Add Dynamic Capacity Response, so that the device can reclaim the
> +offer.  That happens when a record cannot be held, when a record of
> +another event type arrives inside the chain, and when the memdev driver
> +detaches while the chain is open.
```

- Explanation (verbatim):

```
Is this list of triggers complete?  After a DC event log overflow,
cxl_dc_resync() also calls cxl_dc_chain_abort() on any open chain.  An
open add chain is then refused with an empty response, and an open
release chain is dropped.

The overflow paragraph at the end of the section has a similar gap.  It
says the host reads the extent list again and treats unlisted extents as
forcibly released.  If that read still fails after its retries,
cxl_dc_resync() only logs "DC extent list not read after log overflow",
and no forced release is detected.
```

#### CXL #25: Patch [14] Documentation/cxl: Document DCD extent handling

- Severity: **Low**
- Title: Documentation/cxl: teardown text omits deleted-memdev drop and silent invalidation failure
- Commit: 2d9f4afdc9970c0da68bce0755704385c06a1ece
- Location: Documentation/driver-api/cxl/linux/cxl-driver.rst:768-775
- Hunk: `@@ -654,6 +654,170 @@ from HPA to DPA.  This is why they must be aware of the entire interleave set.`
- Quoted context (as printed by the tool):

```
> +The host returns every tag group of a region when the region's
> +:code:`dax_region` driver unbinds, after the DAX devices built over the
> +extents are gone, and when the :code:`dax_region` itself is removed.
> +It invalidates the region's cached lines, then returns each group with
> +a Release Dynamic Capacity command of its own.  This teardown cannot be
> +refused: if the invalidation fails, the failure is reported and the
> +groups are returned all the same.  A Release Dynamic Capacity command
> +that fails here is reported and recovered as described above.
```

- Explanation (verbatim):

```
Does this match cxl_dax_region_release_groups()?  If the memdev has been
deleted, cxlmd->cxlds is gone.  The groups are then dropped without any
Release Dynamic Capacity command, and only a dev_dbg() is printed.  The
device keeps counting that capacity as the host's.  A deleted memdev
cannot be bound again, so only a release from the fabric manager can
recover the capacity.

The statement that an invalidation failure is reported is also not always
true.  The return value of cxl_region_invalidate_memregion() is ignored
here.  When cxlr->params.res is NULL, that function returns -ENXIO
without logging anything.
```

#### CXL #26: Patch [14] Documentation/cxl: Document DCD extent handling

- Severity: **Low**
- Title: Documentation/cxl: release rules hide that cxl_resolve_extent() matches sub-ranges
- Commit: 2d9f4afdc9970c0da68bce0755704385c06a1ece
- Location: Documentation/driver-api/cxl/linux/cxl-driver.rst:797-800
- Hunk: `@@ -654,6 +654,170 @@ from HPA to DPA.  This is why they must be aware of the entire interleave set.`
- Quoted context (as printed by the tool):

```
> +A tag group is one logical allocation, so a request to release any
> +extent of a group releases the whole group.  Members the chain did not
> +name (an FM mistake or firmware bug) are returned with it.  Each extent
> +of a closed chain is handled as follows:
> +
> +* An extent that names an extent the host holds releases that extent's
> +  group: the region's cached lines are invalidated and the group's
> +  devices are removed.  If the invalidation fails the group is left out
> +  of the response, so the host keeps the capacity and the device may
> +  retry.
[ ... ]
> +* An extent that overlaps capacity the host holds without matching one
> +  of its extents (it straddles two extents, or the tag disagrees) is
> +  left out of the response, so the host keeps the capacity and the
> +  device may retry.
```

- Explanation (verbatim):

```
Should these rules say that a record covering only part of a held extent
releases the whole extent?  cxl_resolve_extent() counts a record as a
match when its DPA range lies inside a held extent (range_contains(), not
equality).  The whole group is then released, with each member's full
range.

A reader of these bullets would expect a partial record to be left out
of the response.  In fact the host gives back more capacity than the
device asked for.
```

#### CXL #27: Patch [15] cxl/mem: Expose dynamic ram 1 partition in sysfs

- Severity: **Medium**
- Title: cxl/pci: unserialized cxl_memdev_update_perf() from cxl_pci_probe() races endpoint probe
- Commit: b778f9ac471ddcd68c14e2f706a8aab19305ff9f
- Location: drivers/cxl/pci.c:1029-1039 (in cxl_pci_probe())
- Hunk: `@@ -1029,10 +1029,15 @@ static int cxl_pci_probe(struct pci_dev *pdev, const struct pci_device_id *id)`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/pci.c b/drivers/cxl/pci.c
> index 29541b8f79..931ebf3810 100644
> --- a/drivers/cxl/pci.c
> +++ b/drivers/cxl/pci.c
[ ... ]
> @@ -1029,10 +1029,15 @@ static int cxl_pci_probe(struct pci_dev *pdev, const struct pci_device_id *id)
>  	if (rc)
>  		dev_dbg(&pdev->dev, "No CXL FWCTL setup\n");
>  
> +	dcd_supported = cxl_dcd_supported(mds);
>  	rc = cxl_event_config(host_bridge, mds, irq_avail);
>  	if (rc)
>  		return rc;
>  
> +	/* cxl_event_config() may have disabled DCD; dynamic_ram_1 is keyed on it */
> +	if (dcd_supported && !cxl_dcd_supported(mds))
> +		cxl_memdev_update_perf(cxlmd);
```

- Explanation (verbatim):

```
Can this call race with the cxl_memdev_update_perf() call made by the
endpoint probe, and leave the memdev's ram/ or pmem/ attributes
missing?

The memdev is registered earlier, in devm_cxl_add_classdev(), and
cxl_pci probes asynchronously. So cxl_mem can bind the memdev from
another thread, such as the cxl_bus_rescan() work, while
cxl_event_config() is still sending mailbox commands. That thread holds
the memdev device lock, but this call takes no lock, and neither does
cxl_memdev_update_perf(). Until now the endpoint probe was the only
caller for a given memdev.

In update mode, create_files() removes each file and then adds it back
as two separate steps. An add that fails with -EEXIST makes it remove
every file in the group:

cxl_pci probe                     cxl_mem probe (kworker)
                                  cxl_endpoint_port_probe()
                                    cxl_endpoint_parse_cdat()
                                      cxl_memdev_update_perf()
                                        create_files(ram group)
                                          kernfs_remove_by_name(qos_class)
cxl_memdev_update_perf()
  create_files(ram group)
    kernfs_remove_by_name(qos_class)
                                          sysfs_add_file_mode_ns(qos_class)
    sysfs_add_file_mode_ns(qos_class)
      -EEXIST, sysfs_warn_dup()
    remove_files(parent, ram group)  <-- ram/size, ram/qos_class gone

The result is a stack dump from sysfs_warn_dup(), and ram/size and
ram/qos_class stay missing until some later update recreates them.
dynamic_ram_1/shareable and read_only can end up wrong the same way,
since the endpoint side is changing them from hidden to visible.
mds->dcd_supported is also a plain bool that both threads write
through cxl_disable_dcd() without a lock.

Would it be enough to update only the dynamic_ram_1 group here and do
it under the memdev device_lock? Another option is to settle whether
DCD stays enabled before the memdev is registered.
```

#### CXL #28: Patch [16] cxl/region/extent: Expose dc_extent information in sysfs

- Severity: **Low**
- Title: cxl/extent: dc_extent_visible() reads memdev cxlds->part instead of cxlr->shareable
- Commit: 82eee9854a28490012148c7cd77c84f692d9fae9
- Location: drivers/cxl/core/extent.c:43-54 (in dc_extent_visible())
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/extent.c b/drivers/cxl/core/extent.c
> index fc03191024..bb4cdf8dfd 100644
> --- a/drivers/cxl/core/extent.c
> +++ b/drivers/cxl/core/extent.c
[ ... ]
> +static umode_t dc_extent_visible(struct kobject *kobj, struct attribute *a,
> +				 int n)
> +{
> +	struct cxl_dc_extent *dc_extent = to_cxl_dc_extent(kobj_to_dev(kobj));
> +	struct cxl_dax_region *cxlr_dax = dc_extent->group->cxlr_dax;
> +	struct cxl_endpoint_decoder *cxled = cxlr_dax->cxled;
> +	struct cxl_dev_state *cxlds = cxlr_dax->cxlmd->cxlds;
> +
> +	/* The device assigns the sequence only on a shareable partition */
> +	if (a == &dev_attr_shared_extn_seq.attr &&
> +	    !cxlds->part[cxled->part].shareable)
> +		return 0;
```

- Explanation (verbatim):

```
Does this need to touch memdev driver state? The struct cxl_dax_region
comment says "The memdev's driver state is used under cxl_memdev_rwsem
only", and cxl_memdev_shutdown() clears cxlmd->cxlds under that rwsem.
dc_extent_visible() takes no lock and does not check cxlds for NULL.

This is safe today only because of the callers. The scan path,
__cxl_process_extent_list(), already holds cxl_memdev_rwsem and has
checked cxlds. The event IRQ path is freed before the memdev is shut
down. Nothing in the callback enforces either condition.

cxlr_dax->cxlr->shareable holds the same information.
cxl_region_attach() rejects any decoder whose partition shareable flag
differs from cxlr->shareable. Checking the region's flag here would
avoid both the lock question and reaching into cxlds->part[].
```

#### CXL #29: Patch [19] tools/testing/cxl: Make event logs dynamic

- Severity: **Low**
- Title: cxl/test: CXL_TEST_EVENT_CNT_MAX of 16 does not match the 15-entry ring
- Commit: 31af7d957c2469541e87c77570a06b45f8a1d7af
- Location: tools/testing/cxl/test/mem.c:141-146
- Hunk: `@@ -141,18 +141,26 @@ static struct {`
- Quoted context (as printed by the tool):

```
> diff --git a/tools/testing/cxl/test/mem.c b/tools/testing/cxl/test/mem.c
> index c740372bda..b6147fa3c4 100644
> --- a/tools/testing/cxl/test/mem.c
> +++ b/tools/testing/cxl/test/mem.c
> @@ -141,18 +141,26 @@ static struct {
>  
>  #define PASS_TRY_LIMIT 3
>  
> -#define CXL_TEST_EVENT_CNT_MAX 15
> +#define CXL_TEST_EVENT_CNT_MAX 16
> +/* 1 extra slot to accommodate that handles can't be 0 */
> +#define CXL_TEST_EVENT_ARRAY_SIZE (CXL_TEST_EVENT_CNT_MAX + 1)
```

- Explanation (verbatim):

```
Does this ring really hold 16 events? mes_add_event() treats the log as
full when event_inc_handle(last_handle) == current_handle. That keeps
one slot empty on top of the unused handle 0.

Starting from current_handle = last_handle = 1, events go into handles
1..15 and the 16th add overflows. A later DCD test that sizes its event
counts from CXL_TEST_EVENT_CNT_MAX would be off by one.

There is a related change in the test data. cxl_mock_add_event_logs()
gains a mem_module record in the FAIL log, so that log now gets 18 adds
instead of 17. With room for 15, the stored records change (two
mem_module records, one fewer hardware_replace). The overflow count
also goes from 2 to 3. Is that intended?
```

#### CXL #30: Patch [19] tools/testing/cxl: Make event logs dynamic

- Severity: **Low**
- Title: cxl/test: mock_clear_event() drops the over-clear check; excess clear succeeds
- Commit: 31af7d957c2469541e87c77570a06b45f8a1d7af
- Location: tools/testing/cxl/test/mem.c:358-360 (in mock_clear_event())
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
```

- Explanation (verbatim):

```
With this check removed, does clearing more records than are pending
still fail? The new order loop below stops quietly at last_handle.
mes_del_event() only logs a dev_err() for an empty slot, so
mock_clear_event() returns 0.

Clearing pending records that the host never read also succeeds now,
because mock_get_event() does not track what it returned. A host-side
regression in cxl_clear_event_record() would no longer fail the
cxl-events test. The commit message does not mention dropping this
check.
```

#### CXL #31: Patch [19] tools/testing/cxl: Make event logs dynamic

- Severity: **Medium**
- Title: cxl/test: mock_clear_event() passes unchecked handles to mes_del_event() OOB index
- Commit: 31af7d957c2469541e87c77570a06b45f8a1d7af
- Location: tools/testing/cxl/test/mem.c:382-383 (in mock_clear_event())
- Hunk: `@@ -354,25 +379,12 @@ static int mock_clear_event(struct device *dev, struct cxl_mbox_cmd *cmd)`
- Quoted context (as printed by the tool):

```
> +	guard(write_lock)(&log->lock);
>  
>  	/* Check handle order prior to clearing events */
> -	for (nr = 0, handle = event_get_clear_handle(log);
> -	     nr < pl->nr_recs;
> -	     nr++, handle++) {
> +	handle = log->current_handle;
> +	for (nr = 0; nr < pl->nr_recs && handle != log->last_handle;
> +	     nr++, handle = event_inc_handle(handle)) {
[ ... ]
> @@ -354,25 +379,12 @@ static int mock_clear_event(struct device *dev, struct cxl_mbox_cmd *cmd)
>  		log->nr_overflow = 0;
>  
>  	/* Clear events */
> -	log->clear_idx += pl->nr_recs;
> -	return 0;
> -}
[ ... ]
> +	for (nr = 0; nr < pl->nr_recs; nr++)
> +		mes_del_event(dev, log, le16_to_cpu(pl->handles[nr]));
```

- Explanation (verbatim):

```
Can this index past the end of log->events[]? The order check above
stops at last_handle without failing, and on an empty log it checks
nothing. This loop still passes all pl->nr_recs handles to
mes_del_event(). That function uses the u16 handle directly as an index
into the 17-entry log->events[] array.

A handle of 17 or more reads into the next mock_logs[] entry or past it.
If the slot it reads is not NULL, mes_del_event() writes NULL there,
advances current_handle and calls devm_kfree() on the pointer it found.
current_handle can also move past last_handle. After that,
mock_get_event() dereferences a NULL cur.

The in-kernel host only sends back handles that Get Event returned, so
normal tests do not hit this. However, CLEAR_EVENT_RECORD is not in
cxl_disabled_raw_commands[]. With CONFIG_CXL_MEM_RAW_COMMANDS, a RAW
CXL_MEM_SEND_COMMAND to a mock memdev can pass any nr_recs and handles.

One fix is to reject an nr_recs larger than the number of pending
events, and to bound the handle in mes_del_event() to
1..CXL_TEST_EVENT_ARRAY_SIZE - 1.
```

#### CXL #32: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: dc_accept_extent() returns -ENOMEM for an unoffered extent
- Commit: 3408b0ab8215cf5833b9410cb26a2facfbfe1110
- Location: tools/testing/cxl/test/mem.c:743-749 (in dc_accept_extent())
- Hunk: `@@ -622,6 +666,247 @@ static int cxl_mock_event_trigger(struct device *dev)`
- Quoted context (as printed by the tool):

```
> diff --git a/tools/testing/cxl/test/mem.c b/tools/testing/cxl/test/mem.c
> index b6147fa3c4..04e438528e 100644
> --- a/tools/testing/cxl/test/mem.c
> +++ b/tools/testing/cxl/test/mem.c
[ ... ]
> @@ -622,6 +666,247 @@ static int cxl_mock_event_trigger(struct device *dev)
>  	return 0;
>  }
>  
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
Should this return -EINVAL instead of -ENOMEM? An extent that was never
offered, or has the wrong length, is an Invalid Physical Address case.
The overlap check below and mock_dc_release() both return -EINVAL here.
With -ENOMEM, host-side tests that check the error code see an
allocation failure.
```

#### CXL #33: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: pre_ext_info and dcd_event_rec_template lack static
- Commit: 3408b0ab8215cf5833b9410cb26a2facfbfe1110
- Location: tools/testing/cxl/test/mem.c:815-821 (in inject_prev_extents())
- Hunk: `@@ -622,6 +666,247 @@ static int cxl_mock_event_trigger(struct device *dev)`
- Quoted context (as printed by the tool):

```
> +/* Pretend to have some previous accepted extents */
> +struct pre_ext_info {
> +	u64 offset;
> +	u64 length;
> +	const char *tag;
> +} pre_ext_info[] = {
[ ... ]
> +static int inject_prev_extents(struct device *dev, u64 base_dpa)
> +{
> +	struct cxl_mockmem_data *mdata = dev_get_drvdata(dev);
> +	int rc;
> +
> +	dev_dbg(dev, "Adding %ld pre-extents for testing\n",
> +		ARRAY_SIZE(pre_ext_info));
```

- Explanation (verbatim):

```
This isn't a bug, but pre_ext_info[] and dcd_event_rec_template are only
used in this file, so they could be static, and sparse warns about both.
dcd_event_rec_template could also be const.

ARRAY_SIZE() gives a size_t, so the format here should be %zu rather than
%ld. Otherwise 32-bit builds get -Wformat warnings.
```

#### CXL #34: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: new DC mock mailbox handlers never validate cmd->size_in
- Commit: 3408b0ab8215cf5833b9410cb26a2facfbfe1110
- Location: tools/testing/cxl/test/mem.c:1898-1910 (in mock_get_supported_features())
- Hunk: `@@ -1613,6 +1898,240 @@ static int mock_get_supported_features(struct cxl_mockmem_data *mdata,`
- Quoted context (as printed by the tool):

```
> @@ -1613,6 +1898,240 @@ static int mock_get_supported_features(struct cxl_mockmem_data *mdata,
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
Can a raw mailbox command with a short or empty payload crash these
handlers? None of the new DC handlers check cmd->size_in.

With CONFIG_CXL_MEM_RAW_COMMANDS, cxl_mem_raw_command_allowed() does not
block the DC opcodes. For a zero-length payload, cxl_mbox_cmd_ctor()
leaves payload_in NULL, so mock_get_dc_config() and
mock_get_dc_extent_list() dereference a NULL pointer.

mock_add_dc_response() and mock_dc_release() also walk req->extent_list[]
up to the caller's extent_list_size. A short payload makes them read
past the vmalloc'd input buffer. The existing mock handlers all check
size_in first, and the new ones could do the same.
```

#### CXL #35: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: mock_add_dc_response() commits accepted extents partially on mid-list error
- Commit: 3408b0ab8215cf5833b9410cb26a2facfbfe1110
- Location: tools/testing/cxl/test/mem.c:2035-2052 (in mock_add_dc_response())
- Hunk: `@@ -1613,6 +1898,240 @@ static int mock_get_supported_features(struct cxl_mockmem_data *mdata,`
- Quoted context (as printed by the tool):

```
> +static int mock_add_dc_response(struct device *dev,
> +				struct cxl_mbox_cmd *cmd)
> +{
[ ... ]
> +		if (ext) {
> +			if (!first && ext->offer_seq < last_offer_seq) {
> +				dev_err(dev, "Add-DC-Response out of order at extent %#llx\n",
> +					start);
> +				return -EINVAL;
> +			}
> +			last_offer_seq = ext->offer_seq;
> +			first = false;
> +		}
> +
> +		rc = dc_accept_extent(dev, start, length);
> +		if (rc)
> +			return rc;
> +	}
> +
> +	dc_clear_sent(dev);
> +	return 0;
> +}
```

- Explanation (verbatim):

```
Can an error part way through the list leave only part of the response
committed? Every successful dc_accept_extent() moves its extent into
dc_accepted_exts and bumps dc_ext_generation immediately. If a later
entry then fails the order check or dc_accept_extent(), the function
returns. The earlier entries stay accepted and dc_clear_sent() never
runs.

The host treats a failed Add DC Response as a refusal of every extent:
handle_dcd_chain_event() calls discard_chain_groups(). Get DC Extent List
still reports the partially accepted extents, so host and mock disagree
in exactly the duplicate and overlap tests this check was added for. The
offers left in dc_sent_extents also make new_extent_valid() reject later
injects at the same DPA.

mock_dc_release() validates the whole list before it changes anything.
The add path could do the same, and also check for overlaps between
entries in the same list.
```

#### CXL #36: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: mock_add_dc_response() ignores More flag, drops pending offers
- Commit: 3408b0ab8215cf5833b9410cb26a2facfbfe1110
- Location: tools/testing/cxl/test/mem.c:2035-2052 (in mock_add_dc_response())
- Hunk: `@@ -1613,6 +1898,240 @@ static int mock_get_supported_features(struct cxl_mockmem_data *mdata,`
- Quoted context: same as the previous finding (the tool printed this finding directly after the previous one, with no new quote):

```
> +static int mock_add_dc_response(struct device *dev,
> +				struct cxl_mbox_cmd *cmd)
> +{
[ ... ]
> +		if (ext) {
> +			if (!first && ext->offer_seq < last_offer_seq) {
> +				dev_err(dev, "Add-DC-Response out of order at extent %#llx\n",
> +					start);
> +				return -EINVAL;
> +			}
> +			last_offer_seq = ext->offer_seq;
> +			first = false;
> +		}
> +
> +		rc = dc_accept_extent(dev, start, length);
> +		if (rc)
> +			return rc;
> +	}
> +
> +	dc_clear_sent(dev);
> +	return 0;
> +}
```

- Explanation (verbatim):

```
Does this also drop offers the host will accept in its next chunk?
send_dc_response() splits a large accept list into payload-sized chunks
and sets CXL_DCD_EVENT_MORE on every chunk except the last.

mock_add_dc_response() ignores req->flags and calls dc_clear_sent() after
every chunk, which frees the extents that are still pending. The next
chunk then fails in dc_accept_extent() with "not found". A valid chained
response therefore fails as soon as the accepted set no longer fits in
one payload.

Should dc_clear_sent() run only on a response that has More clear?
```

#### CXL #37: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: cxl_mock_mem_probe() ignores cxl_configure_dcd() failure
- Commit: 3408b0ab8215cf5833b9410cb26a2facfbfe1110
- Location: tools/testing/cxl/test/mem.c:2404-2414 (in cxl_mock_mem_probe())
- Hunk: `@@ -1859,6 +2404,15 @@ static int cxl_mock_mem_probe(struct platform_device *pdev)`
- Quoted context (as printed by the tool):

```
> @@ -1859,6 +2404,15 @@ static int cxl_mock_mem_probe(struct platform_device *pdev)
>  	if (rc)
>  		return rc;
>  
> +	/*
> +	 * cxl_walk_cel() forces DCD off until the dax plumbing lands; the
> +	 * mock devices are the one place the extent handling can be
> +	 * exercised before then, so enable it for them here.
> +	 */
> +	mds->dcd_supported = true;
> +	if (cxl_dcd_supported(mds))
> +		cxl_configure_dcd(mds, &range_info);
```

- Explanation (verbatim):

```
Should the return value of cxl_configure_dcd() be checked? When it fails,
cxl_pci_probe() calls cxl_disable_dcd(). Here a failure leaves
dcd_supported set with no DC partition, which the real driver never
does, and the test never sees the failure.

Also, cxl_dcd_supported() is always true right after dcd_supported is
set.
```

#### CXL #38: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: inject path logs Add Capacity event after mark_extent_sent() drops it
- Commit: 3408b0ab8215cf5833b9410cb26a2facfbfe1110
- Location: tools/testing/cxl/test/mem.c:2626-2631 (in mark_extent_sent())
- Hunk: `@@ -1968,11 +2522,393 @@ static ssize_t sanitize_timeout_store(struct device *dev,`
- Quoted context (as printed by the tool):

```
> @@ -1968,11 +2522,393 @@ static ssize_t sanitize_timeout_store(struct device *dev,
[ ... ]
> +static void mark_extent_sent(struct device *dev, unsigned long long start)
> +{
[ ... ]
> +	ext->offer_seq = mdata->dc_offer_seq++;
> +	if (xa_insert(&mdata->dc_sent_extents, ext->dpa_start, ext, GFP_KERNEL)) {
> +		dev_err(dev, "Failed to mark extent %#llx sent\n", ext->dpa_start);
> +		kfree(ext);
> +	}
> +}
```

- Explanation (verbatim):

```
Should this failure be passed back to the caller? mark_extent_sent()
frees the extent when xa_insert() fails. __dc_inject_extent_store()
still logs the Add Capacity event and returns count. The host then
accepts an extent the mock no longer tracks, and its Add DC Response
fails with "not found".

This can happen because new_extent_valid(), add_fm_extent() and
mark_extent_sent() each take ext_lock separately. Two concurrent injects
of the same start can both pass new_extent_valid(), and the second insert
into dc_sent_extents then fails with -EBUSY.

The opposite case is also possible. If log_dc_event() fails after
mark_extent_sent() succeeded, the extent stays in dc_sent_extents with no
event ever offered, but the write returns an error.
```

#### CXL #39: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: __dc_inject_extent_store() comment contradicts the parsed format
- Commit: 3408b0ab8215cf5833b9410cb26a2facfbfe1110
- Location: tools/testing/cxl/test/mem.c:2632-2637
- Hunk: `@@ -1968,11 +2522,393 @@ static ssize_t sanitize_timeout_store(struct device *dev,`
- Quoted context (as printed by the tool):

```
> +
> +/*
> + * Format <start>:<length>:<tag>:<more_flag>
> + *
> + * start and length must be a multiple of the configured partition block size.
> + * Tag can be any string up to 16 bytes.
```

- Explanation (verbatim):

```
This comment does not match the parser. parse_tag() accepts only "", "0"
or a UUID string, not any string up to 16 bytes. The format also leaves
out the optional fifth :<seq> field that the function parses.
```

#### CXL #40: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: dc_clear_sent() frees concurrently injected not-yet-reported offers
- Commit: 3408b0ab8215cf5833b9410cb26a2facfbfe1110
- Location: tools/testing/cxl/test/mem.c:2728-2730 (in __dc_inject_extent_store())
- Hunk: `@@ -1968,11 +2522,393 @@ static ssize_t sanitize_timeout_store(struct device *dev,`
- Quoted context (as printed by the tool):

```
> +	mark_extent_sent(dev, start);
> +	rc = log_dc_event(mdata, DCD_ADD_CAPACITY, start, length, uuid_str,
> +			  shared_extn_seq, more);
```

- Explanation (verbatim):

```
Can a concurrent inject free this extent before its event reaches the
host? ext_lock is dropped between mark_extent_sent() and log_dc_event(),
and dc_clear_sent() frees everything still in dc_sent_extents:

CPU0 (inject A)                   CPU1 (inject B)
__dc_inject_extent_store()
  mark_extent_sent(A)
                                  __dc_inject_extent_store()
                                    log_dc_event(B)
                                      cxl_mem_get_event_records()
                                        ...
                                          mock_add_dc_response()
                                            dc_clear_sent()
                                              kfree(A)
  log_dc_event(A)
    ...
      dc_accept_extent(A)
        <-- "not found"

The host's response for A then fails and the test fails for no real
reason. A More chain that is still being built has the same problem if a
response to another chain arrives in the middle.
```

#### CXL #41: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Low**
- Title: cxl/test: dc_inject_shared_extent is a no-op, extent->shared never read
- Commit: 3408b0ab8215cf5833b9410cb26a2facfbfe1110
- Location: tools/testing/cxl/test/mem.c:2747-2753 (in dc_inject_shared_extent_store())
- Hunk: `@@ -1968,11 +2522,393 @@ static ssize_t sanitize_timeout_store(struct device *dev,`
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
Does dc_inject_shared_extent behave any differently from
dc_inject_extent? The shared flag only ends up in extent->shared in
__add_extent(), and nothing reads that field. Both attributes produce the
same event record and the same mock state.

The flag should either change what the mock emits, or the attribute and
the field could be removed.
```

#### CXL #42: Patch [20] tools/testing/cxl: Add DC Regions to mock mem data

- Severity: **Medium**
- Title: cxl/test: dc_force_del_extent sysfs write panics kernel via forced-release event
- Commit: 3408b0ab8215cf5833b9410cb26a2facfbfe1110
- Location: tools/testing/cxl/test/mem.c:2861-2868 (in dc_force_del_extent_store())
- Hunk: `@@ -1968,11 +2522,393 @@ static ssize_t sanitize_timeout_store(struct device *dev,`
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
Does any write to dc_force_del_extent panic the test machine?
log_dc_event() processes the record synchronously through
cxl_mem_get_event_records(). Because the mock now sets dcd_supported,
the record reaches the host handler, which panics on this event type:

drivers/cxl/core/mbox.c:cxl_handle_dcd_event_records() {
    ...
	case DCD_FORCED_CAPACITY_RELEASE:
		panic("%s: DC capacity forcibly released\n", dev_name(dev));
    ...
}

So the attribute can only ever trigger a panic. The host never sees the
accepted-list change that dc_drop_accepted() makes.
```


## DAX half: `cxl-half-r17..squashed-r17` (10 patches, exit 0)

Tool token line: `Tokens: 23258128 in / 617867 out / 17416839 cached`

### Tool summary (verbatim)

```
  Critical: 0  High: 0  Medium: 6  Low: 18

  --- Patch [1] cxl + dax: Surface dax_resources on DCD Add Capacity events ---
  [Low] dax: dax_region_add_resource() exported but never called

  --- Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events ---
  [Medium] cxl: forced resync panics on -ENOMEM from cxl_dax_group_rm(), not only -EBUSY
  [Medium] cxl: forced release ignored when __cxl_dc_resync() cannot read the extent list
  [Medium] cxl: forced chain aborted in handle_dcd_chain_event() skips __cxl_dc_resync()
  [Low] cxl: __cxl_dc_resync() prototype separates cxl_rm_pending() from its comment
  [Low] cxl: __cxl_dc_resync() invalidates region caches and sends Release DC per group
  [Low] cxl: __cxl_dc_resync() rescans all of cxl_dc_groups for each removed group
  [Low] dax: exported dax_region_rm_resource() has no in-tree caller
  [Low] cxl: __cxl_dc_resync() declaration splits cxl_rm_pending() from its comment
  [Medium] cxl: cxl_flush_rm_tag_group() invalidates caches before the dax use_cnt gate

  --- Patch [3] dax/bus: Factor out dev dax resize logic ---
  [Low] dax/bus: dev_dax_resize_static() returns resource_size_t byte count as ssize_t

  --- Patch [4] dax/bus: Add uuid sysfs attribute to dax devices ---
  [Low] dax: uuid ABI entry has stale KernelVersion v7.3 and Date June 2026

  --- Patch [6] dax/bus: Tag-aware uuid claim and show on DC dax devices ---
  [Medium] dax/bus: uuid_store() claims extents for a dev_dax that delete_store() already invalidated
  [Low] dax/bus: dev_dax_visible() makes align read-only on DCD devices undisclosed
  [Low] dax/bus: uuid_claim_tagged() rollback unregisters mapping devices under dax_region_rwsem
  [Low] dax/bus: uuid_claim_untagged() gives up after first misaligned untagged extent

  --- Patch [7] dax: Refuse writable opens of read-only dynamic capacity ---
  [Low] dax: fsdev_open() read-only check is bypassed because fsdev_dax_from_file() ignores f_mode

  --- Patch [9] cxl/mem: Enable dynamic capacity support ---
  [Low] cxl/mbox: DCD Add DC Response/Release DC not blocked in RAW cmd list
  [Medium] cxl: cxl_dcd_dsmas_missing() disables DCD but leaves the device's DCD interrupt policy armed

  --- Patch [10] .github: add ndctl-test-runner ---
  [Low] ci: shell injection via ${{ }} interpolation in run step exposing GH_TOKEN
  [Low] ci: personal GitHub Actions workflow with hardcoded private forks added to tree
  [Low] ci: commit message cites pmem/ndctl-test-runner but workflow uses anisa-su993 repo
  [Low] ci: default ndctl branch dcd-v8 duplicated in input default and run fallback
  [Low] ci: push trigger lacks repository guard, so fork dcd-* pushes always fail
```

### Findings (inline-review order)

#### DAX #1: Patch [1] cxl + dax: Surface dax_resources on DCD Add Capacity events

- Severity: **Low**
- Title: dax: dax_region_add_resource() exported but never called
- Commit: dae0181de94c07e7b75fc6a8855d8ea9831296b2
- Location: drivers/dax/bus.c:251-260 (in dax_region_add_resource())
- Hunk: `@@ -182,6 +182,145 @@ static bool is_dcd(struct dax_region *dax_region)`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/dax/bus.c b/drivers/dax/bus.c
> index b74ce33272..9eb8ad24f7 100644
> --- a/drivers/dax/bus.c
> +++ b/drivers/dax/bus.c
> @@ -182,6 +182,145 @@ static bool is_dcd(struct dax_region *dax_region)
[ ... ]
> +int dax_region_add_resource(struct dax_region *dax_region,
> +			    struct device *device,
> +			    resource_size_t start, resource_size_t length,
> +			    const uuid_t *tag, u16 seq_num)
> +{
> +	guard(rwsem_write)(&dax_region_rwsem);
> +	return __dax_region_add_resource(dax_region, device, start, length,
> +					 tag, seq_num);
> +}
> +EXPORT_SYMBOL_GPL(dax_region_add_resource);
```

- Explanation (verbatim):

```
Does anything call dax_region_add_resource()?  Nothing in this patch
does, and neither do the later patches in the series.  The only add
path, cxl_dax_group_add(), calls dax_region_add_resources(), which uses
the static __dax_region_add_resource() directly.

That leaves an exported entry point that nothing uses and that
duplicates dax_region_add_resources(dax_region, &spec, 1, tag).  Could
the wrapper, its export and its prototype in dax-private.h be dropped?
```

#### DAX #2: Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events

- Severity: **Medium**
- Title: cxl: cxl_flush_rm_tag_group() invalidates caches before the dax use_cnt gate
- Commit: 02ce0ac6787ed329100e51a5e4dadfb8949fd05e
- Location: drivers/cxl/core/extent.c:669-687 (in cxl_flush_rm_tag_group())
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/extent.c b/drivers/cxl/core/extent.c
> index 6fc842c0c2..34f778dc51 100644
> --- a/drivers/cxl/core/extent.c
> +++ b/drivers/cxl/core/extent.c
[ ... ]
> -int cxl_flush_rm_tag_group(struct cxl_dc_tag_group *group)
> +int cxl_flush_rm_tag_group(struct cxl_dc_tag_group *group, bool forced)
>  {
>  	int rc;
> 
>  	/*
>  	 * Invalidate CPU caches for the region before releasing the capacity
>  	 * back to the device so it cannot reassign the range while stale
> -	 * cached data lingers.  On failure do not release: leave the tag
> -	 * group intact and let the device retry.
> +	 * cached data lingers.
>  	 */
>  	rc = cxl_region_invalidate_memregion(group->cxlr_dax->cxlr);
> -	if (rc)
> +	if (rc) {
> +		if (!forced)
> +			return rc;
> +		dev_err(&group->cxlr_dax->dev,
> +			"Tag %pUb: cache invalidation failed (%d); the device took the capacity back regardless\n",
> +			&group->uuid, rc);
> +	}
> +
> +	rc = cxlr_notify_extent(group, DCD_RELEASE_CAPACITY);
```

- Explanation (verbatim):

```
Can dirty lines for the released capacity survive the release here?  The
invalidation runs before dax_region_rm_resources() checks use_cnt under
dax_region_rwsem.  cxl_rm_pending() holds only cxl_rwsem.region and the
chain mutex, so neither excludes dax sysfs:

CPU0 (Release Capacity event)        CPU1 (admin, dax sysfs)
cxl_rm_pending()
  cxl_flush_rm_tag_group()
    cxl_region_invalidate_memregion()
                                     dev_dax mapping dirties lines
                                     unbind dev_dax driver
                                     delete dev_dax
                                       unregister_dev_dax()
                                         trim_dev_dax_range()
                                           use_cnt--
    cxlr_notify_extent(RELEASE)
      dax_region_rm_resources()
        use_cnt == 0, release
  Release DC sent to device
                                     <-- dirty lines never invalidated

Unbinding the dev_dax driver does not write back or invalidate CPU
caches.  Once the device reassigns that DPA, a later writeback of those
lines silently corrupts the new owner's data.  Could the dax resources
be removed first, since they can no longer be claimed after that, and
the region invalidated after that but before the response is sent?
```

#### DAX #3: Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events

- Severity: **Low**
- Title: cxl: __cxl_dc_resync() declaration splits cxl_rm_pending() from its comment
- Commit: 02ce0ac6787ed329100e51a5e4dadfb8949fd05e
- Location: drivers/cxl/core/mbox.c:1716-1721 (in cxl_rm_pending())
- Hunk: `@@ -1684,6 +1716,8 @@ static int count_release_acks(struct cxl_memdev_state *mds,`
- Quoted context (as printed by the tool):

```
> +	if (rc) {
> +		/*
> +		 * dax layer refused (-EBUSY) or failed (-ENOMEM, etc.).  Do
> +		 * not proceed to tear down the tag group — leave its
> +		 * dax_resources alive so we do not free them out from under
> +		 * live dev_dax ranges.  The device will retry the release.
> +		 */
>  		return rc;
> +	}
[ ... ]
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index 85460c4fb0..74d6fd73cb 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
[ ... ]
> @@ -1684,6 +1716,8 @@ static int count_release_acks(struct cxl_memdev_state *mds,
>   * it outgrows the mailbox payload), allocated before the first teardown:
>   * the groups are gone by then, so only the device can still refuse it.
>   */
> +static void __cxl_dc_resync(struct cxl_memdev_state *mds);
> +
>  static int cxl_rm_pending(struct cxl_memdev_state *mds)
```

- Explanation (verbatim):

```
This isn't a bug, but the forward declaration now sits between
cxl_rm_pending() and the block comment that documents it.  Could it go
above that comment?
```

#### DAX #4: Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events

- Severity: **Low**
- Title: cxl: __cxl_dc_resync() prototype separates cxl_rm_pending() from its comment
- Commit: 02ce0ac6787ed329100e51a5e4dadfb8949fd05e
- Location: drivers/cxl/core/mbox.c:1716-1721 (in cxl_rm_pending())
- Hunk: `@@ -1684,6 +1716,8 @@ static int count_release_acks(struct cxl_memdev_state *mds,`
- Quoted context: same as the previous finding (the tool printed this finding directly after the previous one, with no new quote):

```
> +	if (rc) {
> +		/*
> +		 * dax layer refused (-EBUSY) or failed (-ENOMEM, etc.).  Do
> +		 * not proceed to tear down the tag group — leave its
> +		 * dax_resources alive so we do not free them out from under
> +		 * live dev_dax ranges.  The device will retry the release.
> +		 */
>  		return rc;
> +	}
[ ... ]
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index 85460c4fb0..74d6fd73cb 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
[ ... ]
> @@ -1684,6 +1716,8 @@ static int count_release_acks(struct cxl_memdev_state *mds,
>   * it outgrows the mailbox payload), allocated before the first teardown:
>   * the groups are gone by then, so only the device can still refuse it.
>   */
> +static void __cxl_dc_resync(struct cxl_memdev_state *mds);
> +
>  static int cxl_rm_pending(struct cxl_memdev_state *mds)
```

- Explanation (verbatim):

```
Also, handle_dcd_chain_event() is the only user of this declaration.
Would it read better placed just above that function?
```

#### DAX #5: Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events

- Severity: **Medium**
- Title: cxl: forced chain aborted in handle_dcd_chain_event() skips __cxl_dc_resync()
- Commit: 02ce0ac6787ed329100e51a5e4dadfb8949fd05e
- Location: drivers/cxl/core/mbox.c:1841-1854 (in handle_dcd_chain_event())
- Hunk: `@@ -1807,8 +1841,16 @@ static int handle_dcd_chain_event(struct cxl_memdev_state *mds,`
- Quoted context (as printed by the tool):

```
> @@ -1807,8 +1841,16 @@ static int handle_dcd_chain_event(struct cxl_memdev_state *mds,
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
```

- Explanation (verbatim):

```
Can a forced chain be dropped without ever reaching this resync?  It
still goes through the generic staging logic earlier in
handle_dcd_chain_event():

	if (chain->discard) {
		cxl_dc_chain_abort(mds);
		return -ENOMEM;
	}

If stage_pending_extent() fails to allocate a node for any record of a
forced chain, the chain is aborted at its closing record and the new
branch never runs.  A record of another type arriving inside an open
forced chain also takes the mismatch path to cxl_dc_chain_abort() and
skips the resync.

Either way the event is consumed and nothing retries.  The host then
keeps dax_resources and dev_dax mappings over DPA the device has already
reclaimed.  The forced path never uses the staged records, so a forced
chain could run __cxl_dc_resync() when it is aborted as well as when it
closes.
```

#### DAX #6: Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events

- Severity: **Medium**
- Title: cxl: forced release ignored when __cxl_dc_resync() cannot read the extent list
- Commit: 02ce0ac6787ed329100e51a5e4dadfb8949fd05e
- Location: drivers/cxl/core/mbox.c:2630-2636 (in __cxl_dc_resync())
- Hunk: `@@ -2594,13 +2630,53 @@ static void cxl_dc_resync(struct cxl_memdev_state *mds)`
- Quoted context (as printed by the tool):

```
> @@ -2594,13 +2630,53 @@ static void cxl_dc_resync(struct cxl_memdev_state *mds)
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
For a Forced Capacity Release, is this a regression from the old
fail-stop behaviour?  Before this patch a forced release always
panicked, so the host never kept using capacity the device had revoked.

Now, if cxl_read_extent_list() fails, nothing is removed and nothing
panics.  That can happen with a mailbox error, -ENOMEM, or -EAGAIN after
the retries run out.  handle_dcd_chain_event() still returns 0, and
clear_pending_extents() frees the forced records, which name the lost
extents and could serve as a fallback.

The tag groups and any dev_dax mappings then stay live over DPA the
device may already have reassigned, and nothing retries.  The overflow
resync already behaved this way, but forced releases now take this path
too.
```

#### DAX #7: Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events

- Severity: **Low**
- Title: cxl: __cxl_dc_resync() rescans all of cxl_dc_groups for each removed group
- Commit: 02ce0ac6787ed329100e51a5e4dadfb8949fd05e
- Location: drivers/cxl/core/mbox.c:2637-2642 (in __cxl_dc_resync())
- Hunk: `@@ -2594,13 +2630,53 @@ static void cxl_dc_resync(struct cxl_memdev_state *mds)`
- Quoted context (as printed by the tool):

```
> +
> +	while ((group = cxl_unlisted_group(mds, &listed))) {
> +		LIST_HEAD(acks);
> +		uuid_t tag;
> +		int cnt;
> +
```

- Explanation (verbatim):

```
Does each pass of this loop rescan cxl_dc_groups from the head?
cxl_unlisted_group() takes the global cxl_dc_group_lock and walks every
extent of every group of this memdev against the listed extents.  It
re-verifies all groups ahead of the first unlisted one each time.
stage_listed_members() then does another linear search per member.

Removing U groups therefore costs O(U x G x E x L) comparisons, all
under cxl_dc_group_lock.  The DC paths of other memdevs take that lock
too.  A single pass that collects every unlisted group would avoid the
rescans.
```

#### DAX #8: Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events

- Severity: **Medium**
- Title: cxl: forced resync panics on -ENOMEM from cxl_dax_group_rm(), not only -EBUSY
- Commit: 02ce0ac6787ed329100e51a5e4dadfb8949fd05e
- Location: drivers/cxl/core/mbox.c:2643-2648 (in __cxl_dc_resync())
- Hunk: `@@ -2594,13 +2630,53 @@ static void cxl_dc_resync(struct cxl_memdev_state *mds)`
- Quoted context (as printed by the tool):

```
> +		/* Stage first: the flush frees @group */
> +		uuid_copy(&tag, &group->uuid);
> +		cnt = stage_listed_members(group, &listed, &acks);
> +		if (cxl_flush_rm_tag_group(group, true))
> +			panic("%s: DC capacity forcibly released\n",
> +			      dev_name(dev));
```

- Explanation (verbatim):

```
Can a transient allocation failure panic the host here?  With forced
set, cxl_flush_rm_tag_group() still returns any error from
cxlr_notify_extent() unchanged.  cxl_dax_group_rm() can fail before
use_cnt is ever checked:

drivers/dax/cxl.c:cxl_dax_group_rm() {
	devs = kmalloc_array(group->nr_extents, sizeof(*devs), GFP_KERNEL);
	if (!devs)
		return -ENOMEM;
}

That group could have been removed, since none of its members is
claimed.  The commit message and cxl-driver.rst both say the host panics
only for capacity in use.  The comment in cxl_flush_rm_tag_group() also
says the device will retry, which is not true for this caller.  Could
the panic be limited to -EBUSY, or could cxl_dax_group_rm() avoid the
temporary array?
```

#### DAX #9: Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events

- Severity: **Low**
- Title: cxl: __cxl_dc_resync() invalidates region caches and sends Release DC per group
- Commit: 02ce0ac6787ed329100e51a5e4dadfb8949fd05e
- Location: drivers/cxl/core/mbox.c:2649-2652 (in __cxl_dc_resync())
- Hunk: `@@ -2594,13 +2630,53 @@ static void cxl_dc_resync(struct cxl_memdev_state *mds)`
- Quoted context (as printed by the tool):

```
> +		rc = cnt < 0 ? cnt : 0;
> +		if (!rc && !list_empty(&acks))
> +			rc = cxl_send_dc_response(mds, CXL_MBOX_OP_RELEASE_DC,
> +						  &acks);
```

- Explanation (verbatim):

```
Does this loop invalidate the whole region and send a Release DC command
once per group?  Each cxl_flush_rm_tag_group() call starts with
cxl_region_invalidate_memregion().  On x86 that is a WBINVD on all CPUs,
whatever the range.  So a forced release covering U groups costs U
machine-wide flushes plus U mailbox round trips.  All of that runs under
the memdev device lock, dc_chain.lock and cxl_rwsem.region.

cxl_dax_region_release_groups() already invalidates once per region for
many groups, and cxl_rm_pending() batches its acks into one payload.  A
failed invalidation does not stop a forced teardown, so the flush could
be done once per affected region before the loop.
```

#### DAX #10: Patch [2] cxl + dax: Release dax_resources on DCD Release Capacity events

- Severity: **Low**
- Title: dax: exported dax_region_rm_resource() has no in-tree caller
- Commit: 02ce0ac6787ed329100e51a5e4dadfb8949fd05e
- Location: drivers/dax/bus.c:282-291 (in __dax_region_rm_resource())
- Hunk: `@@ -282,6 +282,14 @@ static int __dax_region_rm_resource(struct dax_region *dax_region,`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/dax/bus.c b/drivers/dax/bus.c
> index 9eb8ad24f7..58d6019767 100644
> --- a/drivers/dax/bus.c
> +++ b/drivers/dax/bus.c
> @@ -282,6 +282,14 @@ static int __dax_region_rm_resource(struct dax_region *dax_region,
>  	return 0;
>  }
> 
> +int dax_region_rm_resource(struct dax_region *dax_region,
> +			   struct device *dev)
> +{
> +	guard(rwsem_write)(&dax_region_rwsem);
> +	return __dax_region_rm_resource(dax_region, dev);
> +}
> +EXPORT_SYMBOL_GPL(dax_region_rm_resource);
```

- Explanation (verbatim):

```
Does anything call dax_region_rm_resource()?  cxl_dax_group_rm() uses
dax_region_rm_resources(), and nothing in this patch or later in the
series calls the single-device wrapper.  Calling dax_region_rm_resources()
with n == 1 does the same thing.  Could the wrapper, its export and its
prototype in dax-private.h be dropped until something needs them?
```

#### DAX #11: Patch [3] dax/bus: Factor out dev dax resize logic

- Severity: **Low**
- Title: dax/bus: dev_dax_resize_static() returns resource_size_t byte count as ssize_t
- Commit: fb3937645a71953401c94adaf016229671985363
- Location: drivers/dax/bus.c:1356-1364 (in dev_dax_resize())
- Hunk: `@@ -1261,50 +1260,45 @@ static bool adjust_ok(struct dev_dax *dev_dax, struct resource *res)`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/dax/bus.c b/drivers/dax/bus.c
> index 58d6019767..f0b75eda68 100644
> --- a/drivers/dax/bus.c
> +++ b/drivers/dax/bus.c
[ ... ]
> @@ -1261,50 +1260,45 @@ static bool adjust_ok(struct dev_dax *dev_dax, struct resource *res)
>  	return true;
>  }
> 
> -static ssize_t dev_dax_resize(struct dax_region *dax_region,
> -		struct dev_dax *dev_dax, resource_size_t size)
> +/**
> + * dev_dax_resize_static - Expand the device into the unused portion of the
> + * region. This may involve adjusting the end of an existing resource, or
> + * allocating a new resource.
> + *
> + * @parent: parent resource to allocate this range in
> + * @dev_dax: DAX device to be expanded
> + * @to_alloc: amount of space to alloc; must be <= space available in @parent
> + *
> + * Return: the amount of space allocated or -ERRNO on failure
> + */
> +static ssize_t dev_dax_resize_static(struct resource *parent,
> +				     struct dev_dax *dev_dax,
> +				     resource_size_t to_alloc)
[ ... ]
> +retry:
> +	alloc = dev_dax_resize_static(&dax_region->res, dev_dax, to_alloc);
> +	if (alloc < 0)
> +		return alloc;
> +	if (alloc == 0)
> +		return -ENOSPC;
>  	to_alloc -= alloc;
>  	if (to_alloc)
>  		goto retry;
```

- Explanation (verbatim):

```
Can the byte count returned through ssize_t be truncated here?

On a 32-bit kernel with PHYS_ADDR_T_64BIT, such as x86-32 PAE,
resource_size_t is 64 bits but ssize_t is 32 bits.  When one step
allocates 2 GiB or more, the range is already in dev_dax->ranges and the
region resource tree before the value is truncated:

  - 2 GiB to 4 GiB comes back negative, and size_store() returns it as
    an errno.
  - Exactly 4 GiB becomes 0 and is turned into -ENOSPC.
  - Larger amounts become a smaller positive value, so the retry loop
    allocates more than was asked for.

In each case the device ends up a different size from what userspace was
told.

One trigger is a root write to the size attribute of a dax device in a
non-static region.  DEV_DAX_CXL does not depend on 64BIT, so CXL dax can
be built for x86-32 PAE.

Before this patch, alloc was a resource_size_t.  The allocators only
returned an int rc, so nothing was narrowed.  Could the helper return an
int and pass the allocated amount back through a resource_size_t
out-parameter instead?
```

#### DAX #12: Patch [4] dax/bus: Add uuid sysfs attribute to dax devices

- Severity: **Low**
- Title: dax: uuid ABI entry has stale KernelVersion v7.3 and Date June 2026
- Commit: 12e261a37ec57e5f119ec67aac6c10c82590d894
- Location: Documentation/ABI/testing/sysfs-bus-dax:59-64
- Hunk: `@@ -59,6 +59,24 @@ Description:`
- Quoted context (as printed by the tool):

```
> diff --git a/Documentation/ABI/testing/sysfs-bus-dax b/Documentation/ABI/testing/sysfs-bus-dax
> index 60703fffa9..6a75ecf2b5 100644
> --- a/Documentation/ABI/testing/sysfs-bus-dax
> +++ b/Documentation/ABI/testing/sysfs-bus-dax
> @@ -59,6 +59,24 @@ Description:
>  		backing device for this dax device, emit the CPU node
>  		affinity for this device.
> 
> +What:		/sys/bus/dax/devices/daxX.Y/uuid
> +Date:		June, 2026
> +KernelVersion:	v7.3
```

- Explanation (verbatim):

```
Are the KernelVersion and Date fields out of date? The top-level
Makefile in this tree says 7.4-rc1, so v7.3 has already been released
and cannot include this attribute. The earliest release that can carry
it is v7.4, and v7.5 is more likely. June 2026 is stale for the same
reason.

The last patch in the series edits this ABI entry but does not change
either field.
```

#### DAX #13: Patch [6] dax/bus: Tag-aware uuid claim and show on DC dax devices

- Severity: **Low**
- Title: dax/bus: uuid_claim_untagged() gives up after first misaligned untagged extent
- Commit: eaa18001cdc18eed6fd62270ad24d8fcc6a9208f
- Location: drivers/dax/bus.c:1760-1782 (in uuid_claim_untagged())
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/dax/bus.c b/drivers/dax/bus.c
> index b6c7c5d105..1416411e99 100644
> --- a/drivers/dax/bus.c
> +++ b/drivers/dax/bus.c
[ ... ]
> +static ssize_t uuid_claim_untagged(struct dax_region *dax_region,
> +				   struct dev_dax *dev_dax)
> +{
> +	struct dax_uuid_match match = {
> +		.dax_region = dax_region,
> +		.uuid = &uuid_null,
> +	};
> +	struct dax_resource *dax_resource;
> +	resource_size_t to_alloc;
> +	struct device *extent_dev;
> +	ssize_t alloc;
> +
> +	dax_region_walk_extents(dax_region, &match, find_uuid_extent);
> +	extent_dev = match.found;
> +	if (!extent_dev)
> +		return -ENOENT;
> +
> +	dax_resource = dev_get_drvdata(extent_dev);
> +	to_alloc = resource_size(dax_resource->res);
> +	if (!alloc_is_aligned(dev_dax, to_alloc)) {
> +		put_device(extent_dev);
> +		return -EINVAL;
> +	}
```

- Explanation (verbatim):

```
Can one misaligned untagged extent block every uuid="0" claim on the
region?

find_uuid_extent() stops the walk at the first unused null-uuid extent.
That means every retry picks the same extent and returns -EINVAL here.
Correctly aligned untagged extents later in the list can then never be
claimed, so their capacity is stranded.

This needs an extent that passes cxl_validate_extent(), which only checks
PMD_SIZE alignment, but fails alloc_is_aligned().  One example is
powerpc book3s64 with a 4K-page hash MMU.  There PMD_SIZE is 2MB, while
memremap_compat_align() returns 16MB when the linear map uses 16M pages.

Could find_uuid_extent() skip extents that fail alloc_is_aligned()?
Alternatively, such extents could be rejected when the resource is
added.
```

#### DAX #14: Patch [6] dax/bus: Tag-aware uuid claim and show on DC dax devices

- Severity: **Low**
- Title: dax/bus: uuid_claim_tagged() rollback unregisters mapping devices under dax_region_rwsem
- Commit: eaa18001cdc18eed6fd62270ad24d8fcc6a9208f
- Location: drivers/dax/bus.c:1861-1880 (in uuid_claim_tagged())
- Quoted context (as printed by the tool):

```
> +rollback:
> +	/*
> +	 * Partial failure: trim every range we added in this attempt.
> +	 * trim_dev_dax_range pops the most-recently-appended range from
> +	 * dev_dax->ranges[] and decrements its dax_resource->use_cnt, so
> +	 * looping until we have undone @i additions restores both
> +	 * dev_dax->ranges[] and the matched dax_resources' use_cnt.  The
> +	 * device is registered, so each range also got a mapping device
> +	 * that must go first, as in dev_dax_shrink().
> +	 */
> +	while (i-- > 0) {
> +		struct dax_mapping *mapping =
> +			dev_dax->ranges[dev_dax->nr_range - 1].mapping;
> +
> +		if (mapping)
> +			devm_release_action(dax_region->dev,
> +					    unregister_dax_mapping,
> +					    &mapping->dev);
> +		trim_dev_dax_range(dev_dax);
> +	}
```

- Explanation (verbatim):

```
Can this rollback deadlock with a reader of the new mapping device's
attributes?

Each successful __dev_dax_resize() above goes through
alloc_dev_dax_range() -> devm_register_dax_mapping().  That function
calls device_add() on mappingN while dax_region_rwsem is still held for
write, so the start, end and page_offset attributes are visible at once.
Their show handlers take dax_region_rwsem in get_dax_range() while
holding a kernfs active reference.

If a later extent fails, the rollback removes mappingN under the same
lock:

CPU0                              CPU1
----                              ----
uuid_store()
  down_write_killable(&dax_region_rwsem)
  uuid_claim_tagged()
    ...
      device_add(mappingN)
                                  read mappingN/start
                                    kernfs_get_active()
                                    start_show()
                                      get_dax_range()
                                        down_write_killable(
                                          &dax_region_rwsem)
    __dev_dax_resize() fails
    devm_release_action(...)
      ...
        kernfs_drain()
        <-- waits for CPU1's active reference

The writer is stuck in an uninterruptible wait until the reader gets
SIGKILL.  dev_dax_shrink() already does the same thing under
size_store(); this patch adds a second instance of it.
```

#### DAX #15: Patch [6] dax/bus: Tag-aware uuid claim and show on DC dax devices

- Severity: **Medium**
- Title: dax/bus: uuid_store() claims extents for a dev_dax that delete_store() already invalidated
- Commit: eaa18001cdc18eed6fd62270ad24d8fcc6a9208f
- Location: drivers/dax/bus.c:1912-1923 (in uuid_store())
- Quoted context (as printed by the tool):

```
>  static ssize_t uuid_store(struct device *dev, struct device_attribute *attr,
>  			  const char *buf, size_t len)
>  {
[ ... ]
> +	ACQUIRE(rwsem_write_kill, dev_rwsem)(&dax_dev_rwsem);
> +	if ((rc = ACQUIRE_ERR(rwsem_write_kill, &dev_rwsem)))
> +		return rc;
> +
> +	/* A claimed device already has capacity; do not overwrite its uuid. */
> +	if (dev_dax_size(dev_dax))
> +		return -EBUSY;
> +
> +	if (uuid_is_null(&uuid))
> +		rc = uuid_claim_untagged(dax_region, dev_dax);
> +	else
> +		rc = uuid_claim_tagged(dax_region, dev_dax, &uuid);
```

- Explanation (verbatim):

```
Can this claim capacity for a dev_dax that delete_store() has already
invalidated?

delete_store() checks that dev_dax_size() is 0 and sets dev_dax->id to -1
under dax_dev_rwsem.  It then drops its locks before it unregisters the
device:

CPU0                              CPU1
----                              ----
delete_store()
  __free_dev_dax_id()  /* id = -1 */
  up_write(&dax_dev_rwsem)
  device_unlock(victim)
                                  uuid_store()
                                    dev_dax_size() == 0
                                    uuid_claim_untagged()
                                      ...
                                        devm_register_dax_mapping()
  devm_release_action(dev, unregister_dev_dax, victim)
    ...
      free_dev_dax_ranges()

free_dev_dax_ranges() only trims the ranges and sets dev_dax->ranges to
NULL.  The unregister_dax_mapping devres action that the claim added
stays on dax_region->dev.  When the region unbinds, unregister_dax_mapping()
writes dev_dax->ranges[mapping->range_id].mapping through the NULL ranges
pointer and oopses.

Before this patch, dev_dax_resize() refused any non-zero size on DCD
regions, so this is a new path.  Should uuid_store() reject
dev_dax->id < 0 while it holds dax_dev_rwsem?  size_store() is missing
the same check for non-DC dynamic regions.
```

#### DAX #16: Patch [6] dax/bus: Tag-aware uuid claim and show on DC dax devices

- Severity: **Low**
- Title: dax/bus: dev_dax_visible() makes align read-only on DCD devices undisclosed
- Commit: eaa18001cdc18eed6fd62270ad24d8fcc6a9208f
- Location: drivers/dax/bus.c:1982-1989 (in dev_dax_visible())
- Hunk: `@@ -1686,8 +1982,12 @@ static umode_t dev_dax_visible(struct kobject *kobj, struct attribute *a, int n)`
- Quoted context (as printed by the tool):

```
> @@ -1686,8 +1982,12 @@ static umode_t dev_dax_visible(struct kobject *kobj, struct attribute *a, int n)
>  		return 0;
>  	if (a == &dev_attr_mapping.attr && is_dcd(dax_region))
>  		return 0;
> -	if ((a == &dev_attr_align.attr ||
> -	     a == &dev_attr_size.attr) && is_static(dax_region))
> +	if (a == &dev_attr_uuid.attr && !is_dcd(dax_region))
> +		return 0444;
> +	if (a == &dev_attr_align.attr &&
> +	    (is_static(dax_region) || is_dcd(dax_region)))
> +		return 0444;
```

- Explanation (verbatim):

```
Is the change that makes align read-only on DCD dax devices meant to be
part of this patch?

Before this patch, align was writable on DCD devices and align_store()
could be reached.  Now writes to daxX.Y/align fail at open with EACCES.
The commit message only talks about uuid permissions, and the align
entry in sysfs-bus-dax is not updated.

If the change is intended because claims check extent size against
dev_dax->align, could the changelog and the ABI entry say so?
```

#### DAX #17: Patch [7] dax: Refuse writable opens of read-only dynamic capacity

- Severity: **Low**
- Title: dax: fsdev_open() read-only check is bypassed because fsdev_dax_from_file() ignores f_mode
- Commit: e00839df2221697e731ccf0b86cbab9f0438507b
- Location: drivers/dax/fsdev.c:217-224 (in fsdev_open())
- Hunk: `@@ -217,6 +217,11 @@ static int fsdev_open(struct inode *inode, struct file *filp)`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/dax/fsdev.c b/drivers/dax/fsdev.c
> index 910665c1f4..41eb5f8726 100644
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
Does this check block any write?

fsdev_fops only has llseek, open and release, with no write or mmap. A
writable fsdev fd therefore allows nothing that an O_RDONLY fd does not.
An O_RDONLY open passes this check. The fd is then enough to get the
dax_device, because fsdev_dax_from_file() only compares file->f_op:

drivers/dax/fsdev.c:fsdev_dax_from_file() {
	if (file->f_op != &fsdev_fops)
		return NULL;

	dax_dev = inode_dax(file_inode(file));
	ihold(dax_inode(dax_dev));

fuse_backing_open_file() takes that dax_device as a read/write fs-dax
backing through fs_dax_get(). It does not look at the file mode or at
IORESOURCE_DAX_READONLY. After that, fs-dax writes reach the capacity
through fsdev_dax_direct_access(), fsdev_dax_zero_page_range() and
fsdev_dax_recovery_write(). The device drops those writes without any
error. That is the silent data loss this patch is meant to prevent.

The commit message does say that filesystems using the dax_device are
not stopped by this check. Even so, the fsdev hunk adds almost no
protection, and its comment ("fail loudly instead") claims more than it
does.

Could fsdev_dax_from_file() refuse read-only regions, or require
FMODE_WRITE? Alternatively, the fsdev zero_page_range and recovery_write
ops could refuse read-only capacity.
```

#### DAX #18: Patch [9] cxl/mem: Enable dynamic capacity support

- Severity: **Low**
- Title: cxl/mbox: DCD Add DC Response/Release DC not blocked in RAW cmd list
- Commit: 0137320c7e2430d7adad6cf2362b23886df5726e
- Location: drivers/cxl/core/mbox.c:827-832 (in cxl_walk_cel())
- Hunk: `@@ -827,12 +827,9 @@ static void cxl_walk_cel(struct cxl_memdev_state *mds, size_t size, u8 *cel)`
- Quoted context (as printed by the tool):

```
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index 74d6fd73cb..e1e105415e 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
> @@ -827,12 +827,9 @@ static void cxl_walk_cel(struct cxl_memdev_state *mds, size_t size, u8 *cel)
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
With the kernel now owning the extent lifecycle, should
CXL_MBOX_OP_ADD_DC_RESPONSE and CXL_MBOX_OP_RELEASE_DC be added to
cxl_disabled_raw_commands[]?

Right now a RAW ioctl can release capacity that backs a live sparse DAX
mapping, or accept an extent the kernel never processed. The kernel's
extent tracking and the device then disagree, and host accesses can hit
DPA the device no longer backs.

SET_PARTITION_INFO and the poison commands are blocked for the same kind
of live memory map change. This is limited to
CONFIG_CXL_MEM_RAW_COMMANDS.
```

#### DAX #19: Patch [9] cxl/mem: Enable dynamic capacity support

- Severity: **Medium**
- Title: cxl: cxl_dcd_dsmas_missing() disables DCD but leaves the device's DCD interrupt policy armed
- Commit: 0137320c7e2430d7adad6cf2362b23886df5726e
- Location: drivers/cxl/core/mbox.c:827-832 (in cxl_walk_cel())
- Hunk: `@@ -827,12 +827,9 @@ static void cxl_walk_cel(struct cxl_memdev_state *mds, size_t size, u8 *cel)`
- Quoted context: same as the previous finding (the tool printed this finding directly after the previous one, with no new quote):

```
> diff --git a/drivers/cxl/core/mbox.c b/drivers/cxl/core/mbox.c
> index 74d6fd73cb..e1e105415e 100644
> --- a/drivers/cxl/core/mbox.c
> +++ b/drivers/cxl/core/mbox.c
> @@ -827,12 +827,9 @@ static void cxl_walk_cel(struct cxl_memdev_state *mds, size_t size, u8 *cel)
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
Once this is enabled on real hardware, can cxl_dcd_dsmas_missing() leave
the device's DCD interrupt armed with nobody servicing it?

cxl_pci_probe() arms DCD first. cxl_event_config() sets
policy->dcd_settings = CXL_INT_MSI_MSIX and requests the DCD IRQ. The
CDAT check runs later, from cxl_mem probe, which often happens after
cxl_pci_probe() has returned (cxl_mem loaded later, or a port rescan):

cxl_pci_probe()
  devm_cxl_add_classdev()
  cxl_event_config()
    dcd_settings = CXL_INT_MSI_MSIX
    cxl_irqsetup() -> cxl_event_req_irq(...)
...
cxl_endpoint_port_probe()
  cxl_endpoint_parse_cdat()
    cxl_dcd_dsmas_missing()
      cxl_disable_dcd(mds)    <-- device never told

cxl_dcd_dsmas_missing() only clears the flag and updates the perf group.
After that, cxl_event_drain_mask() and cxl_mem_get_event_records() skip
the DCD log. Add Capacity records are never read or answered, and
cxl_event_thread() returns IRQ_NONE for DCD-only interrupts. This
happens on any device whose CDAT is missing, unparsable or has no
matching DSMAS entry for the DC partition.

The IRQ failure path in cxl_irqsetup() already does the right thing:

drivers/cxl/pci.c:cxl_irqsetup() {
	...
			cxl_disable_dcd(mds);
			/* No handler will service the DCD vector; tell the device */
			policy->dcd_settings = CXL_INT_NONE;
			rc = cxl_event_set_int_policy(mds, policy, policy_size);
	...
}

Should the CDAT path also send Set Event Interrupt Policy with
dcd_settings = CXL_INT_NONE?

Also, if a multi-record chain (MORE set) is open when the flag is
cleared, its pending_extents stay stranded until cxl_drop_dc_chain()
runs at unbind.
```

#### DAX #20: Patch [10] .github: add ndctl-test-runner

- Severity: **Low**
- Title: ci: commit message cites pmem/ndctl-test-runner but workflow uses anisa-su993 repo
- Commit: 4bc73e3ced77bf9582a610e25cadb54df928a9e8
- Location: commit message
- Quoted context (as printed by the tool):

```
> .github: add ndctl-test-runner
> 
> https://github.com/pmem/ndctl-test-runner
> 
> Signed-off-by: Anisa Su <anisa.su@samsung.com>
```

- Explanation (verbatim):

```
Does the link in the commit message match what the workflow uses?  It
points at pmem/ndctl-test-runner.  The workflow dispatches to
anisa-su993/ndctl-test-runner instead and builds ndctl from
anisa-su993/anisa-ndctl.

The message also doesn't say that a secret token is used to trigger a
workflow in that external repository.
```

#### DAX #21: Patch [10] .github: add ndctl-test-runner

- Severity: **Low**
- Title: ci: personal GitHub Actions workflow with hardcoded private forks added to tree
- Commit: 4bc73e3ced77bf9582a610e25cadb54df928a9e8
- Location: .github/workflows/ndctl-test.yml:1-6
- Hunk: `@@ -0,0 +1,31 @@`
- Quoted context (as printed by the tool):

```
> diff --git a/.github/workflows/ndctl-test.yml b/.github/workflows/ndctl-test.yml
> new file mode 100644
> index 0000000000..f7439fa8ef
> --- /dev/null
> +++ b/.github/workflows/ndctl-test.yml
> @@ -0,0 +1,31 @@
> +name: run ndctl tests
> +
> +on:
> +  push:
> +    branches:
> +      - dcd-*
```

- Explanation (verbatim):

```
Should this file be in a kernel patch series at all?  The upstream tree
carries no GitHub Actions workflows.  This one only works in a single
developer's fork: it needs the NDCTL_RUNNER_TOKEN secret, dispatches to
anisa-su993/ndctl-test-runner, and always uses anisa-su993/anisa-ndctl.

If this is merged, every GitHub mirror of the tree gets a workflow that
points at repositories it cannot use.  Could this commit stay in a
private branch, or could the trigger live in the runner repository?
```

#### DAX #22: Patch [10] .github: add ndctl-test-runner

- Severity: **Low**
- Title: ci: push trigger lacks repository guard, so fork dcd-* pushes always fail
- Commit: 4bc73e3ced77bf9582a610e25cadb54df928a9e8
- Location: .github/workflows/ndctl-test.yml:17-18
- Hunk: `@@ -0,0 +1,31 @@`
- Quoted context (as printed by the tool):

```
> +jobs:
> +  trigger:
```

- Explanation (verbatim):

```
Is a repository guard missing here?  The push trigger only filters on
dcd-*, and the job has no if: condition on github.repository or on the
secret.

Forks and mirrors with Actions enabled don't have NDCTL_RUNNER_TOKEN, so
gh workflow run fails to authenticate.  Every dcd-* push there then
produces a failed run.
```

#### DAX #23: Patch [10] .github: add ndctl-test-runner

- Severity: **Low**
- Title: ci: shell injection via ${{ }} interpolation in run step exposing GH_TOKEN
- Commit: 4bc73e3ced77bf9582a610e25cadb54df928a9e8
- Location: .github/workflows/ndctl-test.yml:19-28
- Hunk: `@@ -0,0 +1,31 @@`
- Quoted context (as printed by the tool):

```
> +    runs-on: ubuntu-latest
> +    steps:
> +      - name: Trigger NDCTL Test Runner
> +        env:
> +          GH_TOKEN: ${{ secrets.NDCTL_RUNNER_TOKEN }}
> +        run: |
> +          gh workflow run "ndctl-test runner" \
> +            --repo anisa-su993/ndctl-test-runner \
> +            -f kernel_repo=${{ github.repository }} \
> +            -f kernel_branch=${{ github.event.inputs.kernel_branch || github.ref_name }} \
```

- Explanation (verbatim):

```
Can a branch name inject shell commands here?  The ${{ }} expressions
are pasted into the script as plain text before bash parses it.

A branch named dcd-$(id) is a valid ref and matches the dcd-* push
filter.  Its command substitution would run in a shell whose environment
holds GH_TOKEN, and that token can dispatch workflows in another
repository.  The free-form ndctl_branch input below has the same problem.

Pushing such a branch needs write access, so this is a hardening issue.
Passing the values through env: and quoting them in the script, as
"$KERNEL_BRANCH", would avoid it.
```

#### DAX #24: Patch [10] .github: add ndctl-test-runner

- Severity: **Low**
- Title: ci: default ndctl branch dcd-v8 duplicated in input default and run fallback
- Commit: 4bc73e3ced77bf9582a610e25cadb54df928a9e8
- Location: .github/workflows/ndctl-test.yml:29-30
- Hunk: `@@ -0,0 +1,31 @@`
- Quoted context (as printed by the tool):

```
> +            -f ndctl_repo=anisa-su993/anisa-ndctl \
> +            -f ndctl_branch=${{ github.event.inputs.ndctl_branch || 'dcd-v8' }} \
```

- Explanation (verbatim):

```
This isn't a bug, but dcd-v8 now appears twice: once as the ndctl_branch
input default and once as this fallback for push events.  If only one
copy is updated, push runs and manual runs would test different ndctl
branches.  Defining the value once, for example in a workflow-level env:
variable, would prevent that.
```


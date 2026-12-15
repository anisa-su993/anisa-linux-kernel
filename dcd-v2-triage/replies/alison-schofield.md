# Draft replies to Alison Schofield

Mailing-list form (interleaved quote and answer) of the replies to Alison's reviews of v1:
patches 01-05 reviewed 24 Nov, patches 06-14 and the cover letter (two mails) 30 Nov.
Patches 01-04 are fully answered on list (4 Dec; patch 04 on 8 Dec); the only section for
them below is a short follow-up on patch 04 closing the payload-interleaving question for v2.
Patches 05-14 and the cover letter have no reply yet.  Each section holds one mail's reply as it would
be sent.  The `[A-number]` lines are tracking ids from matrix-items.md: strip them before
sending.  (Every `[decide]` note has been resolved; none remain.)

## Re: [PATCH v1 04/14] cxl/mem: Introduce DC event handlers  (follow-up to the 8 Dec reply)

```
On Tue, 8 Dec 2026 10:41:03 +0900, Anisa Su wrote:
[...]
[A15]
> > I think another mailbox command can land between the More-chained payloads?
> > Each send_one_response() goes through cxl_internal_send_cmd(), which takes
> > the mailbox mutex for that one command only.
> >
> > Asking because of this in the spec -
> > For Release Dynamic Capacity, Table 8-352 says "Payloads grouped this way
> > shall be submitted with no unrelated records between them and shall
> > contain the same mailbox opcode", and 8.2.10.9.9.3 calls the Add response
> > payloads "back-to-back".  This only matters once the list is longer than
> > one payload, which is about ten extents with a 256 byte mailbox.
[...]
> I'll verify with John. If he just means DC event response payloads must
> not be interleaved among each other, then the current code is
> sufficient because of the DC chain lock and region lock.

Following up on this one: v2 keeps the behaviour as it is.  The DC event
responses do not interleave among themselves: one chain is answered at a
time under the memdev's chain lock, and a region teardown sends its
Release DC chain under the region lock, so the empty response of an
aborted chain cannot land inside it either.  Unrelated commands (a
poison list read, a user ioctl, a Get Extent List) can still run between
two payloads of one response.  Whether "no unrelated records" in Table
8-352 is about the host's command stream as a whole, or only orders the
DC responses against each other as I read it, is worth settling on the
list rather than guessing at a mailbox-wide lock now; I would like to
take that up for v3.

Thanks,
Anisa
```

## Re: [PATCH v1 05/14] cxl/mem: Add 20 second timeout for stalled DC event chains

```
On Tue, 24 Nov 2026 11:30:38 -0800, Alison Schofield wrote:
[...]
[A24]
> Not reviewing this one since it looks like it will be dropped.

Hi Alison,

Right call: v2 drops this patch.  The FM API add and release are each a
single command, so a chain that never closes is a device defect rather
than a protocol hole, and papering over it hid the defect.  The chain
mutex this patch introduced now arrives with the existing-extent scan
(the second user of the chain state) in the patch that reads the extent
list at dax region probe.

Thanks,
Anisa
```

## Re: [PATCH v1 06/14] cxl/extent: Handle DC Add Capacity events

```
On Mon, 30 Nov 2026 11:54:41 -0800, Alison Schofield wrote:
[...]
[A25]
> > DC Event Records can be grouped together with the 'More' flag. The
> > previous commit completed the set up for holding onto extents in
> > the pending list until receiving the last event record of the group,
> > marked by 'More'=0.
> > 
> > This commit fills in the logic for processing the pending list and
> > adds basic validation for extents before they are added to the
> > device model as a child of the cxlr_dax region. More complete
> > checks for tags/sequence numbers/alignment are added in subsequent
> > commits.
> 
> "The previous commit", "This commit" and "subsequent commits" depend on
> the series order. How about-
> 
>   DC Event Records can be grouped together with the 'More' flag, and
>   extents are held in the pending list until the last record of the
>   group (More=0) arrives.
> 
>   Process the pending list, with basic validation of each extent before
>   it is added to the device model as a child of the cxlr_dax region.
> 
> The tag, sequence number and alignment checks can then be described in
> their own changelogs.

Hi Alison,

Thanks for the thorough pass.

No more "previous/this/subsequent commit".

[...]
[A26]
> > Once the pending list has been fully processed, send the
> > DC_ADD_RESPONSE.
> 
> 
> There's no DC_ADD_RESPONSE. Code uses CXL_MBOX_OP_ADD_DC_RESPONSE
> which spec alls Add Dynamic Capacity Response.

The response is called the Add Dynamic Capacity Response.

[...]
[A27]
> > +void memdev_release_group(struct cxl_dc_tag_group *group);
> 
> 
> These global in cxl_core should carry cxl_ prefix.
> Referring to:
> online_tag_group()
> rm_tag_group()
> discard_tag_group()
> memdev_release_group()
> 
> Same for the exported is_dc_extent() and for struct dc_extent, which is
> next to struct cxl_dc_tag_group.

cxl_core globals carry the cxl_ prefix: cxl_online_tag_group(),
cxl_rm_tag_group(), cxl_send_group_release(), is_cxl_dc_extent() and
struct cxl_dc_extent.  discard_tag_group() is gone.

[...]
[A28]
> > +static void dc_extent_release(struct device *dev)
> > +{
> > +	struct dc_extent *dc_extent = to_dc_extent(dev);
> > +	struct cxl_dc_tag_group *group;
> > +
> > +	if (!dc_extent)
> > +		return;
> > +
> > +	group = dc_extent->group;
> > +	xa_erase(&group->cxlr_dax->dc_extents, dc_extent->dev.id);
> > +	xa_erase(&group->dc_extents, dc_extent->seq_num);
> > +	group->nr_extents--;
> > +	if (!group->nr_extents)
> > +		free_tag_group(group);
> > +	kfree_rcu(dc_extent, rcu);
> > +}
> 
> 
> Same comment as Sashiko here wrt the deferred release of an extent device.

I made the teardown synchronous.  cxl_rm_tag_group() erases the members
from the group's xarray itself and frees them (the per-region xarray is
gone; online groups sit on one host-wide list), nr_extents is a fixed member
count, and the group device's final put_device() is the single
accounting point.  dc_extent_release() only frees.

[...]
[A29]
> > +	if (!range_contains(&ed_range, &ext_range)) {
> 
> 
> This lets an extent with a length of 0 through, and it shouldn't.
> A start_dpa + length that wraps gets through the same way.
> 
> Patch 8 fixes it in cxl_extent_dc_partition(). Should that check
> be done now, in this patch?

Checked here, in cxl_validate_extent(), rather than two patches later.

[...]
[A30]
> > +cxlr_dax_classify_extent(struct cxl_dax_region *cxlr_dax,
> > +			 struct cxl_endpoint_decoder *cxled,
> > +			 const struct range *ext_range)
> > +{
> > +	struct dc_extent *entry;
> > +	unsigned long i;
> > +
> > +	/* kfree_rcu() defers the free; hold RCU so entries stay live while walked */
> > +	guard(rcu)();
> > +	xa_for_each(&cxlr_dax->dc_extents, i, entry) {
> 
> 
> Same as Sashiko here wrt duplicate or overlapping extents inside one
> group. There is a check later, shared_extn_seq, but it doesn't catch
> repeeated DPA ranges and is skipped for groups not shareable.

Fixed, and the fix now also covers the case you were really pointing at.
The classifier compares a new extent against the group being assembled
and the groups already built in the same chain, not only against
capacity that is already online, so two extents of one chain that repeat
or overlap each other drop their group before the Add response goes out.

[...]
[A31]
> cxlr_add_extent() and cxl_add_extent() differ by one letter but do
> different things. This one inserts an already-built dc_extent into the
> pending tag group. Maybe tag_group_insert_extent() ?

cxlr_add_extent() is tag_group_insert_extent(), which is what it does;
cxl_add_extent() is the per-extent pipeline.

[...]
[A32]
> > +	dc_extent->group = *group;
> 
> 
> Same as Sashiko here wrt a tag group spanning two regions.

A group whose extents resolve to two regions is refused whole in
tag_group_insert_extent().  The spec only confines a tag group to one
DC partition (9.13.3), and several decoders may map one partition, so
the device can hand out such a group; keeping a group in one region is
a Linux choice, since a group backs one DAX device of one dax_region.
The comment at the check, the changelog and cxl-driver.rst say so.

[...]
[A33]
> > +	/* Exclude a release flush, which holds the lock for read */
> > +	guard(rwsem_write)(&cxl_rwsem.region);
> 
> 'Release flush' here means processing a staged release chain, right?
> That arrives in Patch 11. The next time flushes CPU caches. I think
> this comment may fit better in patch 11 and also use a word other
> that 'flush' for processing a chain.

Moot: the comment is gone, and so is the function it described.  A
release chain now resolves every record before any group is torn down
and invalidates a region's cached lines once for all of the chain's
groups there, in cxl_rm_pending() itself (patch 10).

[A34]
> > +	cxl_region_invalidate_memregion(group->cxlr_dax->cxlr);
> > +	memdev_release_group(group);
> 
> 
> The function comment block says flush must happen before Release DC
> but the return value of cxl_region_invalidate_memregion() is ignored.

Still ignored, on purpose, and now documented in the code, the changelog
and cxl-driver.rst: a region teardown cannot be refused, so a failed
invalidation is reported and the groups are returned all the same.  The
policy that goes with it is in the scan patch ("Read existing extents
when the dax region probes"): the dax region's probe refuses, with
-ENXIO, a DC region on a host without
cpu_cache_has_invalidate_memregion() (except under
CXL_REGION_INVALIDATION_TEST for cxl_test), so there is no DC capacity
in use on such a host to begin with.

[...]
[A35]
> > +	xa_for_each(&group->dc_extents, index, dc_extent)
> > +		group->nr_extents++;
> > +	group->nr_extents++;
> 
> 
> The nr_extents seeding here and in discard_tag_group(), and the
> "nr_extents--; if (!nr_extents) free_tag_group()" sequence used in all
> five release and unwind paths, could be small tag_group_get() /
> tag_group_put() style helpers.

Rather than get/put helpers I made the teardown synchronous, as above:
nr_extents is a fixed member count and the group device's final
put_device() is the single accounting point.

[...]
[A36]
> > +	/* Each extent gets a dense dax-side seq_num, 0..n-1 */
> > +	seq_num = -1;
> > +	list_for_each_entry(pos, group, list) {
> > +		seq_num++;
> > +		rc = cxl_add_extent(mds, pos->extent, seq_num);
[...]
> Not clear separate seq_num is needed, and the set of a u16 to -1 is odd.
> At the cxl_add_extent() call seq_num always equals group_cnt. Can this
> just pass group_cnt instead?

Done: cxl_build_tag_group() passes group_cnt, the extent's position
in the group, straight to cxl_add_extent(); the separate seq_num and
its -1 are gone.  The position is an int narrowed to the u16 at the
call, so a group of more than 65536 extents, which the u16 cannot
number, is now refused before the loop rather than wrapped.

[...]
[A37]
> > +	return cxl_send_dc_response(mds, CXL_MBOX_OP_ADD_DC_RESPONSE,
> > +				    pending, total_accepted);
> > +}
> 
> 
> Same as Sashiko and Richard here. Until it changes, a later offer of the
> same range is dropped as "already accepted", and once host-wide tag
> tracking is added later in the series, a re-offer of the same tag is
> refused as "tag already committed".

The Add response goes out before any group is onlined; a group that then
fails to online is given back with a Release DC.  A re-offer of capacity
the host already holds is dropped as a duplicate and never reported.  A
repeated tag is checked before the group is built, so it is still
refused in the response, and the capacity stays with the device.

[...]
[A38]
> >  	cxlr_dax->cxlr = cxlr;
> > +	cxlr->cxlr_dax = cxlr_dax;
> 
> 
> I think this will let an Add event online a group on a cxl_dax_region
> w no driver bound, ie before the dax_cxl probe or after an unbind.
> It looks like that is gated in patch 12 for recovery. Could the gate
> be in this patch?

Still gated in the scan patch rather than here, because the gate is "the
dax driver has read the device's existing extents", and that scan does
not exist until that patch.  In this series nothing can claim an extent
that onlines under a driverless dax_region, so the window is harmless
here.  If you would rather see a placeholder gate in this patch I can
add one.

[...]
[A39]
> > + * The dax_region's driver may probe, and its extent scan run, before
> > + * devm_cxl_add_dax_region() returns, so the untagged device is registered
> > + * on first use instead.  Callers are serialized by the memdev's
> > + * dc_chain.lock; a DC region has a single memdev behind it.
> > + */
> 
> 
> Comment seems ahead of code. extent scan is in patch 12.

Gone with the code it described: v2 drops the per-region untagged
device (untagged extents are direct children of the dax_region), so
nothing is registered on first use any more and the comment went with
it.

[...]
[A40]
> > + * struct dc_extent - A single dynamic-capacity extent surfaced to the host.
[...]
> From Documentation/doc-guide/kernel-doc.rst
> It asks for the members right after the brief description, with the longer
> description after the members, like this:
> 
>   /**
>    * struct struct_name - Brief description.
>    * @member1: Description of member1.
>    * @member2: Description of member2.
>    *
>    * Description of the structure.
>    */
[...]
> > + * struct cxl_dc_tag_group - A tagged dynamic-capacity allocation.
[...]
> Same as the struct dc_extent comment above. Put members first, then the
> description.

struct cxl_dc_extent and struct cxl_dc_tag_group now list their members
first, description after.

Thanks,
Anisa
```

## Re: [PATCH v1 07/14] cxl/mem: Drop misaligned DCD extent groups

```
On Mon, 30 Nov 2026 11:58:37 -0800, Alison Schofield wrote:
[...]
[A41]
> With one tiny cleanup below,
> 
> Reviewed-by: Alison Schofield <alison.schofield@intel.com>
[...]
> > + * Extents need to be aligned to dax region's mapping granularity.
> > + * Use PMD_SIZE, since cxl_dax_region_probe() calls alloc_dax_region with
> 
> s/alloc_dax_region with/alloc_dax_region()

Hi Alison,

Two changes since you looked at it, so I have dropped your Reviewed-by
for v2 rather than carry it over code you have not seen; please have
another look.  The check moved into cxl_validate_extent(), which
already holds the endpoint decoder, so the separate gate went away and
the comment you quote with it.  And the alignment is now judged
on the host physical address the dax region maps, not on the DPA.  The
two differ by the decoder's HPA/DPA offset, a whole number of PMD pages
on x86 but not necessarily on an arm64 64K kernel (PMD_SIZE 512M, DC
partition at an odd multiple of 256M), where the DPA check refused
mappable extents and passed unmappable ones.

Anisa
```

## Re: [PATCH v1 08/14] cxl/extent: Validate DC extent partition

```
On Mon, 30 Nov 2026 12:13:11 -0800, Alison Schofield wrote:
[...]
[A42]
> > A non-sharable extent must carry 0 in shared_extn_seq (CXL r4.0 Table
> > 8-230); a non-zero value is rejected the same way.  The dense 0..n-1
> > check for sharable groups follows in the next commit, once the whole
> > tag group is collected.
> 
> "follows in the next commit" loses meaning after merged. Maybe: "The
> dense 0..n-1 check for shareable groups needs the whole tag group, so it
> is done at the group level."

Hi Alison,

All taken: the changelog no longer says "follows in the next commit".

[...]
[A43]
> > +	struct cxl_dev_state *cxlds = &mds->cxlds;
> > +	struct device *dev = mds->cxlds.dev;
> 
> 
> Since cxlds is right above, perhaps "struct device *dev = cxlds->dev;"

cxl_extent_dc_partition() is gone (see below): the partition is read
off the decoder inside cxl_validate_extent(), which has no cxlds local
and reads `struct device *dev = mds->cxlds.dev;` once at the top.

[...]
[A44]
> > +	if (ext_range->end < ext_range->start) {
> > +		dev_err_ratelimited(dev,
> > +				    "DC extent DPA %pra (%pU) has invalid length (firmware bug)\n",
> > +				    ext_range, extent->uuid);
> > +		return NULL;
> 
> 
> start_dpa of 0 survives above length check and is rejected below.
> Should it be rejected above as not a valid length?

Yes.  In v2 the add path checks the length in its own right, in
cxl_validate_extent() of the Add Capacity patch ("cxl/extent: Handle DC
Add Capacity events", 05 in v2), where the range is built: a zero length, or one that wraps
past the end of the address space, is refused with -EINVAL and
"DC extent DPA %#llx length %#llx (%pU): invalid length (firmware bug)"
before the DPA is looked up, so a start_dpa of 0 no longer depends on
the decoder containment check to catch it.  As for any other extent
that fails validation, the group it belongs to is dropped.

[...]
[A45]
> > +	part = cxl_extent_dc_partition(mds, extent, &ext_range);
> > +	if (!part)
> > +		return -ENXIO;
> > +	dev_dbg(dev, "DC extent DPA %pra (DCR:%pR)(%pU)\n", &ext_range,
> > +		&part->res, &uuid);
> > +
> > +	if (part->shareable) {
> > +		if (uuid_is_null(&uuid)) {
> 
> 
> Is the partition lookup needed here?  The decoder containment check
> below already implies it, since a region's decoder sits inside its
> partition, and cxlds->part[cxled->part] gives the same part.

The partition is simply cxlds->part[cxled->part] once the extent is
known to sit in the decoder; cxl_extent_dc_partition() is gone.  The
patch is now "cxl/extent: Validate DC extents against their partition".

Thanks,
Anisa
```

## Re: [PATCH v1 09/14] cxl/mem: Enforce tag-group semantics

```
On Mon, 30 Nov 2026 12:45:39 -0800, Alison Schofield wrote:
[A46]
> > The previous commits added validation for individual extents.  Add
> > two group-level checks to cxl_validate_group():
> 
> 
> "The previous commits" depends on the series order.
> How about something like this "Individual extents are validated as
> they are added, but some rules apply to a tag group as a whole."

Hi Alison,

Changelog reworded: no "previous commits".

[...]
[A47]
> >     The field is reserved for non-sharable extents, and
> >     cxl_validate_extent() rejects a non-zero value there when the group
> >     is realized.  Therefore, cxl_check_group_seq only applies to
> >     sharable groups.
> 
> 
> Table 8-30 says field shall be 0, not reserved.

The changelog now says a non-shareable extent carries 0 in
shared_extn_seq (CXL r4.0 Table 8-230); "reserved" is gone.

[A48]
> >   - cxl_check_group_partition: verify tagged allocations
> >     don't span DC partitions.
> 
> 
> Func names in changelog read better w parens.
> Use parens, or describe the checks without naming the helpers.

Changelog reworded.

[...]
[A49]
> > Tag uniqueness checks land in a subsequent commit.
> 
> 
> This depends on the series order too. Perhaps drop or say
> "Tag uniqueness is enforced separately."

Tag uniqueness is simply said to be enforced separately.

[...]
[A50]
> > +static int cxl_check_group_partition(struct cxl_memdev_state *mds,
> > +				     const uuid_t *tag,
> > +				     const struct list_head *group)
> > +{
> > +	struct device *dev = mds->cxlds.dev;
> > +	const struct cxl_dpa_partition *first_part = NULL;
> > +	u64 first_dpa = 0;
> > +	struct cxl_extent_list_node *pos;
> 
> 
> Reverse fir tree order please.
[...]
[A51]
> > +		part = cxl_extent_dc_partition(mds, extent, &ext_range);
> > +		if (!part)
> > +			return -ENXIO;
> 
> 
> Maybe the partition can be looked up once per extent?
> With cxl_group_is_shareable() and cxl_validate_extent() this is up to
> three lookups, and an extent outside every DC partition is logged twice.
[...]
[A52]
> Should this also catch the 2 region case raised in patch 6?

cxl_check_group_partition(), cxl_check_group_seq() and
cxl_group_is_shareable() are gone.  With the partition known from the
decoder there is one check: on a shareable partition the extent's
shared_extn_seq must equal its position in the (sorted) group, on a
non-shareable one it must be 0.

[...]
[A53]
> > +		/* Sharable: device-assigned dense 0..n-1; otherwise by arrival */
> > +		if (shareable)
> > +			seq_num = le16_to_cpu(pos->extent->shared_extn_seq);
> > +		else
> > +			seq_num++;
> > +
> >  		rc = cxl_add_extent(mds, pos->extent, seq_num);
> 
> 
> Is shareable branch above needed? The group is already sorted by
> shared_extn_seq and checked to be 0..n-1, so seq_num++ gives each
> extent its shared_extn_seq anyway.

Gone as well.  cxl_realize_group() is now cxl_build_tag_group(), which
only validates and stages the group before the Add response (onlining
follows in cxl_online_group() once the device has it), and its loop
passes the extent's position straight to cxl_add_extent(); the
shareable branch and the second read of shared_extn_seq are not there.

Thanks,
Anisa
```

## Re: [PATCH v1 10/14] cxl/extent: Enforce cross-region tag uniqueness

```
On Mon, 30 Nov 2026 13:01:40 -0800, Alison Schofield wrote:
[...]
[A54]
> > Check the list during tag group validation and return -EEXIST if the tag
> > is already live on the host via cxl_tag_already_committed().  New tags
> > are inserted to the list via cxl_tag_register(), which inserts atomically
> > under cxl_tag_lock.
> 
> "is already live on the host via cxl_tag_already_committed()" reads as
> if the tag were live via that function.  Maybe better as ...
> 
>   Reject a group during validation if its tag is already live on the
>   host.  Register a tag when its group is allocated.

Hi Alison,

Changelog reworded.

[...]
[A55]
> > +static int cxl_tag_register(struct cxl_dc_tag_group *grp)
> > +{
> > +	struct cxl_dc_tag_group *g;
> 
> Everywhere else in extent.c a struct cxl_dc_tag_group pointer is called
> @group. Can cxl_tag_register() and cxl_tag_unregister() use @group too?

@grp -> @group.

[...]
[A56]
> > +bool cxl_tag_already_committed(const uuid_t *tag)
> > +{
> > +	struct cxl_dc_tag_group *g;
> > +
> > +	if (uuid_is_null(tag))
> > +		return false;
> > +
> > +	guard(mutex)(&cxl_tag_lock);
> > +	list_for_each_entry(g, &cxl_tag_groups, registry_node)
> > +		if (uuid_equal(&g->uuid, tag))
> > +			return true;
> > +	return false;
> > +}
> 
> 
> already_commited not really true. The list also holds groups still
> being assembled. Wondering if this check is needed, because 
> cxl_tag_register() arleady refuses dup tag under same lock.
[...]
[A57]
> > @@ -15,6 +63,7 @@ static void dc_tag_group_release(struct device *dev)
> >  {
> >  	struct cxl_dc_tag_group *group = to_dc_tag_group(dev);
> >  
> > +	cxl_tag_unregister(group);
> >  	xa_destroy(&group->dc_extents);
> 
> 
> Should the tag be unregistered when the group is torn down, rather than
> when its memory is freed? Thinking about deferred release in Patch 6.

already_committed is gone.  Online groups are on one host-wide list;
cxl_build_tag_group() checks the list before the group is built, so a
repeated tag is refused in the Add response, and register_tag_group()
checks again under the list lock when the group is onlined, for two
memdevs accepting the same tag at once.  unregister_tag_group() runs from
cxl_rm_tag_group() at teardown, not from the device release.

[...]
[A58]
> > +	if (cxl_tag_already_committed(tag)) {
> > +		dev_warn_ratelimited(dev,
> > +				     "Tag %pUb: dropping group, tag already committed (firmware/orchestrator bug)\n",
> > +				     tag);
> > +		return -EEXIST;
> > +	}
> 
> Does spec require a tag to be unique across all memdevs of a host?
> Where is that section? If it's not 'per spec', let's say so.

The changelog and cxl-driver.rst now state one online group per tag as
the host's rule (the tag is the name by which an allocation is released
and claimed), without a claim about what the spec requires; Table 8-230
makes the tag an opaque context, required only for shareable capacity.
A repeated tag is refused in the Add response.

Thanks,
Anisa
```

## Re: [PATCH v1 11/14] cxl/extent: Handle DC Release Capacity events

```
On Mon, 30 Nov 2026 13:31:24 -0800, Alison Schofield wrote:
[...]
[A59]
> > Extents are matched to what the host owns by DPA range and tag.  An
> > extent not matching any host-owned extent is acknowledged for release
> > so the device knows the host is not using it.  An extent that overlaps
> > owned capacity without matching any host-owned extent by tag and DPA is
> > left out of the response so the device keeps the capacity for the host
> > and must retry.
> 
> Should this also mention that an extent is left ouf of the response
> when the cache invalidation fails and if -EBUSY (dax_region's unbind
> already owns teardown).

Hi Alison,

The changelog now says a group whose cache invalidation fails is left
out of the response, so the host keeps it and the device may retry.
The in-use case is not in this patch: nothing consumes an extent until
the DAX half, and the changelog says that series adds the check that an
extent is not in use before it is released.

[...]
[A60]
> > +	dpa_range = (struct range) {
> > +		.start = start_dpa,
> > +		.end = start_dpa + le64_to_cpu(extent->length) - 1,
> > +	};
> 
> 
> Same as Sashiko here wrt a release record w length 0 or a wrapped end.

cxl_resolve_extent() refuses them with -EINVAL and cxl_rm_pending()
holds them with a warning, so a record that names no capacity neither
releases the extent at its start nor gets acknowledged back to the
device.

[...]
[A61]
> > +	cxlr_dax = cxlr->cxlr_dax;
> > +	if (!cxlr_dax)
> > +		return -ENXIO;
> 
> 
> Same as Sashiko and Richard here wrt releases acknowledged while the
> region is being torn down.

Groups are found on the host-wide list of online groups instead of
through cxlr->cxlr_dax, which a teardown clears, and cxl_rm_pending()
holds cxl_rwsem.region for read while the teardown returns its groups
under the write lock.  A release during a teardown no longer acks
capacity the teardown is still returning.

[...]
[A62]
> > +	/* RCU keeps entries live during the walk; teardown happens later. */
> 
> 
> Is above comment accurate? The group is freed w kfree() so does RCU keep
> dc_extent->group live?  (I think) same as a Sashiko raised issue.

Gone with the deferred release.

[...]
[A63]
> > +	scoped_guard(rcu) {
> > +		xa_for_each(&cxlr_dax->dc_extents, idx, dc_extent) {
> > +			if (dc_extent->cxled != cxled)
> > +				continue;
> 
> 
> Can this lookup miss an extent whose tag group belongs to another
> region? W the 2-regino tag group raised in Patch 6, every member is
> stored in the first regions dc_extents.

The lookup walks every group of the memdev, so an extent whose group
lives in the other region is found.

[...]
[A64]
> > +	rc = cxl_region_invalidate_memregion(cxlr);
> > +	if (rc)
> > +		return rc;
> 
> 
> On a host without cache invalidation support, like a guest without
> CONFIG_CXL_REGION_INVALIDATION_TEST, this always fails, so every
> device-initiated release is held forever and each Release Capacity chain
> WARNs. Teardown on the same host releases anyway, as raised on patch 6.
> 
> What is the policy we want here?

Decided and documented.  Device releases of capacity that cannot be
invalidated are held (the device retries); a region teardown releases
regardless, because it cannot be refused; and cxl_dax_region_probe()
(the scan patch, "Read existing extents on cxl_dax region probe")
refuses to bring up a DC dax region at all on a
host without cpu_cache_has_invalidate_memregion(), except under
CXL_REGION_INVALIDATION_TEST for cxl_test.  So the "held forever" case
only exists on hosts that never had DC capacity in use.  A forced
release, and capacity found missing after a log overflow, are the
exception: the device has already taken the capacity back.  In this
half the host panics; in the DAX half a failed invalidation is reported
and the group is given up regardless.

[...]
[A65]
> Tidying up needed here. We've got several release group functions now
> that are not so crisp in what they actually do:
> 
> memdev_release_group()   sends a Release DC for the group
>                          (maybe cxl_send_group_release())
> cxl_release_group()      tears the group down and queues its extents
>                          for the chain's Release DC
>                          (maybe cxl_queue_group_release())
> cxl_release_tag_group()  flushes caches, then tears the group down
>                          (maybe cxl_flush_rm_tag_group())
> rm_tag_group()           only tears the group down
>                          (maybe cxl_rm_tag_group())

Taken as you proposed for cxl_send_group_release() and
cxl_rm_tag_group().  The flush-and-remove step is gone: cxl_rm_pending()
resolves every record of a chain first, asks the dax layer for each
group (in the DAX half), invalidates a region's cached lines once for
all of the chain's groups there, then stages and removes the groups, so
there is no per-group cxl_flush_rm_tag_group() left to name.  The queue
step is stage_group_release(): it only puts the group's members on the
chain's ack list, and cxl_rm_tag_group() tears the group down after, so
one name covering both would mislead.  It stays a static helper of
mbox.c with the other stage_*() list builders.

[...]
[A66]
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
> 
> Should the owned groups get a Release DC of their own? That way a bad
> untracked entry can only cuase its own cmd to be rejected.

I kept one command for the whole chain in v2, for two reasons.  A
command per group would not change the order of events: each group is
still torn down host-side before its own command goes out, so a refused
command still strands a group, only a smaller one.  And a chain naming N
groups would cost N+1 mailbox commands on a path that is serialised
anyway.

Your point stands though: the groups are gone host-side before the
command is sent, so a command the device refuses (an invalid untracked
entry, or a mailbox error) leaves capacity the host no longer tracks
assigned to it on the device.  v2 does two things about that.  The
response payload is allocated before the first group is torn down, so
the one failure the host itself could cause (no memory for the payload)
can no longer strike after a group is gone; a chain whose response
cannot be allocated is dropped untouched and the device may retry.  And
a command the device refuses is reported at error level, with how many
extents it stranded.  Recovery is then the same as for any Release DC
that fails: the FM's next release of that range is acknowledged, since
the host holds nothing there, and the next dax_region bind reads it
back from the extent list.

Thanks,
Anisa
```

## Re: [PATCH v1 12/14] cxl/region: Read existing extents on region creation

```
On Mon, 30 Nov 2026 14:07:35 -0800, Alison Schofield wrote:
[...]
[A67]
> > Once all endpoint decoders are part of a region and the region is being
> > created, a read of the device's extent list can reveal these
> > previously accepted extents.
> 
> 
> The subject and this paragraph say the read happens at region creation,
> while a later paragraph says it is "not at region creation" but at the
> cxl_dax_region probe, which also runs again on every dax_cxl bind.
> Could the subject and this paragraph match that (which is the correct
> statement because dax_cxl driver probes later and async)

Hi Alison,

"Read existing extents on cxl_dax region probe"; the scan runs from
cxl_dax_region probe, on every bind.

[...]
[A68]
> > records the decoder in cxlr_dax->cxled with a reference, which keeps
> > it valid until the dax_region is released.  A detach mid-scan then
> > just makes the remaining extents resolve to no region, and the group
> > is released back to the device.
> 
> 
> wrt a detach mid-scan...I don't think that is true if the decoder is
> attached to another region while the scan runs. The extents then
> resolve to that region instead.
[...]
[A69]
> > +	/*
> > +	 * New adds wait for a bound dax driver that has read the device's
> > +	 * pre-existing extents, so a tag already in use is never added twice.
> > +	 */
> 
> 
> Same as Sashiko here wrt a decoder re-attached to another region while
> this scan runs.

The region and DPA locks are held from the list read through online, the
decoder is the dax region's own pinned reference, and the scan bails
with -ENXIO if that decoder no longer belongs to the region.

[...]
[A70]
> > +err_release:
> > +	/* A fresh group is simply left out of the Add response */
> > +	if (existing)
> > +		cxl_release_recovered(mds, tag, group);
> >  	return rc;
> >  }
> 
> 
> Same as Sashiko here, on releasing DPA the host has just onlined. On the
> Add path the same group would only be left out of the response. Should
> recovery drop such a group not just release it?

A recovered group that fails validation is released back to the device,
not dropped, because the device already counts it as the host's (there
is no Add response to withhold), and it is not capacity the host has
online: the unbind that precedes a re-probe returned every group of the
region, and adds are refused until the scan completes.  A recovered
group that repeats a tag or a range the host does hold (a device listing
an extent twice, or a tag online elsewhere) is the exception: it is
dropped with an error, since the Release DC would name capacity in use.

[...]
[A71]
> > +		dev_dbg(dev, "Got extent list %d-%d of %d generation Num:%d\n",
> > +			current_index, total_read ? total_read - 1 : 0,
> > +			current_total, current_gen_num);
> 
> 
> Use %u for these u32's to be consistent w other msgs in this func.

Done, %u for the u32 counters.

[...]
[A72]
> > +		for (int i = 0; i < nr_returned ; i++) {
> 
> stray space before ;

Done.

[...]
[A73]
> > +			/* Another region's, or an unmapped partition's: not ours */
> > +			if (!range_contains(dpa_range, &ext_range))
> > +				continue;
> > +			rc = stage_pending_extent(existing, extent);
> 
> 
> Same as Sashiko here wrt a tag group split by the per-extent filter.
> There look to be 2 more beyond what Sashiko notes:
> - an extent that only partly overlaps this decoder is not recovered
> nor released
> - a failed partial release is logged only with dev_dbg(), so those
> extents stay accepted on the device with no host tracking

A group is recovered whole.  The list read keeps the extents inside the
decoder's range and then pulls the rest of each such tag group in from
the remainder; a partial overlap fails validation and the whole group is
released, with a dev_err if that release fails.

[...]
[A74]
> > +	LIST_HEAD(existing);
> 
> 
> How about making this less confusing w some renaming -
> Here "existing" is the list, but in cxl_add_pending() and the functions
> it calls the same name is the bool flag, so the call below reads as
> cxl_add_pending(mds, &existing, true), with "existing" meaning two
> things. How about LIST_HEAD(recovered) instead ?

Done, LIST_HEAD(recovered).

[...]
[A75]
> > +int cxl_process_extent_list(struct cxl_endpoint_decoder *cxled)
> 
> 
> I believe noted also in Patch 4. Spec says reread the extent list
> on overflow, but we don't yet. Is that planned?

Separate patch, "cxl/mem: Read the extent list when the DC event log
overflows".  It first drops a chain the lost records may have belonged
to, then re-reads the list; in this half capacity the host holds that
the device no longer lists panics, as a forced release does, and the DAX
half turns both into a release of whatever is not in use (with the
still-listed members of such a group returned by a Release DC).

[...]
[A76]
> > +	 * DC regions are not interleaved; the probe-time scan uses this decoder
> > +	 * and may outlive its attachment to the region, so hold a reference.
> > +	 */
> > +	if (cxlr->mode == CXL_PARTMODE_DYNAMIC_RAM)
> > +		cxlr_dax->cxled = p->targets[0];
> > +	if (cxlr_dax->cxled)
> > +		get_device(&cxlr_dax->cxled->cxld.dev);
> 
> 
> cxled cannot be null if first test passes. How about:
> 	if (cxlr->mode == CXL_PARTMODE_DYNAMIC_RAM) {
>                 cxlr_dax->cxled = p->targets[0];
>                 get_device(&cxlr_dax->cxled->cxld.dev);
> 	}

Done.

[...]
[A77]
> > +		/* Recover extents the device still holds for this region */
> > +		rc = cxl_region_add_existing_extents(cxlr_dax);
> > +		if (rc)
> > +			goto err_remove;
> > +
> 
> Should a failed scan fail the whole probe?
[...]
[A78]
> > +err_remove:
> > +	cxl_dax_region_remove(dev);
> > +	return rc;
> 
> 
> Is a probe failure meant to give the recovered extents back?

The probe fails, and because the devres action that returns the region's
groups is registered before the scan, what was recovered goes back to
the device.

Thanks,
Anisa
```

## Re: [PATCH v1 13/14] cxl/mem: Trace Dynamic capacity Event Record

```
On Mon, 30 Nov 2026 14:29:38 -0800, Alison Schofield wrote:
[...]
[A79]
> > User space can use trace events for debugging of DC capacity changes.
> 
> 'DC capacity' expands to 'Dynamic Capacity capacity', just write
> dynamic capacity changes.

Hi Alison,

All taken: "dynamic capacity changes".

[...]
[A80]
> > + * Dynamic Capacity Event Record - DER
> 
> 
> "DER" in this comment is the DRAM Event Record's acronym; the other
> records use their own initials (GMER, MMER, MSER).  DCER?

DCER.

[...]
[A81]
> > +	{ DCD_REGION_CONFIGURATION_UPDATED,	"Region Configuration Updated" } \
> > +)
> 
> Inconsistent strings, suggest
> s/Region Configuration Updated/Region configuration updated

"Region configuration updated".

[...]
[A82]
> > +		__field(u16, hostid)
> 
> Is Host ID ever valid in any record the host receives. Table 8-229
> defines it only for Add Capacity Response and Capacity Released, and
> those are reported only to the FM. Drop field?

host_id dropped.

[A83]
> > +		__field(u16, sh_extent_seq)
> > +	),
> 
> 
> flags byte is missing above. That's where MORE bit is.
> Other record tracepoints in this file record validity_flags.

The flags byte is traced so the More bit is visible.

[...]
[A84]
> Tidy up namings...
> sh_extent_seq in the entry, shared_extent_sequence in the output and
> shared_extn_seq in struct cxl_extent. Make the entry fields match the
> record fields?

The field is shared_extn_seq everywhere.

Thanks,
Anisa
```

## Re: [PATCH v1 14/14] Documentation/cxl: Document DCD extent handling

```
On Mon, 30 Nov 2026 14:59:14 -0800, Alison Schofield wrote:
[...]
[A85]
> > +For each record received, the host stages the offered extent on a
> > +pending list.  When the chain closes the host knows that every extent
> > +of this add event has arrived, and the whole pending list is validated
> > +before anything is accepted.  A chain whose closing record does not
> 
> 
> The code validates and onlines one tag group at a time. Only the Add
> response waits for the whole list. Should the doc say that?

Hi Alison,

Rewritten along your lines: validation is described per tag group.

[A86]
> > +arrive within 20 seconds is refused as a whole: the watchdog answers
> > +with an empty Add Dynamic Capacity Response so the device can reclaim
> > +the offer, and the staged extents are discarded.

The watchdog text is gone with the patch.

[...]
[A87]
> > +Group-level validation (:code:`cxl_validate_group()`,
> > +:code:`drivers/cxl/core/mbox.c`) drops the whole group if any check
> > +fails:
> > +
> > +* `Host-wide tag uniqueness`: a non-null tag must not already
> > +  correspond to a live :code:`cxl_dc_tag_group` anywhere on this host.
> > +  The orchestrator / Fabric Manager owns tag assignment (CXL r4.0
> > +  Section 9.13.3.1 "DCD Management by FM" and Section 7.6.7.6 "DCD
> > +  Management Command Set for LD-FAM"); the list in
> > +  :code:`drivers/cxl/core/extent.c` (:code:`cxl_tag_register()` /
> > +  :code:`cxl_tag_already_committed()`) catches firmware bugs and
> 
> 
> The section names a lot of static helpers and file paths that can go
> stale. The rules themselves stay valid. Maybe describe the rules and
> keep only the user-visible names, such as tag_groupX.Y, extentX.Y and
> untagged?

Static helper names and file paths are out; what remains in code font
is the user-visible names (cxl_region, dax_region, tag_groupX.Y,
extentX.Y) and PMD_SIZE, which the alignment rule is stated in terms of.

[...]
[A88]
> > +* The extent's DPA range must resolve to a CXL region via
> > +  :code:`cxl_dpa_to_region()`.  An extent with no owning region is
> > +  dropped, as is one whose :code:`dax_region` has not finished its
> > +  probe-time scan or has no driver bound (see Recovery below).
> 
> 
> There isn't a 'Recovery' section.

There is one now: "Recovering Extents", between Accepting and
Releasing, holds the bind-time scan of the device's extent list and
the recovery of a failed Release Dynamic Capacity command, and the
references name it.

[...]
[A89]
> > +A release may be initiated by the device (a Release Capacity event) or
> > +by the host, for example when tearing down a region.  A host may also
> > +issue a Release Dynamic Capacity Response not associated with any
> > +event, an "unsolicited release", at any time (CXL r4.0 Section 9.13.3).
> 
> 
> The spec calls opcode 4803h "Release Dynamic Capacity" (8.2.10.9.9.4).
> This section says "Release Dynamic Capacity Response" four times.
> Suggest using the spec name.

The command is the Release Dynamic Capacity command, 4803h.

[A90]
> > +The host-initiated path runs :code:`dc_tag_group_teardown()` for each
> > +tag group of the region: it invalidates the region's cached lines,
> > +returns the group with its own Release Dynamic Capacity Response and
> > +unregisters its extents.  The device-initiated path goes through the
> > +release chain in :code:`drivers/cxl/core/mbox.c`.
> 
> 
> This says teardown always invalidates, but teardown releases even when
> the invalidation fails (raised on patch 6), while the device-initiated
> path below keeps the group when it fails (patch 11). Whichever policy
> is chosen, update the doc to state it for both paths.

The cache-invalidation policy is stated for a device release, a region
teardown and a dax region bind.

[...]
[A91]
> > +* An extent the host does not own is acknowledged so the device knows
> > +  the host is not using it: its DPA range resolves to no region, to a
> > +  region whose :code:`cxlr_dax` is not set up, or to a range that
> > +  overlaps nothing the host owns (for example, an extent left over
> > +  from a host crash that has not yet been re-claimed, or a duplicate
> 
> 
> s/re-claimed/reclaimed

s/re-claimed/reclaimed.

Thanks,
Anisa
```

## Re: [PATCH v1 00/14] DCD CXL Series: Dynamic Capacity extent handling

```
On Mon, 30 Nov 2026 16:58:10 -0800, Alison Schofield wrote:
[A92]
> > As discussed previously, the remaining DCD series will be split for
> > reviewability. I made the following split:
> 
> Describing the split is important, yet I'd still like a blurb for 
> those not reading the history. ie  - say what Dynamic Capacity Devices are,
> what the kernel cannot do with them today, then what this half adds (as
> you write below).

Hi Alison,

Thanks for the cover letter review.  For v2: a short blurb on what DCD
is, what the kernel cannot do today and what this half adds.

[...]
[A94]
> >         decoderX.Y/mode/{dynamic ram |
> 
> s/dynamic ram/dynamic_ram
> Note this is correct as 'dynamic_ram' in actual ABI file, just not
> here for reader.

s/dynamic ram/dynamic_ram/.

[...]
[A95]
> > is to iterate over DC partitions and find the first one that
> > matches. If none match, it's refused with -ENXIO.
> 
> Code returns -EINVAL from cxl_dpa_set_part(), the same for an
> unknown string. -ENXIO is only from mode_store() we DCD disabled.

The error from a mode write for a decoder whose device has no matching
partition is -EINVAL, as for an unknown string; -ENXIO is returned when
DCD is disabled on the memdev, and when the partition exists but has no
capacity.

[...]
[A96]
> >   dax_regionX/tag_groupX.Y/{uuid,size}
> >                           /extentX.Y/{offset,length[,shared_extent_seq]}
> 
> Should directory layout be described here?

Plus the directory layout and which later series consumes it.

[...]
[A97]
> > Accepted capacity appears under the region's dax_regionX grouped by tag.
> > Under each tag_groupX.Y directory, is the group's UUID, combined size
> > of all extents in the group, and each extentX.Y in the group.
> > Each extentX.Y shows its offset, length, and if shared: shared_extn_seq.
> 
> 
> The attribute is shared_extent_seq in the tree above and shared_extn_seq
> here. Match those.

Made them the same: the attribute is shared_extn_seq, like the struct
field, the trace event and the documentation, and libcxl reads it under
that name.

[A98]
> A couple of things to tidy up:
> 
> 1) Some patches are authored as anisa.su887@gmail.com but signed off
> as anisa.su@samsung.com. Those need to match.

Fixed: every patch of mine is authored as anisa.su@samsung.com, the
same address as the Signed-off-by; Ira's keep his authorship with my
sign-off after his.

[A99]
> 2) shareable vs sharable both are valid spelling, but using only one spelling
> lets a single grep find every place that deals with it. CXL subsystem already
> follows CDAT here and uses shareable, so I think as the second comer, DCD
> should do same. There is a mismash now of uses, please make all shareable.

sharable -> shareable throughout, including the sysfs selectors
dynamic_ram_shareable and dynamic_ram_shareable_ro (also Jonathan).

Beyond the thread, a second pass over the v2 branches with the sashiko
review bot caught three things I had marked as done in the changelogs
but had not actually fixed, now folded into the patches: an extent that
duplicates or overlaps an earlier extent of the *same* More-chain is now
dropped by the host (your point [A30] and sashiko's finding on the Add
Capacity patch
were about exactly that), a zero-length Release record is refused
instead of releasing the whole group [A60], and patch 1 had picked up an
unrelated edit of a habanalabs contact address from the sharab->shareab
rename.  The cxl_test mock now refuses an Add response that overlaps
accepted capacity, as real devices do, and the ndctl suite has tests for
both driver-side checks.

The same pass found a few more things worth knowing about, also folded
in: the alignment check judges the host physical address rather than
the DPA (the misaligned-groups patch, see there); the DC event log is
drained after the
four standard logs; the devres action that drops an open chain is
registered late in cxl_mem_probe(), so a probe retried while the topology
comes up does not drop a chain in flight; and after a log overflow the
host first drops a chain the lost records may have belonged to.  In the
DAX half a Forced Capacity Release is handled by re-reading the extent
list instead of acting on the records, and a group the re-read gives up
returns its still-listed members with a Release DC.  The dynamic_ram_1
sysfs group also shows only what is known: it is re-evaluated when
cxl_event_config() turns DCD off after the memdev registered, and
shareable and read_only appear once the partition's DSMAS entry has
been applied, as qos_class does, instead of reading 0 until then.

Thanks,
Anisa
```

## Re: [PATCH v1 00/14] DCD CXL Series: Dynamic Capacity extent handling (Alison's second mail, testing)

```
On Mon, 30 Nov 2026 18:20:30 -0800, Alison Schofield wrote:
[...]
[A93]
> In addition to that I'd like to get something the CI can run. I get that
> nothing runs today without cxl-test changes, and some of the unit test
> depends on DAX, which is the next third of these patch sets.
> 
> Here are a couple of options that work w DCD still disabled for real devices:
> 
> cxl_test mocking:
> We could move the DC parts of the cxl_test mock into this series, with DCD
> enabled for mock memdevs only, so the add, release and recovery paths run
> against the mock and a test can check the tag_groupX.Y, untagged and
> extentX.Y devices and the responses the mock receives. This can exercise
> questions raised in this review: a tag spanning two regions, an Add response
> that fails, like an Add before the dax driver binds, a release during region
> teardown, and recovered extents that cross a decoder. (plus a few more)

Hi Alison,

On testing:

Done, with a bit more than the two mock commits: this series now ends
with the cxl sysfs (the memX/dynamic_ram_1 partition group, the
tag_groupX.Y and extentX.Y attributes, the create_dynamic_ram*_region
root decoder attributes) and the two cxl_test mock commits (the dynamic
event logs, the DC regions in the mock memdev).  Nothing in them is dax;
they had sat in the DAX half only because they were written after it.
cxl_walk_cel() still forces DCD off for every real device until the DAX
half enables it; the mock enables it for its own memdevs, so the add,
release and recovery paths run against the mock and the tag_groupX.Y,
untagged extentX.Y and extentX.Y devices can be checked.

The ndctl side is a branch with the extent-handling tests of the DCD
suite and nothing that needs a DAX device (ndctl-part-1 in
github.com/anisa-su993/anisa-ndctl, 18 tests): the pre-existing extents
read at probe, untagged extents in one chain staying independent, the
More bit, a tag spanning two regions, a tag reused in a second Add, a
re-offered or overlapping extent and a duplicate inside one chain
dropping their group, a misaligned extent, a shareable group with a
sequence gap, a zero-length Release record, release as a More-chain,
an Add refused before the dax driver binds and accepted after it, the
extents returned when the driver unbinds, and a region destroyed with
extents still in it.  Recovered extents that cross a decoder are not
covered yet; the mock's two pre-existing extents (64M at 128M and at
256M of a 512M partition) both sit inside one decoder's range.  The
forced-release and log-overflow recovery
tests stay with the DAX half, which recovers where this half panics.

> kunit tests:
> The kunit patches queued for 7.5 already adds a stub mailbox, which makes
> a quick* add for: Add and Release responses split across payloads with the
> More flag, extent list paging and generation retry, and the group
> checks, and a zero-length extent.
> 
> * quick may be unfair, but it's based on my recent experience using
> ai assistance for the cxl kunit series. Also I'd be willing to help out
> with any of these piece, cxl-test, cxl-dcd.sh, or kunit cases.

Help with the kunit side (split responses with the More flag, extent
list paging and generation retry, the group checks, zero-length extents)
would be very welcome once the stub mailbox lands; I can start from your
list.

Thanks,
Anisa
```

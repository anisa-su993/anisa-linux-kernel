# Draft replies to Jonathan Cameron

Mailing-list form (interleaved, trimmed quotes) of the replies to Jonathan's four
messages of 17 Nov on patches 02, 03, 04 and 05.  All four already have replies from
Anisa on list (4 Dec and 21 Nov), so every block below is a follow-up.  Every item he
raised is in v2 (see matrix-verdicts.md: J1-J12).  What is left is a short note on two
things that changed after the replies, which fits best in the v2 cover letter or as a
follow-up on the patch 04 thread.  [Jn] lines are tracking ids: strip before sending.

## Re: [PATCH v1 02/14] cxl/port: Add dynamic capacity options to endpoint decoder mode

```
On Tue, 17 Nov 2026 02:22:28 +0000, Jonathan Cameron wrote:
[...]
[J1]
> > Expand the decoder mode to accept 'dynamic_ram', 'dynamic_ram_shared',
> Time to argue about bikeshed colors.
> 
> So we want the subtle distinction between shared and shareable?
> Shared implies it is happening, shareable that it might.
> 
> I don't really care either way.

Hi Jonathan,

As replied: shareable spelling everywhere.

[...]
[J2]
> > +/* Type-2 devices have no memdev state; nothing else leaves @cxlds NULL here */
> 
> Seems like an odd comment given cxlds isn't visibly used in here.
> Perhaps needs to refer to it via a specific path?

[J2: already answered on list (Anisa, 4 Dec, lore msg 47.txt, patch 02) and done
in v2 (the core.h comment above cxled_dcd_enabled() reads "Type-2 devices have no
memdev state, so @mds is NULL for them"; matrix-verdicts.md J2 VERIFIED).  Nothing to add here;
snip this passage before sending.]

Thanks,
Anisa
```

## Re: [PATCH v1 03/14] cxl/region: Add dynamic DAX region support

```
On Tue, 17 Nov 2026 02:32:01 +0000, Jonathan Cameron wrote:
[...]
[J3]
> > that cxl_dax_region_probe() creates for every region gets size 0
> > instead of the region size: a seed that claims no capacity the device
> > has not offered yet.  Its dax_region is created with IORESOURCE_DAX_DCD
> no capacity has not been offered?   no capacity as the device
> has not offered any yet. perhaps.

Hi Jonathan,

[J3: already answered on list (Anisa, 4 Dec, lore msg 51.txt, patch 03) and done
in v2 (the "seed that claims no capacity" changelog sentence; matrix-verdicts.md J3 VERIFIED).  Nothing to add here;
snip this passage before sending.]

[...]
[J4]
> > +		rc = attach_target(cxlr, cxled, pos, TASK_INTERRUPTIBLE);
> >  out:
> >  		put_device(dev);
> Could tidy this up whilst here and use a __free() for the put device.
> Entirely up to you though.

[J4: already answered on list (Anisa, 4 Dec, lore msg 51.txt, patch 03) and done
in v2 (the __free() for the put_device() in store_targetN(); matrix-verdicts.md J4 VERIFIED).  Nothing to add here;
snip this passage before sending.]

[...]
[J5]
> >  	if (part < 0)
> >  		return ERR_PTR(-EBUSY);
> 
> There are quite a few cxled->part[part] lookups in this function. Perhaps
> a local variable for that is worth introducing?

[J5: already answered on list (Anisa, 4 Dec, lore msg 51.txt, patch 03) and done
in v2 (the local variable for the part[part] lookups in construct_region(); matrix-verdicts.md J5 VERIFIED).  Nothing to add here;
snip this passage before sending.]

Thanks,
Anisa
```

## Re: [PATCH v1 04/14] cxl/mem: Introduce DC event handlers

```
On Tue, 17 Nov 2026 02:54:27 +0000, Jonathan Cameron wrote:
[...]
[J6]
> Sashiko does raise an interesting question about trailing events
> in a chain after an error.  If it's shared capacity we aren't allowed
> a partial accept. Otherwise it is fine (I think) but perhaps not complexity we
> want.  So probably need some flag to say problem occured on a record
> with more flag set. Keep dropping until we have had a closing record.

Hi Jonathan,

As replied: the discard flag for a staging failure mid-chain.

[J7]
> For force release, I'm not sure if we should just panic() (maybe
> with a sanity check that the range was mapped) or ignore it and
> die in a storm of poison (hopefully rather than zeros).

Two small updates since my last reply on this thread, so v2 does not
surprise you:

1. Forced Capacity Release.  The CXL half still panics on a Forced
   Capacity Release record, as discussed (and, after a log overflow, on
   an extent it holds that the device no longer lists).  The DAX half
   stops trusting the records instead: the device has already taken the
   capacity back and wants none of it returned, so the host re-reads the
   device's extent list and gives up every group with a member the
   device no longer lists, without a response.  Members of such a group
   that the device still lists are returned with a Release Dynamic
   Capacity command (a release of one member releases the group), and
   the host panics when a group cannot be removed, which the DAX layer
   refuses only while a dax device is built over it.  The documentation
   says so in both series.

2. Event log overflow.  Alison pointed at 9.13.3: after a Dynamic Capacity
   log overflow the host has to re-read the extent list.  v2 adds a patch
   that does that once the log is drained, first dropping a chain the
   lost records may have belonged to; capacity the host holds that the
   device no longer lists is handled exactly like the forced release
   above.

[...]
[J8]
> > +		if (pl_index == max_extents) {
> Maybe flip?
> 		if (pl_index != max_extents)
> 			continue;
> 
> 		flags = 0;
> 
> 		...

As replied: the flipped `if (pl_index != max_extents) continue;`.

[...]
[J9]
> > +	extent = kmemdup(to_add, sizeof(*extent), GFP_KERNEL);
> 
> Maybe scatter some __free() magic in here and no_free_ptr() where
> they get handed off..
[...]
> > +	node->extent = extent;
> e.g.
> 	node->extent = no_free_ptr(extent);
> 
> > +	list_add_tail(&node->list, pending);
> 
> 	list_add_tail(&no_free_ptr(node)->list, pending);

As replied: the embedded struct cxl_extent in the pending list node.

[...]
[J10]
> > +			if (type == CXL_EVENT_TYPE_DCD)
> > +				cxl_handle_dcd_event_records(mds,
> > +							     &payload->records[i]);
> 
> Just go long on that one. I wouldn't do the normal thing of flipping the condition
> because this being out of line makes sense as its an oddity in this function.

[J10: already answered on list (Anisa, 4 Dec, lore msg 53.txt, patch 04) and done
in v2 (the one-line cxl_handle_dcd_event_records() call; matrix-verdicts.md J10 VERIFIED).  Nothing to add here;
snip this passage before sending.]

[...]
[J11]
> > +#include <linux/xarray.h>
> 
> This looks misplaces as nothing in the header changed
> that has anything to do with xarrays.

As replied: the xarray include moved to the patch that adds struct
cxl_dc_tag_group.

The rest is as replied: shareable spelling everywhere, and the 20 s
watchdog patch dropped.

Thanks,
Anisa
```

## Re: [PATCH v1 05/14] cxl/mem: Add 20 second timeout for stalled DC event chains

```
On Tue, 17 Nov 2026 03:00:14 +0000, Jonathan Cameron wrote:
[...]
[J12]
> My gut feeling on this is don't paper over it. 
> I think there should be a standard recovery flow from crashed fabric
> manager and today we may have a hole here that needs closing. That
> might be as simple as a zero length dcd extent sent with the more
> flag not set to terminate any sequences in flight.
> 
> Lost mailbox responses should only happen if something worse
> went on so I'd expect some other ras indication.
> 
> Anyhow, I'd suggest asking your spec folk to raise this (or poking John
> Groves)..

On Sat, 21 Nov 2026 05:47:11 +0900, Anisa Su wrote:
> Sorry I was actually mistaken. I double-checked the spec and
> the FMAPI Initiate Add/Release is a single command with all extents included,
> not split across multiple payloads, so a crashed FM should not cause issues
> on the host side.
> 
> And the device only clears records when the host sends the Clear Event
> Records command, so records should not be lost. I think this patch cna
> be dropped actually.
> 
> The only reason afaict the host wouldn't receive a closing record would
> be a device bug.

[Already answered (21 Nov); nothing to add.  v2's cover letter should
list the drop.]

Hi Jonathan,

To confirm: the patch is dropped because the FM API add/release is a
single command, so a stalled chain is a device bug, not a protocol hole.

Thanks,
Anisa
```

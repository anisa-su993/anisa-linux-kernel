# Draft replies to Richard Cheng (icheng@nvidia.com)

Two messages from Richard (12 Nov, patches 06 and 11), in mailing-list form: his text quoted and
trimmed, Anisa's answer under each passage.  `[R1]`/`[R2]` lines carry the matrix-items.md ids;
strip them before sending.  The patch 06 mail already has a reply on list (Anisa, 17 Nov, msg 24,
"re-order the steps in cxl_add_pending() ... maybe we can retry X number of times"): the text below
is a follow-up stating what v2 does, since that reply promised a retry that v2 does not have, and it
quotes the passages of her own reply that it corrects or picks up.  The patch 11 mail has no reply yet.

## Re: [PATCH v1 06/14] cxl/extent: Handle DC Add Capacity events

```
On Thu, 12 Nov 2026 11:34:45 +0800, Richard Cheng wrote:
[...]
[R1]
> I'm thinking CXL/DAX should have a clearer boundary split.
>
> - CXL owns the device protocol, capacity acceptance, and recovery
>   when the mailbox outcome is uncertain
> - DAX owns local resource management, all-or-none group insertion,
>   and userspace claims.

Hi Richard,

Following up with what v2 does for the boundary you described.

> The interface should distinguish preparing resources from making them available.
> CXL can ask DAX to prepare a group before sending the Add Capacity Response,
> but those resources must remain unclaimable until CXL confirms acceptance
> with the device.
>
> CXL then tells DAX to make the group available. On a definite refusal,
> CXl requests cleanup. On an uncertain result, CXL keeps the group unavailable
> and reconciles the device state.
>
> The current ordering adds DAX resources before the Add Capacity Response
> completes. A successful dax_region_add_resources() only means that local
> insertion succeeded, it doesn't establish that the device accepted the
> allocation.

cxl_add_pending() now runs in three steps: validate and build every tag
group of the chain (nothing is visible to DAX yet), send the Add Dynamic
Capacity Response, then online each accepted group and hand it to the
dax region.  A group that fails to online, or that the dax region
refuses, is already the host's on the device, so it goes straight back
with a Release Dynamic Capacity command instead of staying pending.

> That coordiation belongs in CXL. DAX should provide the resource
> operations and enforce availability according to CXL's decision.

So CXL decides acceptance and recovery, and DAX only ever sees capacity
the device has already confirmed as the host's.  DAX's say is limited to
refusing a group (then CXL releases it) and refusing a device-initiated
release while a dax device still uses the group.

On Tue, 17 Nov 2026 06:53:41 +0900, Anisa Su wrote:
[...]
> If onlining to DAX fails, then send a Release DC Response. If Release DC
> response fails, maybe we can retry X number of times.

On the retry I floated earlier: I did not add one.  If that Release DC
fails, the host logs it at error level with the group's tag and leaves
it there; the device goes on counting that capacity as the host's, but
either side can recover it.  The FM's next release of the range is
acknowledged as untracked because the host holds nothing there (the same
path that cleans up after a host crash; a forced release needs no answer
at all), and the existing-extent scan at the next dax region bind reads
it back from the device's extent list.
A retry from the event thread would only ever help a transient mailbox
failure, and the mailbox layer already serialises and times out on its
own; a device that rejects the release will reject it again.
cxl-driver.rst now says all of this.

[...]
> Also is it harder to review the series separately? While I was
> splitting the series, I thought it may be difficult to make a very clean
> split. Since you mentioned about onlining to DAX, which is not in this series,
> I assume you looked at the DAX half.

The boundary between the two series is as it was: the notify hook that
onlines a group into the dax region is the first patch of the DAX half.
What moved is the cxl sysfs (the dynamic_ram_1 partition, the extent and
tag group attributes, create_dynamic_ram*_region) and the cxl_test mock,
which are now at the end of this series, with DCD enabled for the mock
memdevs only, so that this half can be tested on its own.

Thanks,
Anisa
```

## Re: [PATCH v1 11/14] cxl/extent: Handle DC Release Capacity events

```
On Thu, 12 Nov 2026 15:34:03 +0800, Richard Cheng wrote:
[...]
[R2; sashiko (S14) and Alison (A61) raised the same window]
> Release lookup should be able to distinguish "no owned capacity" from
> "teardown ist still in progress".
>
> In patch 6, it clears "cxlr->cxlr_dax" before driver cleanup finishes.
> During that window, cxl_resolve_extent() returns -ENXIO, and cxl_rm_pending()
> treats the extent as untracked and ack its release. The missing pointer
> doesn't establish that DAX has finished stopping access to the memory.

Hi Richard,

Sorry for the slow reply on this one; it is addressed in v2 as follows.

The release lookup no longer goes through cxlr->cxlr_dax, so the pointer
being cleared during teardown can no longer make an owned extent look
untracked.  Online tag groups sit on one host-wide list from the moment
they are onlined until cxl_rm_tag_group() removes them, and
cxl_resolve_extent() finds a memdev's groups there by what the group
itself records: its dax region, and the memdev that region took a
reference on when it was created.

> CXL should remain responsible for the capacity until it's safely returned.
> DAX should stop new claims and finish stopping existing access.
>
> The release path needs to recognize that teardown is in progress and leave
> the release to the teardown owner. Removing the lookup entry alone must
> not authorize returning the capacity.

Teardown and device-initiated release are then serialized on
cxl_rwsem.region: the teardown unbinds the dax driver, then
cxl_dax_region_release_groups() takes the write lock, invalidates the
region's cached lines and returns every group with its own Release DC,
while cxl_rm_pending() resolves and releases under the read lock.  A
release record that arrives during a
teardown therefore either runs before it (and finds the group, which is
released only if no dax device uses it) or after it (and finds nothing,
because the teardown has already returned that capacity to the device).
-ENXIO now means exactly "the host owns nothing in this range"; the
previous premature ack is gone.

CXL stays the owner until the capacity is returned: the only decision
the DAX side makes is to refuse a release with -EBUSY while a dax device
still maps the group, in which case the group is held and the record is
left for the device to retry.

Thanks,
Anisa
```

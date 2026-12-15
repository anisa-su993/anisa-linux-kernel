Draft v2 cover letter for the CXL half of the DCD series: branch dcd-cxl-v2
(tag cxl-half-r22, tip 2cfdef7826, 20 commits on 0c2bc7e77f = v7.4-rc7).

Note (11 Dec, later): the branch was rebuilt as r16 after this draft.  r16 differs from r13 by
a reworded comment in drivers/cxl/core/mbox.c (patch 04), the dropped Reviewed-by on patch 06 and
one added Changes item on patch 20 (Anisa's decisions), so the SHAs cited in the verification
notes below are r13's.  Note (12 Dec): r17 adds the dax region's memdev reference (Sashiko S9,
patches 05, 10, 11, 13, 16; the bullet "The dax region holds references..." below) and the
changelog audit's corrections (changelog-audit-r17.md), among them three documentation fixes
(patches 14, 18; the DAX half's 26); r18 adds the tag-group length check in patch 05 (the bullet
"A tag group of more than 65536 extents" below); r19 (12 Dec, later) makes patch 05's
cxl_validate_extent() refuse a zero or wrapping length in its own right, with its own message,
before the region lookup (Alison's A44; the bullet "An extent must resolve to a dynamic capacity
region" below).  r20 (14 Dec) folds in the fixes Anisa picked from the Sashiko r17 run
(fixes-squashed.md 15): patch 04 refuses the two DCD response commands on the RAW path and
kvzallocs the response; patch 10 refuses a zero-length release record in its own right (B.22);
patch 11 logs why a region without cache invalidation does not probe; patch 14 gets three
clarifications; patch 15 takes the memdev lock around its sysfs refresh; patch 16 reads
cxlr->shareable; patch 20's mock checks offer order per tag, honours the response's More flag
and fixes the inject comment.  Patches 15-20 carry no Changes section, as they were never on
the list.  dcd-cxl-v2 = cxl-half-r20 = dd00003f07; dcd-dax-v2 = the DAX half on top of it, tip
1c4094943e = squashed-r20 (29 commits; the .github commit is out).  r21 (14 Dec, later;
fixes-squashed.md 16): patch 09 refuses a repeated tag in the Add response (the bullet
"Cross-region tag uniqueness" below is rewritten); patch 10 invalidates once per region for a
release chain (the bullet "A release chain resolves..." below); patch 11 drops, rather than
releases, a recovered group that repeats held capacity; patch 14 follows; patch 20's mock sets
partitions_returned first.  r21b rewords one paragraph of patch 10's message (the DAX in-use
check "is added separately"); r21c rewords one comment in the DAX half (position 22), so the
CXL half is unchanged; r21d changes messages only (single spacing in all 29, patch 11's title
and second paragraph); r21e states the one-region rule for a tag group as a Linux choice in
patches 5, 8, 11 and 14 (two comments, the rst, three messages); r21f adds a warning in patch 5
when a group spanning two regions is refused; r21g gives patch 14's rst a Recovering Extents
section (A88); r21h stubs cxl_region_invalidate_memregion() for CONFIG_CXL_REGION=n (Sashiko).
r21i re-credits patch 04's first Changes item; r21j rewords its sixth (the single empty
Release DC check); r21k drops patch 13's only development-time item (new in v2); r21l applies five small
Sashiko items (patches 09, 15, 20) with no Changes entries.
r22 is r21l rebased onto v7.4-rc7 (no conflicts, same diff).
dcd-cxl-v2 = cxl-half-r22 = 2cfdef7826; dcd-dax-v2 tip e3fcb07c54 = squashed-r22.  The
r17-r21 verification rows are in build-and-tests.md.

```
Subject: [PATCH v2 00/20] DCD CXL Series: Dynamic Capacity extent handling

A CXL Dynamic Capacity Device (DCD) carries memory that a fabric
manager assigns to a host, and takes back, while the system runs.  The
device advertises that capacity as DC Regions, which Linux calls DC
partitions so that "region" keeps its software meaning, and hands it
to the host in chunks called extents.  An Add Capacity event offers
extents; the host answers with an Add Dynamic Capacity Response naming
the ones it accepts.  A Release Capacity event asks for extents back;
the host answers with a Release Dynamic Capacity command once it has
stopped using them.  Extents that share a tag form one allocation, and
on a shareable partition the same tagged allocation may be offered to
several hosts.

Today the kernel enumerates a DC partition (Get Dynamic Capacity
Configuration, the CDAT DSMAS flags, the DC event interrupt) and then
turns DCD off in cxl_walk_cel().  An endpoint decoder cannot be pointed
at the partition, no region can be built on it, no DC event is read,
and capacity a fabric manager assigns to the host is unusable.

This series is the CXL side of the remaining support: it lets a
decoder and a region claim a DC partition, reads the DC event log,
validates offered extents and builds them into tag groups, answers
Add and Release events, recovers extents the device already holds when
the dax region's driver binds, re-reads the extent list after a DC
event log overflow, and exposes the partition, the tag groups and the
extents in sysfs.  Extents become usable only with the second series,
the DAX half, which builds DAX devices on them and turns DCD on for
real devices.

Until then DCD stays off on real devices: cxl_walk_cel() leaves
dcd_supported false, so the partition, the dynamic_ram decoder modes,
the tag groups and the extents do not appear, and the DC event log is
not read.  The one exception is the root decoder's four
create_dynamic_ram*_region files, which this series shows on every
RAM-capable root decoder, as create_ram_region is shown.  They cannot
be hidden behind dcd_supported: that flag belongs to a memdev, and a
root decoder has none to ask.  It is created from the CFMWS before any
memdev probes, its attributes' visibility is decided once when it is
added, and the memdevs below it change at run time.  The files are
there because ndctl derives a root decoder's DC capability from the
presence of create_dynamic_ram_region, and cxl_test, where the mock
turns DCD on, creates its DC regions through them.  A region created
through them on hardware cannot take a target until the DAX half
lands.

The split
=========

As discussed on v1, the remaining DCD work is split for reviewability.
This series, the CXL half, covers:

  - the dynamic_ram* endpoint decoder modes and dynamic DAX regions
    (0-sized seed device, no HPA until extents arrive)
  - the DC event handler pipeline: More-chains, staging, responses
  - Add Capacity: per-extent validation, tag groups, the Add response,
    onlining each accepted group as tag_groupX.Y / extentX.Y devices
  - Release Capacity: a group is released whole, one Release DC per
    chain; forced release
  - recovery of existing extents when the dax region probes
  - the extent list re-read after a DC event log overflow
  - the Dynamic Capacity Event Record trace event
  - the cxl sysfs: memX/dynamic_ram_1, the extentX.Y and tag_groupX.Y
    attributes, the create_dynamic_ram*_region root decoder files
  - the cxl_test mock: dynamic event logs and DC regions in the mock
    memdev, with extent inject / delete / force-delete / lose knobs
  - documentation of the extent handling

The DAX half, posted separately, surfaces accepted tag groups as
dax_resources, builds DAX devices on them by tag, refuses writable
opens of read-only capacity, documents DC-backed DAX regions, and
finally turns DCD on for every device that implements the commands.

Compared with v1, the four cxl sysfs commits (patches 15-18) and the
two cxl_test mock commits (19-20) moved from the DAX half into this
one.  Nothing in them is dax; they had sat in the DAX half only
because they were written after it.  cxl_walk_cel() still forces DCD
off for every real device until the DAX half's enable commit; the mock
enables it for its own memdevs (patch 20), so the add, release and
recovery paths run against the mock and the tag_groupX.Y, untagged
extentX.Y and extentX.Y devices can be checked, and this series can be
tested on its own.

Sysfs interface
---------------

The sysfs spanning both halves is now all in this one:

  memX/dynamic_ram_1/{size,qos_class,shareable,read_only}
      The first DC partition.  Present only while DCD is enabled for
      the device; shareable and read_only appear once the partition's
      CDAT DSMAS entry has been applied, when the endpoint port probes.

  decoderX.Y/mode
      Written with one of dynamic_ram, dynamic_ram_shareable,
      dynamic_ram_ro or dynamic_ram_shareable_ro; the selector names
      the shareable and read-only properties the partition must have.
      An unknown selector, or no partition with those properties, is
      refused with -EINVAL; -ENXIO when DCD is disabled for the memdev
      or the partition has no capacity.  (v1 said -ENXIO for both.)

  decoder0.0/create_dynamic_ram_region
  decoder0.0/create_dynamic_ram_shareable_region
  decoder0.0/create_dynamic_ram_ro_region
  decoder0.0/create_dynamic_ram_shareable_ro_region
      Create a dynamic region by hand with its properties fixed; every
      endpoint decoder attached must match them.  regionZ/mode reports
      the selector.  Interleaving is refused for now.

  dax_regionX/tag_groupX.Y/{uuid,size}
  dax_regionX/tag_groupX.Y/extentX.Y/{offset,length[,shared_extn_seq]}
  dax_regionX/extentX.Y/{offset,length}
      Accepted capacity under the region's dax_regionX, grouped by tag.
      An untagged extent is an allocation of its own and sits directly
      under the dax_region; v1's "untagged" directory is gone.
      shared_extn_seq is present on a shareable partition only.

Patch organization
==================

    1: (helper) region search returns the endpoint decoder for a DPA.
    2: Add dynamic_ram* endpoint decoder modes.
    3: Dynamic DAX regions: 0-size seed device until extents arrive.
    4: DC event handler pipeline with stubbed add / release logic.
  5-9: Add Capacity: validation, cxl_dc_tag_group / cxl_dc_extent,
       alignment, partition rules, tag-group semantics, tag uniqueness.
   10: Release Capacity: groups released whole, Release DC response.
   11: Recover existing extents when a DC region's dax_region probes.
   12: Trace event for Dynamic Capacity event records.
   13: Re-read the extent list after a DC event log overflow (new).
   14: Documentation of the extent handling.
15-18: cxl sysfs (moved from the DAX half).
19-20: cxl_test mock (moved from the DAX half).

Patch 14 explains how tags and shared extent sequence numbers are
handled and is a good place to start.

Changes since v1
================

Forced Capacity Release and the DC event log
--------------------------------------------

- A Forced Capacity Release event panics the host instead of being
  ignored: the device has already taken the capacity back, and it may
  have been in use (Jonathan Cameron).  That is the policy of this
  half.  The DAX half does not act on the records at all: it re-reads
  the device's extent list, gives up every group with a member the
  device no longer lists, returns the members the device still lists
  with a Release Dynamic Capacity command, and panics only when a dax
  device maps the lost capacity.
- New patch 13: after a DC event log overflow the host reads the
  extent list again once the log is drained (CXL r4.0 Section 9.13.3);
  an extent it holds that is no longer listed is treated as forcibly
  released (Alison Schofield).  A chain the lost records may have
  belonged to is dropped first, so the next record does not join it
  (Sashiko).

Series layout
-------------

- The four cxl sysfs commits (15-18) and the two cxl_test mock commits
  (19-20) moved here from the DAX half, and the mock enables DCD for
  its own memdevs, so this half can be tested on its own (Alison
  Schofield).
- v1 patch 05, the 20 second watchdog for stalled chains, is dropped:
  the FM API add and release are single commands, so a chain that
  never closes is a device bug, not a protocol hole.  A chain still
  open when the memdev driver detaches (unbind, AER reset recovery) is
  dropped instead, by a devres action of cxl_mem_probe() (after
  Jonathan Cameron's thread).  The chain mutex that came with the
  watchdog is introduced in patch 11, where the existing-extent scan
  becomes the second user of the staging context.
- "sharable" is spelled "shareable" throughout, including the decoder
  mode selectors dynamic_ram_shareable and dynamic_ram_shareable_ro
  (Jonathan Cameron, Alison Schofield).

Event chain handling (patch 04)
-------------------------------

- A record that fails to stage no longer splits its chain in two: the
  whole chain is refused once, at its closing record, with an empty
  Add response (Jonathan Cameron, Alison Schofield, Sashiko).
- The devres action that drops an open chain is registered last in
  cxl_mem_probe(), after the steps that fail while the port topology
  is still coming up, so a probe retried later does not drop a chain
  in flight (Sashiko).
- The DC event log is drained after the Fatal, Failure, Warning and
  Informational logs: the extents of a DC record take work, and a
  fatal record must not wait for it (Sashiko).
- The Add Dynamic Capacity Response and Release Dynamic Capacity
  commands are refused on the RAW mailbox path, like Set Partition
  Info: a raw release hands back DPA under a live mapping, and a raw
  response accepts an offer the host never tracked (Sashiko).

Add Capacity (patch 05)
-----------------------

- Add Capacity runs in three steps: validate and build every tag group
  of the chain, send the Add Dynamic Capacity Response, then online
  each accepted group.  A group that fails to online, or that the dax
  side refuses once the DAX half is in, is already the host's on the
  device and is given back with a Release Dynamic Capacity command
  instead of being left pending (Richard Cheng, Sashiko).
- Online groups sit on one host-wide list instead of a per-region
  xarray; the add-side overlap check walks it, the extentX.Y id comes
  from an ida, and the extent devices are plain kfree()d since nothing
  walks them under RCU.  Tag group teardown is synchronous and
  nr_extents a fixed member count (Richard Cheng, Sashiko).
- Region teardown releases the region's groups from
  cxlr_dax_unregister(), after the dax driver unbinds, instead of one
  devres action per group; cxl_rm_tag_group() is the one teardown
  (Richard Cheng).
- The dax region holds references on its endpoint decoder and on the
  memdev behind it, as a pmem region holds the memdevs it maps.  The
  teardown's Release DC and the existing-extent scan use the memdev's
  driver state under cxl_memdev_rwsem with a cxlmd->cxlds check, as the
  memdev ioctls do: the detach that starts a teardown drops
  cxl_rwsem.region before the region driver is released, so the memdev
  can be deleted by then (Sashiko).
- A tag group of more than 65536 extents, more than the u16 seq_num
  can number, is refused before it is built instead of wrapping the
  position (Sashiko).
- A duplicate or overlapping extent is caught when its counterpart is
  earlier in the same chain, not only when it is already online
  (Sashiko, Alison Schofield).  tag_group_insert_extent() refuses an
  extent whose region differs from its group's: a tag spanning two
  decoders of one DC partition otherwise joined the first region's
  group with the second region's HPA offset (Sashiko).
- The per-region "untagged" device is gone: untagged extents are
  extentX.Y children of the dax_region itself, so cxl_dax_region
  carries no DCD-only struct device.
- An extent must resolve to a dynamic capacity region, and a zero
  length, or one that wraps the address space, is refused as an invalid
  length in its own right, here rather than two patches later; the
  group is no longer sorted here, the sort by
  shared_extn_seq comes with the rule it serves in patch 08; the
  cxl_core globals carry the cxl_ prefix (Alison Schofield).
- An aborted chain's empty Add response is sent under the region lock,
  so it cannot land inside a region teardown's Release DC chain (after
  Alison Schofield's question on chained payloads).
- A Release Dynamic Capacity command that fails, after a group could
  not be onlined or at region teardown, is reported at error level and
  not retried: the device goes on counting that capacity as the host's
  until the FM releases the range again or the dax region is re-bound,
  and the documentation says how it is recovered (Richard Cheng).
- cxl_send_dc_response() returns -ENOMEM when its empty fallback
  refused extents the caller accepted, and the region lookup reads
  cxlmd->endpoint under the memdev device lock the chain handler holds
  (Sashiko).

Extent validation and tag groups (patches 06-09)
------------------------------------------------

- Alignment is judged on the host physical address the dax region
  maps, not on the DPA, in cxl_validate_extent(), which already holds
  the decoder: a decoder whose HPA and DPA bases differ by a fraction
  of PMD_SIZE would otherwise refuse mappable extents and pass
  unmappable ones (Sashiko).  I dropped Alison's Reviewed-by on patch
  06, since the check she reviewed was rewritten.
- The partition comes from the endpoint decoder the extent resolved
  to, not from a second lookup over the device's partitions;
  cxl_extent_dc_partition() is gone (Alison Schofield).
- A tag group is accepted or refused whole.  For a shareable group the
  dense 0..n-1 rule is one comparison of each extent's shared_extn_seq
  with its position in the sorted group; cxl_check_group_seq(),
  cxl_group_is_shareable() and cxl_check_group_partition() are gone,
  since a group that lands in one region is in one partition (Alison
  Schofield).
- Cross-region tag uniqueness is checked on the host-wide list of
  online groups, in place of the cxl_tag_* registry: a group that
  repeats an online tag is refused in the Add response, and the check
  is made again as the group registers, under the list lock, for two
  memdevs accepting the same tag at once.  One online group per tag is
  stated as the host's rule, without a claim about what the spec
  requires, and the warning no longer calls a repeated tag a firmware
  bug (Richard Cheng, Sashiko, Alison Schofield).

Release Capacity (patch 10)
---------------------------

- The release lookup no longer goes through cxlr->cxlr_dax, which a
  concurrent region teardown clears: cxl_resolve_extent() finds the
  memdev's groups on the host-wide list.  Teardown and device-initiated
  release are serialized on cxl_rwsem.region, the teardown releasing
  under the write lock and cxl_rm_pending() resolving under the read
  lock, so a release racing a teardown no longer acknowledges capacity
  the teardown is still returning, and -ENXIO means exactly "the host
  owns nothing in this range" (Richard Cheng, Sashiko, Alison
  Schofield).
- A zero-length or wrapped release record is refused and held with a
  warning instead of being acknowledged as capacity the host does not
  own; one strictly inside an owned extent used to release the whole
  group (Sashiko, Alison Schofield).
- The chain's Release Dynamic Capacity command is allocated before any
  group is torn down, so the host cannot fail the command itself once
  capacity is gone, and a command the device refuses is reported at
  error level with the number of extents stranded.  One command per
  chain is kept: per-group commands would not change the order of
  events and would cost N+1 mailbox commands (Alison Schofield).
- A release chain resolves every record it carries before any group is
  torn down, then invalidates a region's cached lines once for all of
  the chain's groups in that region, then removes the groups; before,
  each group cost a WBINVD of its own (Sashiko).
- The release functions are named for what they do:
  cxl_send_group_release() and cxl_rm_tag_group() (Alison Schofield).

Existing extents and dax driver readiness (patch 11)
----------------------------------------------------

- The scan runs from the cxl_dax_region probe, on every bind of the
  dax driver, and holds the region and DPA locks from before the list
  read until the groups are online; it recovers nothing if its decoder
  has left the region or the memdev's driver state is gone.  A decoder
  attached to another region mid-scan had its extents recovered there
  (Alison Schofield, Sashiko).
- A tag group is recovered whole or released whole.  The per-extent
  range filter recovered part of a group that straddled the decoder's
  range and left an extent that partly overlapped it accepted on the
  device and untracked (Alison Schofield, Sashiko).
- A recovered group that repeats a tag or a range the host already
  holds is dropped with an error instead of being released back: the
  Release DC would name capacity in use (Sashiko).
- Recovered groups online through the same post-response path as
  fresh ones, and one devres action registered after the dax_region
  returns the region's groups on unbind, in place of one action per
  group (Richard Cheng, Sashiko).
- Add events for a region are refused with "dax driver not ready"
  until the scan has run; extents_scanned is set while the scan still
  holds its locks, so an Add chain that waited for the scan cannot be
  refused after it finished (Sashiko).  Alison asked for this gate in
  the Add patch; it stays here because it keys off the completed scan,
  which does not exist before this patch.  Between patches 05 and 11
  an Add can online extent devices under a driverless dax_region;
  nothing consumes them in this half.
- A dynamic capacity region does not probe on a host without
  cpu_cache_has_invalidate_memregion(), except under
  CXL_REGION_INVALIDATION_TEST, and logs why: capacity that cannot be
  invalidated could never be given back.  A device release whose invalidation
  fails is held for retry; a region teardown releases regardless and
  reports the failure (after Alison Schofield's question on the
  invalidation policy).
- A failed release of recovered extents is reported at error level,
  like any other failed Release DC (Alison Schofield, Richard Cheng).

Regions and decoders (patches 02-03)
------------------------------------

- Auto region creation refuses an interleaved dynamic region in
  construct_region(), before anything is assembled, instead of at
  region probe (Alison Schofield).
- The DCD check for an attach is in cxl_region_attach(), which every
  attach goes through, instead of in store_targetN() (Sashiko).

Sysfs (patches 15-18)
---------------------

- The dynamic_ram_1 group is re-evaluated when cxl_event_config()
  disables DCD after the memdev registered, under the memdev lock the
  endpoint probe's own refresh holds, so it is hidden on a device
  whose DC event log cannot be serviced; shareable and
  read_only are absent until the partition's CDAT DSMAS entry has been
  applied, as qos_class is while it has no value, instead of reading 0
  until the endpoint probes (Sashiko).
- The extent attribute is spelled shared_extn_seq, like the struct
  field, the trace event and the documentation (Alison Schofield).
- Untagged extents are extentX.Y children of the dax_region; the
  "untagged" device and its null-UUID attribute are gone.  A tag
  group's size is a member fixed when the group is built, not a walk
  over its extents under RCU (Richard Cheng).

Trace event (patch 12)
----------------------

- The Host ID field is gone, as it is valid only for the record types
  the FM receives; the flags byte, which carries More, is traced; the
  entry and output fields are named after the record's fields (Alison
  Schofield).

cxl_test mock (patches 19-20)
-----------------------------

- The mock enables DCD for its own memdevs, and its CDAT parser marks
  the DC partition's DSMAS flags as applied, as
  cxl_memdev_apply_dsmas() does, so shareable and read_only are
  visible under cxl_test.
- New dc_lose_extent attribute: removes an accepted extent without a
  record and reports a DC event log overflow with the next one, for
  the overflow test.  A forced delete also drops the extent from the
  accepted list, as a device that took capacity back no longer lists
  it, so the host's re-read sees it gone.
- The mock refuses what a device refuses: an Add response that
  overlaps accepted capacity (Invalid Physical Address, Section
  8.2.10.9.9.3); a Release Dynamic Capacity naming an extent the host
  does not hold fails as a whole instead of being ignored; Get DC
  Extent List returns no more extents than the output payload holds
  and sets size_out (Sashiko).
- Extent bookkeeping is allocated plainly and freed when the extent
  leaves the mock and at unbind, instead of being left to devres,
  which freed it before the memdev went away (Sashiko).
- The mock checks the offer order of an Add response among the
  extents of one tag, as the host answers a chain one tag group at a
  time, and clears the offered extents only at the last part of a
  More-chained response (Sashiko).
- The mock's Get DC Config sets partitions_returned, which counts the
  partition array, before writing the array (Sashiko).

Documentation (patch 14)
------------------------

- The "Dynamic Capacity Extents" section of cxl-driver.rst states the
  rules and keeps only the user-visible names; function, lock and file
  names are gone, and so is the partition rule, which the same-region
  rule implies (Alison Schofield).
- It describes the Add response going out before the groups are
  onlined and the Release DC for a group that fails to online, the
  detach-time chain drop in place of the watchdog, the refusal of a
  chain that cannot be completed, Forced Capacity Release, the extent
  list read after a log overflow, the recovery of whole tag groups,
  what happens when a host-sent Release DC fails and how that capacity
  is recovered, and the cache invalidation policy for teardown,
  device-initiated release and the dax_region bind (Alison Schofield,
  Richard Cheng, Sashiko).
- It names the log overflow among the reasons a chain is refused, says
  that a region whose memdev was deleted drops its groups without a
  Release Dynamic Capacity command, and that a record for part of a
  held extent names the whole of it (Sashiko).
- It says the tag rule is checked before the Add response, that a
  Region Configuration Updated record does not drop a chain, that the
  invalidation is once per region for a release chain, and that a
  recovered group repeating held capacity is dropped (Sashiko).
- maturity-map.rst moves "Extent add / release event handling" to
  [1]; overall DCD support stays at [0] until the DAX half.

Not changed in v2, still open on the list
-----------------------------------------

- Alison asked on patch 04 whether other mailbox commands may run
  between the More-chained payloads of one Add DC Response or Release
  DC.  DC responses never interleave among themselves (the chain lock,
  and a teardown's Release DC chain runs under the region lock), but
  unrelated commands can.  v2 keeps that; I would like to settle the
  spec reading on the list before changing it.

Testing
=======

Build: every patch of the series builds on its own, in order, with
W=1 (bzImage and modules, then the cxl_test mock with
M=tools/testing/cxl) in a modular config with CXL, DAX and cxl_test
enabled.  No compiler warning, and no new kernel-doc warning, in the
files the series touches; checkpatch --strict leaves one CHECK in patch 05 and the
usual TRACE_EVENT layout notes in patch 12.

cxl_test: the mock enables DCD for its own memdevs (patch 20), so the
add, release and recovery paths run under cxl_test with DCD still off
for real devices.  The ndctl side is the branch ndctl-part-1 at
github.com/anisa-su993/anisa-ndctl: the libcxl and cxl command support
for DC regions and extents, and test/cxl-dcd.sh reduced to the 18
tests that need no DAX device: the pre-existing extents read at probe,
untagged extents in one chain staying independent, the More bit, a
tag spanning two regions, a tag reused in a second Add, a re-offered
or overlapping extent and a duplicate inside one chain dropping their
group, a misaligned extent, a shareable group with a sequence gap, a
zero-length Release record, release as a More-chain, two regions on
one partition, group all-or-nothing for plain and shareable groups, an
Add refused before the dax driver binds and accepted after it, the
extents returned when the driver unbinds, a region destroyed with
extents still in it, and the trace event.  All 18 pass on this series.
Recovered extents that cross a decoder are not covered yet; the mock
places its pre-existing extents inside the first half of the
partition.  The forced-release and log-overflow recovery tests stay
with the DAX half, which recovers where this half panics.

Git info
========

Based on v7.4-rc1.

GitHub branches:
  this series:
    https://github.com/anisa-su993/anisa-linux-kernel/tree/dcd-cxl-v2
  DAX series (posted separately, builds on this one):
    https://github.com/anisa-su993/anisa-linux-kernel/tree/dcd-dax-v2
  ndctl (extent tests, no DAX):
    https://github.com/anisa-su993/anisa-ndctl/tree/ndctl-part-1

v1:
https://lore.kernel.org/linux-cxl/20261104230445.66625-1-anisa.su@samsung.com/

Credits
=======

Thirteen of the twenty patches are Ira Weiny's, several of them based
on Navneet Singh's original work, and John Groves co-developed the
add, alignment, partition, tag-group and release patches.  Thanks to
Jonathan Cameron, Alison Schofield and Richard Cheng for the v1 review,
to the Sashiko review bot, whose findings are credited in the per-patch
changelogs, and to Wonjae Lee, Junhee Park and Heesoo Kim for testing.

Anisa Su (7):
  cxl/port: Add dynamic capacity options to endpoint decoder mode
  cxl/mem: Enforce tag-group semantics
  cxl/extent: Enforce cross-region tag uniqueness
  cxl/mem: Read the extent list when the DC event log overflows
  Documentation/cxl: Document DCD extent handling
  cxl/region/extent: Expose tag group uuid and size in sysfs
  cxl/region: Add create_dynamic_ram*_region to root decoders

Ira Weiny (13):
  cxl/core: Return endpoint decoder information from region search
  cxl/region: Add dynamic DAX region support
  cxl/mem: Introduce DC event handlers
  cxl/extent: Handle DC Add Capacity events
  cxl/mem: Drop misaligned DCD extent groups
  cxl/extent: Validate DC extents against their partition
  cxl/extent: Handle DC Release Capacity events
  cxl/region: Read existing extents on cxl_dax region probe
  cxl/mem: Trace Dynamic capacity Event Record
  cxl/mem: Expose dynamic ram 1 partition in sysfs
  cxl/region/extent: Expose dc_extent information in sysfs
  tools/testing/cxl: Make event logs dynamic
  tools/testing/cxl: Add DC Regions to mock mem data

 Documentation/ABI/testing/sysfs-bus-cxl         |  157 ++-
 .../driver-api/cxl/linux/cxl-driver.rst         |  165 +++
 Documentation/driver-api/cxl/maturity-map.rst   |    2 +-
 drivers/cxl/core/Makefile                       |    2 +-
 drivers/cxl/core/cdat.c                         |    5 +
 drivers/cxl/core/core.h                         |   81 +-
 drivers/cxl/core/extent.c                       |  783 +++++++++++
 drivers/cxl/core/hdm.c                          |   21 +-
 drivers/cxl/core/mbox.c                         |  990 +++++++++++++-
 drivers/cxl/core/memdev.c                       |  107 +-
 drivers/cxl/core/port.c                         |   66 +-
 drivers/cxl/core/region.c                       |  119 +-
 drivers/cxl/core/region_dax.c                   |   81 +-
 drivers/cxl/core/trace.h                        |   78 +-
 drivers/cxl/cxl.h                               |  118 ++
 drivers/cxl/cxlmem.h                            |   79 ++
 drivers/cxl/mem.c                               |   10 +
 drivers/cxl/pci.c                               |   27 +-
 drivers/dax/bus.c                               |   23 +
 drivers/dax/bus.h                               |    1 +
 drivers/dax/cxl.c                               |   51 +-
 include/cxl/cxl.h                               |    2 +
 include/cxl/event.h                             |   37 +
 tools/testing/cxl/Kbuild                        |    5 +-
 tools/testing/cxl/test/cxl.c                    |   15 +
 tools/testing/cxl/test/mem.c                    | 1217 ++++++++++++++++--
 tools/testing/cxl/test/mock.h                   |    9 +
 27 files changed, 4074 insertions(+), 177 deletions(-)


base-commit: 6628e7d4c6b25c8d18f1345e3a20d21829aae7e4
```

Verification notes
==================

Branch facts
- 20 commits 6628e7d4c6..dcd-cxl-v2, tip 9fb4694705 = tag cxl-half-r13:
  `git log --reverse --format='%h %s' 6628e7d4c6..dcd-cxl-v2`.
- Authors: `git log --format='%an' ... | sort | uniq -c` gives 7 Anisa Su,
  13 Ira Weiny; shortlog block is `git shortlog --no-merges` verbatim.
- Diffstat: `git diff --stat=75 6628e7d4c6 dcd-cxl-v2` (width 75 so
  every line fits; the default width puts the mem.c line at 79).
- base-commit: `git rev-parse 6628e7d4c6` =
  6628e7d4c6b25c8d18f1345e3a20d21829aae7e4.
- Co-developed-by: John Groves on 4e3cd7a806 (05), f67924af0c (06),
  e05a900a05 (07), eeb15f518d (08), 7157ba6ca5 (10). "Based on an original
  patch by Navneet Singh" on 03, 04, 05, 10, 11, 12, 16. Tested-by Wonjae
  Lee, Junhee Park, Heesoo Kim on most commits.
- Alison's Reviewed-by on patch 06 (f67924af0c) is present; its Changes
  item 1 is the alignment move (fixes-squashed.md 8.2 says the R-b
  predates it).

Blurb
- "today the kernel enumerates a DC partition ... then turns DCD off":
  base 6628e7d4c6 drivers/cxl/core/mbox.c:829-833 (`dcd_supported =
  false`, "Disabled until event handling implemented"), cxl_get_dc_config()
  at mbox.c:1450; maturity-map.rst at base: "[1] DC partition enumeration /
  configuration (Get DC Config, CDAT DSMAS, event interrupts)", "[0] Extent
  add / release event handling".
- DCD wording follows dcd-cxl-v2 Documentation/driver-api/cxl/linux/
  cxl-driver.rst:657-667 ("Dynamic Capacity Extents" intro) and the
  commit message of 7925a5530d (04).

Split
- Mock enables DCD for its own memdevs: dcd-cxl-v2
  tools/testing/cxl/test/mem.c:2408-2414 (`mds->dcd_supported = true`
  with the cxl_walk_cel() comment); the DAX half's enable commit 5fea37ad67
  removes exactly those six lines.
- cxl_walk_cel() keeps DCD off: dcd-cxl-v2 drivers/cxl/core/mbox.c:832-835.
- "moved from the DAX half": open-items.md B.9, fixes-squashed.md 11,
  README.md headline 5; Anisa's draft in replies/alison-schofield.md
  (A93 testing paragraph) is the source of the "Nothing in them is dax"
  wording.
- DAX half contents: `git log --reverse --format='%h %s'
  dcd-cxl-v2..dcd-v2-squashed` (5c2c7e53e7 .. b448b86a53; the .github
  runner b448b86a53 is CI glue to drop before posting, open-items.md B.12).
- Forced release in the DAX half: dcd-v2-squashed drivers/cxl/core/
  mbox.c:1839-1846 (forced chain runs __cxl_dc_resync()), 2588-2630
  (gives up unlisted groups, returns still-listed members with Release
  DC, panics if cxl_flush_rm_tag_group() fails); fixes-squashed.md 8.4;
  replies/jonathan-cameron.md item 1.

Sysfs section
- Paths: dcd-cxl-v2 Documentation/ABI/testing/sysfs-bus-cxl What: lines
  92, 102, 119-120 (dynamic_ram_1), 388-402 (decoder mode selectors),
  470-473 (create_dynamic_ram*_region), 590-599 (regionZ/mode), 709-756
  (extentX.Y offset/length/shared_extn_seq, tag_groupX.Y uuid/size).
- shareable/read_only "once DSMAS applied, when the endpoint port probes":
  ABI lines 119-128; drivers/cxl/core/memdev.c:596-617
  (cxl_dynamic_ram_1_visible, dsmas_applied).
- -EINVAL vs -ENXIO: drivers/cxl/core/port.c:274-281 (unknown selector
  -EINVAL; DCD disabled -ENXIO), drivers/cxl/core/hdm.c:651-658
  (no matching partition -EINVAL; no capacity -ENXIO);
  matrix-verdicts.md P02 "Cover" note (A95).
- Interleave refused: drivers/cxl/core/region.c:498-501
  (set_interleave_ways) and 3873-3877 (construct_region).
- Property selectors kept (not dynamic_ram_{1-8}): port.c:213-215.

Changes since v1 (each item -> commit Changes trailer unless noted)
- Forced release panics: 7925a5530d item 3; code mbox.c:1819-1820.
  DAX half behaviour: see "Split" above; open-items.md C.
- Overflow re-read, new patch: 630d9ba79e items 1-2; code
  mbox.c:2541-2570 (cxl_dc_resync, chain abort first, panic on unlisted
  group), 1895-1896 (called after the log is drained).
- Sysfs/mock move: 9fb4694705 item 2; open-items.md B.9.
- Watchdog dropped: 7925a5530d item 1, 7157ba6ca5 item 2, a0237671f3
  item 3 (chain mutex introduced in 11), 708f2cf930 item 4; no residue:
  `git grep -i 'watchdog|timeout_work'` on dcd-cxl-v2 drivers/cxl,
  drivers/dax, docs, tools/testing/cxl is empty; matrix-verdicts.md P05.
  "FM API add/release are single commands": Anisa's 21 Nov reply quoted in
  replies/jonathan-cameron.md (J12).
- shareable spelling: 13d402d0a8 item 1; `git grep -i sharable dcd-cxl-v2`
  hits only unrelated arch/ and fwctl files; selectors port.c:213-215.
- Chain refused at closing record: 7925a5530d item 2; mbox.c:1762-1779.
- devres action last in cxl_mem_probe(): 7925a5530d item 4;
  drivers/cxl/mem.c:188-196.
- DC log drained last: 7925a5530d item 5; mbox.c:1922-1924.
- Three-step add, failed online -> Release DC: 4e3cd7a806 item 1;
  mbox.c:1528-1594 (cxl_add_pending), 1498-1503 (cxl_online_group).
- Host-wide list, ida, synchronous teardown: 4e3cd7a806 items 3, 8.
- Teardown from cxlr_dax_unregister(): 4e3cd7a806 item 9;
  region_dax.c:106-116.
- In-chain duplicate/overlap: 4e3cd7a806 item 15; extent.c:347-404
  (tag_group_classify_extent / cxlr_dax_classify_extent);
  fixes-squashed.md 2.
- Same-region rule: 4e3cd7a806 item 7.
- Untagged device gone: 4e3cd7a806 item 5, 2e9d532f28 item 1,
  2bd9d6f96a item 1.
- Zero-length/wrapped add refused, sort moved, cxl_ prefixes:
  4e3cd7a806 items 11, 12, 13; eeb15f518d item 3.
- Empty Add response under region lock: 4e3cd7a806 item 14;
  mbox.c:1346-1350.
- Failed Release DC reported at error level, no retry: 4e3cd7a806
  item 16, a0237671f3 item 6, 708f2cf930 item 10; open-items.md A.2;
  replies/richard-cheng.md.
- -ENOMEM fallback, cxlmd->endpoint under device lock: 4e3cd7a806
  items 4, 6.
- HPA alignment in cxl_validate_extent(): f67924af0c item 1;
  extent.c:290-301; fixes-squashed.md 8.2.
- Partition from the decoder: e05a900a05 item 1.
- Dense 0..n-1, helpers gone: eeb15f518d items 1-2; extent.c:320-327.
- Cross-region uniqueness in register_tag_group(): dd90136d8b items 1-2;
  extent.c:90-101; open-items.md C ("A repeated tag is now accepted ...
  and released").
- Release lookup via host-wide list, cxl_rwsem.region, -ENXIO meaning:
  7157ba6ca5 item 1; extent.c:556-596 (cxl_resolve_extent),
  mbox.c:1684-1685 (cxl_rm_pending read lock), region_dax.c:102
  (teardown write lock); replies/richard-cheng.md (R2).
- Zero-length release held: 7157ba6ca5 item 4; extent.c:575-577;
  fixes-squashed.md 3.
- Release DC allocated before teardown, refused command reported, one
  command per chain: 7157ba6ca5 item 5; mbox.c:1687-1693, 1728-1733;
  fixes-squashed.md 9 (A66).
- Release function renames: 7157ba6ca5 item 3.
- Scan from dax region probe, locks held, decoder left region:
  a0237671f3 body and item 4; region_dax.c:124-144; dax/cxl.c diff
  (cxl_region_add_existing_extents called from cxl_dax_region_probe).
- Group recovered whole: a0237671f3 item 5.
- Same post-response path, one devres action: a0237671f3 items 1-2;
  dax/cxl.c diff (devm_add_action_or_reset cxl_dax_region_release_extents).
- "dax driver not ready" gate, extents_scanned set under locks:
  a0237671f3 item 8; extent.c:279-281, mbox.c:2502. Gate placement
  (Alison asked for it in the Add patch): open-items.md B.4,
  matrix-verdicts.md A38.
- No probe without cpu_cache_has_invalidate_memregion(): a0237671f3
  item 7; region_dax.c:134-137; held device release vs teardown
  regardless: 7157ba6ca5 body, 4e3cd7a806 body, cxl-driver.rst release
  section; open-items.md B.7.
- Interleave refused in construct_region(): 7bfa912141 item 1;
  region.c:3873-3877.
- DCD check in cxl_region_attach(): 7bfa912141 item 2; region.c:2091-2097.
- dynamic_ram_1 visibility: 671a7b3ce8 items 1-2; memdev.c:596-617;
  fixes-squashed.md 8.6.
- shared_extn_seq name: 2e9d532f28 item 3; ABI line 735, extent.c:29-39;
  `git grep shared_extent_seq dcd-cxl-v2` is empty.
- Tag group size fixed: 2bd9d6f96a item 2.
- Trace: 8a343ada33 items 1-3; trace.h:1130-1185 (no host_id, flags
  field, record field names).
- Mock: 9fb4694705 items 1-6 (dc_lose_extent, DCD enable, CDAT parser,
  plain alloc, extent list bounded / Release DC fails whole, forced
  delete drops from list); the overlap refusal in the Add response is
  code (mem.c:750-759, dc_accept_extent) and fixes-squashed.md 4, not a
  Changes item ("Commit message unchanged" there).  Release DC refusal:
  mem.c:2116-2121.  Knobs: mem.c:2907-2911.
- Documentation: 708f2cf930 items 1-11; cxl-driver.rst:657-820;
  maturity-map.rst diff.
- Open item A15: open-items.md B.5, matrix-verdicts.md A15 ("CLOSED FOR
  v2 ... kept as is, spec reading to be settled on the list for v3").

Testing
- Per-commit W=1 builds, cxl_test mock, checkpatch, kernel-doc:
  build-and-tests.md section 1 (r13 table, rows 1-20; "0" W=1 warnings
  throughout; checkpatch 0/0/1 on patch 05, 0/1/3 on patch 12, cosmetic).
  Config: "distro-style =m config ... CXL, DAX, cxl_test, DCD all
  enabled".  A CONFIG_CXL_REGION=n build is recorded since r21h
  (build-and-tests.md r21h: positions 10, 20, 29 build; it did not before
  the stub), so the letter may claim builds with =y and =n.
- ndctl-part-1, 18 tests, PASS on cxl-half-r13: tests-added.md section
  "ndctl, extent-only branch ndctl-part-1" (test list), build-and-tests.md
  section 2 row "cxl-half-r13 ... 18 tests ... PASS, CXL_DCD_EXIT=0",
  fixes-squashed.md 11.  Prose list reuses Anisa's draft in
  replies/alison-schofield.md (A93 testing paragraph).  "pushed to
  github.com/anisa-su993/anisa-ndctl": open-items.md B.9.
- No QEMU or hardware run is claimed: build-and-tests.md section 3 QEMU
  runs predate the r13 reorder and ran the full 30-commit stack (README
  caveats); no v2 hardware run is recorded anywhere in the reports.

Links
- this series URL: README.md "Since 11 Dec, origin's dcd-cxl-v2 is the
  CXL half of r13".
- v1 lore link: given in the task; message id matches the v1 mail header
  in the lore download (00.txt).
- The lore URL line is 78 characters; every other letter line is at most
  75.  A URL cannot be wrapped.

Items to check
==============

1. [check] in the letter: the DAX half's branch name/URL.  dcd-v2-squashed
   (tag squashed-r13, tip b448b86a53) is a local branch; origin/dcd-dax-v2
   is the old, untouched 16-commit branch (README.md).  Replace with the
   branch the DAX half will actually be posted from.
2. Hardware: v1 reported a run on a 128 GiB shareable DCD driven over
   MCTP.  No v2 hardware run is in build-and-tests.md, so none is claimed;
   add a paragraph if one is done before posting.
3. CONFIG_CXL_REGION=n: v1 claimed builds with =y and =n; v2 builds with
   both since r21h (the =n build broke from position 10 until the core.h
   stub), so the claim can go back in.
4. Alison's Reviewed-by on patch 06 (alignment change came after it): the
   letter asks whether it stands; drop the tag if she says so.
5. Changes trailers: 17 of the 20 commits carry one, not 18 as the brief
   said.  Without one: 11cf855c0b (01, unchanged helper), 8dd485b45b (18,
   create_dynamic_ram*_region) and 3935f50cbe (19, Make event logs
   dynamic).  If 18 or 19 changed since the v1-era DAX branch, they need
   a trailer; fixes-squashed.md 8.8 says 19 "is again as fetched".
   r20 (Anisa, 14 Dec): patches 15-20 were never on the list, so they
   carry no Changes section; 14 of the 20 commits (01 and 15-20 without)
   have one now.
6. fixes-squashed.md 11 says the mock's DCD-enable hunk is "Changes item
   7" of 9fb4694705; the commit has six items and the enable is item 2.
   Stale numbering in the report only; the code and the letter agree.
7. The mock's refusal of an Add response that overlaps accepted capacity
   is in the code (mem.c:750-759) but not in the mock commit's Changes
   trailer (fixes-squashed.md 4: "Commit message unchanged").  The letter
   lists it; consider adding a Changes item to 9fb4694705.
8. The lore v1 URL line is 78 characters (URL, not wrappable).
9. The letter addresses Alison in the second person once (patch 06
   Reviewed-by) and names "Sashiko" as the review bot; adjust if a
   different form is preferred on the list.

Resolved 11 Dec (after the draft): the DAX-half URL is right now that origin's dcd-dax-v2 is the
10 DAX commits on top of dcd-cxl-v2; Alison's Reviewed-by on patch 06 is dropped and the letter
says so; the mock's overlap refusal is Changes item 3 of patch 20.

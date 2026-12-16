# Fixes squashed into the series on branch claude/sleepy-maxwell-3t8av6

The branch is dcd-dax-v2 (30 commits on 6628e7d4c6, Linux 7.4-rc1) rebuilt with these changes
folded into the commits they belong to.  No fixup commits were left on top.  Every commit keeps
its author, date and sign-off chain; only the commits named below differ from the fetched
branches, and `git diff dcd-dax-v2 claude/sleepy-maxwell-3t8av6` (minus this directory) is the
sum of the hunks described here.  Files touched (17, tag squashed-r12 of 10 Dec):
Documentation/ABI/testing/{debugfs-driver-habanalabs,sysfs-bus-cxl},
Documentation/driver-api/cxl/linux/{cxl-driver,dax-driver}.rst, drivers/cxl/{mem,pci}.c,
drivers/cxl/core/{cdat.c,core.h,extent.c,mbox.c,memdev.c}, drivers/dax/{bus,cxl,fsdev}.c,
include/cxl/cxl.h, tools/testing/cxl/test/{cxl,mem}.c.  Since r12 the committer identity of
all 30 commits is the author's own (Anisa Su, Samsung address), not the session's default.

## 1. P01 "cxl/core: Return endpoint decoder information from region search"

Dropped the two-line edit of Documentation/ABI/testing/debugfs-driver-habanalabs
(osharabi@habana.ai -> oshareabi@habana.ai).  It was collateral from the tree-wide
s/sharab/shareab/ rename for the "shareable" spelling (J1/A99) and rewrote a real person's
address.  Commit message unchanged.  The sashiko sweep flagged the same hunk.

## 2. P06 "cxl/extent: Handle DC Add Capacity events"  (S7 / A30 / A32; sashiko sweep Medium)

As fetched, `cxlr_dax_classify_extent()` compared a new extent only against the region's
online groups (`cxl_dc_groups`).  Groups are onlined after the Add response, so two extents of
one More-chain that repeated or overlapped each other were both reported in the Add Dynamic
Capacity Response.  A device refuses such a response (Invalid Physical Address, CXL r4.0
8.2.10.9.9.3) and `cxl_add_pending()` then discarded every group of the chain, valid ones
included; with a lenient device both copies would have been onlined over one HPA range.

Change (drivers/cxl/core/extent.c):
- new `tag_group_classify_extent(group, range)`: the per-group containment/overlap walk;
- `cxlr_dax_classify_extent(mds, cxlr_dax, range)` applies it to the group under
  construction (`mds->dc_chain.group`), then to the groups built earlier in the chain
  (`mds->dc_chain.tag_groups`, same region), then to the online groups of the region;
- the overlap case returns -ENXIO silently, as in v2 (r5-r10 logged it like the duplicate
  case; dropped in r11 as hardening nobody reported, see section 10).

Commit message: "Changes" item 15 added.  P12 ("Read existing extents when the dax region
probes") gains `lockdep_assert_held(&chain->lock)` in the classifier and the matching comment,
since that lock is introduced there; the scan path (existing extents) is covered by the same
check, which also answers the sweep's "recovered extents not checked against groups built in
the same pass".

Test: ndctl test_reject_chain_duplicate (see tests-added.md).  On the fetched branch it fails
at the first assertion ("kernel did not log 'already accepted; dropping group'": the group
was dropped only because the mock refused the response); on the delivered branch both the
same-tag and the two-tag shape pass and the kernel logs the duplicate itself (the overlap is
refused silently and the test asserts the extent count and that the tag cannot be claimed):
```
cxl decoder11.0: Extent [range 0x81000000-0x81ffffff] already accepted; dropping group
```

## 3. P11 "cxl/extent: Handle DC Release Capacity events"  (S11 / A60; sashiko sweep Medium)

`cxl_resolve_extent()` built `[start, start + len - 1]` unchecked.  A zero-length record at an
owned extent's start failed `range_overlaps()` and was acknowledged back to the device as
untracked (harmless but wrong); one strictly inside an owned extent passed both
`range_overlaps()` and `range_contains()` and released the whole group.  Confirmed with the
mock: `test_zero_length_release` loses the group on the fetched branch.

Change: after building the range, `if (dpa_range.end < dpa_range.start) return -EINVAL;` with
the kernel-doc Return: text updated.  `cxl_rm_pending()` then holds the record with
"DC release ... names no owned extent; holding for retry".  Commit message: "Changes" item 4
added.

## 4. Mock "tools/testing/cxl: Add DC Regions to mock mem data"  (test fidelity for 2.)

`dc_accept_extent()` now refuses an Add DC Response entry that overlaps an extent already
accepted (by an earlier response or earlier in the same response), as a device does per
8.2.10.9.9.3 and as QEMU's DCD model does.  Before this the mock accepted the double report and
only the dax layer caught the overlap at online time, so the host-side bug in 2. was invisible
to cxl-dcd.sh.  Commit message unchanged.

## 5. P15 / P16 / P17: kernel-doc that `make W=1` warns about  (sashiko sweep D2, D9, D10)

`make W=1` runs `kernel-doc -none` on every compiled file.  `dax_region_add_resources()` (P15
"cxl + dax: Surface dax_resources on DCD Add Capacity events") and `dax_region_rm_resources()`
(P16 "... Release dax_resources ...") had a kernel-doc block with no parameter descriptions, so
every build of drivers/dax/bus.c from P15 onward printed seven `Warning: ... function parameter
'...' not described` lines.  7.4-rc1's bus.c has zero kernel-doc warnings.  The first per-commit
report missed them because its warning grep looked for the compiler's lower-case "warning:".
Added @dax_region/@specs/@n/@tag and @dax_region/@devs/@n plus a Return: section to each, and
in P17 ("dax/bus: Factor out dev dax resize logic") turned "Return the amount..." into
"Return: ..." so kernel-doc records it.  Comment-only; P15 and P16 get a "Changes" item.

## 6. P20 "dax/bus: Tag-aware uuid claim and show on DC dax devices"  (sashiko sweep D12)

`uuid_claim_tagged()` adds one range per extent of the tag group with `__dev_dax_resize()`.
The dax device is registered when uuid is written, so `alloc_dev_dax_range()` also registers a
mappingN device for each range.  The rollback on a mid-group failure (alignment, -ENOSPC,
allocation) only called `trim_dev_dax_range()`, leaving those mapping devices registered with
range_ids into `ranges[]` entries that no longer exist: reading `mappingN/start` or the
unbind-time `unregister_dax_mapping()` then index a freed or reallocated array.  The rollback
now releases each range's mapping with `devm_release_action(..., unregister_dax_mapping, ...)`
before trimming, exactly as `dev_dax_shrink()` does.  "Changes" item 2 added.  No regression
test: the failure needs an allocation failure mid-claim (DC devices have a fixed 2M align and
the CXL layer already drops misaligned groups), and the whole ndctl suite still passes.

## 7. P06 / P12 / P14 / P15: a failed host-sent Release DC is reported at error level  (Richard Cheng, retry question)

Richard asked on patch 06 whether the Release DC that follows a failed online should be
retried.  Decision (Anisa, 9 Dec): no retry, but the failure must be visible.  Before this
change both sites that send that command, `cxl_online_group()` and `cxl_send_group_release()`
(region teardown), reported a failure at dev_dbg, and `cxl_release_recovered()` at dev_warn
without the range.

Change, all in drivers/cxl/core/mbox.c:

- P06 `cxl_send_group_release()` and `cxl_online_group()`: the dev_dbg becomes one dev_err per
  failed command, "Tag %pUb: failed to release (%d); capacity stays assigned to the host".
- P12 `cxl_release_recovered()`: its dev_warn becomes the same line ("failed to release
  recovered extents").
- P15 (DAX half, which restructures `cxl_online_group()` with a `release:` label) carries the
  same dev_err at the label; the cherry-pick conflict is resolved by `squash-p15b.py`.
- r5-r10 had a 30-line `cxl_report_release_failed()` helper printing one line per extent with
  its range and tag; r11 replaced it with the one-liners (section 10).  The stranded ranges
  are the group's members, visible in the device's extent list against the host's sysfs.  The
  recovery policy (no retry; the FM's next release of the range is acknowledged as untracked
  and the next dax_region bind reads the capacity back from the extent list) is stated in
  cxl-driver.rst, not in a code comment.
- P14 cxl-driver.rst: a paragraph after the tag-uniqueness rule says the host does not retry,
  what is logged, and the two ways the capacity is recovered; one sentence in the teardown
  paragraph points at it.

Changelog items added: P06 item 16, P12 item 9, P14 item 10.  Branch tag squashed-r4
(635fd69ffb); `git diff squashed-r3 squashed-r4` is mbox.c (+54/-10 lines) and the rst (+14/-1).

## 8. r5 (9 Dec): open items 13-18, 20, 21 and D15 from the fresh sashiko sweep

Applied on Anisa's "Apply D 13-18, fix 20 and 21" and "D15: add the fix".  Every change is
squashed into the commit it belongs to and gets a numbered "Changes" item there (a "Changes"
section is added to P07, the sysfs commit and the first mock commit, which had none).  Branch
tag squashed-r9 = r5 (the code) plus the documentation sentence of 8.10 (r6), the
`kzalloc_obj()` spelling of 8.11 (r7), D16 of 8.6 (r8; 12 added lines in cxl.h, cdat.c,
memdev.c and the ABI doc) and the cxl_test mock's side of D16 (r9; 8.9).  Tag squashed-r10
adds section 9 (A66, 10 Dec).  The per-commit build loop and the ndctl suite were run on r10
itself (build-and-tests.md).

### 8.1 P04 "cxl/mem: Introduce DC event handlers"  (items 14, 15; sweep CXL #6, #5)

- drivers/cxl/mem.c: the `devm_add_action_or_reset(dev, cxl_drop_dc_chain, mds)` block moves
  from right after the debugfs setup to just before `cxl_mem_active_inc()`, after
  `devm_cxl_enumerate_ports()`, `cxl_mem_find_port()` and the endpoint checks that return
  -ENXIO while the port topology is still coming up.  A probe that fails there is retried by
  the port rescan; with the action registered early, each failed probe ran
  `cxl_dc_chain_abort()` on a chain that was still being delivered, refusing it with an
  empty Add response and leaving its tail to start a new chain.
- drivers/cxl/core/mbox.c `cxl_mem_get_event_records()`: the DCD log is read after the Fatal,
  Failure, Warning and Informational logs.  A DC record's extents take work (mailbox round
  trips, device creation); a fatal record must not wait for it.

### 8.2 P07 "cxl/mem: Drop misaligned DCD extent groups"  (item 16; sweep CXL #13)

`cxl_validate_extent()` (extent.c), which already holds the endpoint decoder, requires that
the HPA the extent maps to (`cxled->cxld.hpa_range.start + (dpa - cxled->dpa_res->start)`,
linear because a DC region is 1-way interleaved) and the extent's length are PMD_SIZE-aligned,
the alignment the dax region is created with.  v2 judged the DPA in a gate of its own in
mbox.c (`cxl_extent_dcd_aligned()`, called from `cxl_validate_group()`); the decoder's HPA/DPA
offset is a whole number of PMD pages on x86 but not necessarily on an arm64 64K kernel
(PMD_SIZE 512M, DC partition at an odd multiple of 256M), where the DPA check refused mappable
extents and passed unmappable ones.  r5 fixed that inside the gate with a second
`cxl_dpa_to_region()` walk; r11 moved the check into the validator and deleted the gate, so
P07 touches extent.c only (+18 lines instead of +45).  The warning says "HPA %#llx or length
not %#llx-aligned".  Changelog body reworded, Changes item 1 added.  Alison's Reviewed-by on
P07 predates the change; the reply asks whether it stands.

### 8.3 P13 "cxl/mem: Read the extent list when the DC event log overflows"  (item 13a; CXL #24)

`cxl_dc_resync()` calls `cxl_dc_chain_abort()` when a chain is open (pending records or the
discard flag) before taking the region lock and reading the list: the lost records may have
been the rest of that chain, and without this the next unrelated record joined it.  Changes
item 2.

### 8.4 P16 "cxl + dax: Release dax_resources on DCD Release Capacity events"  (items 13b, 17; DAX D4-D7, list A64/A66)

Decision: a Forced Capacity Release is not handled through `cxl_rm_pending()` at all.  The
device has already taken the capacity back and wants none of it returned, so the records say
only that the host's view is stale.  `handle_dcd_chain_event()` drops a forced chain's records
and runs the resync that the log overflow already used:

- `__cxl_dc_resync()` (new; `cxl_dc_resync()` is now the overflow wrapper that aborts an open
  chain and calls it) reads the extent list and, for every group with a member the device no
  longer lists: stages the members the device *still* lists (`stage_listed_members()`, new),
  removes the group with `cxl_flush_rm_tag_group(group, true)` and panics if that fails,
  then returns the staged members with one Release DC (the host releases a group whole; that
  is host policy, and since r11 the comment no longer cites 9.13.3 for it) and reports a
  failed send with one dev_err.  It goes on to
  the next group instead of stopping at the first error (D6), and the still-listed siblings
  are no longer stranded on the device (D7).
- `cxl_flush_rm_tag_group(group, bool forced)`: a failed cache invalidation is still a reason
  to hold a cooperative release, but a forced one reports it (dev_err on the dax region) and
  proceeds; the capacity is gone from the device either way.  Prototype and the !CONFIG stub in
  core.h updated, kernel-doc updated.
- `cxl_dax_group_rm()` allocates the `devs[]` array it hands to `dax_region_rm_resources()`
  per call, as in v2.  (r5-r10 preallocated it in `cxl_online_tag_group()` so that -EBUSY was
  the DAX layer's only possible refusal; dropped in r11, section 10: the forced path panics
  on any failure, -ENOMEM included, so D4 is covered either way.)  Since r12 the changelog
  and both rst files say exactly that: the host panics when a group cannot be removed, which
  the DAX layer refuses only for capacity in use.  The `DCD_FORCED_CAPACITY_RELEASE` label in
  `cxl_dax_region_notify()` goes: the DAX layer never sees that event.
- `cxl_rm_pending()` loses its `forced` flag and the panic branch; `cxl_queue_group_release()`
  passes `forced = false`.
- cxl-driver.rst: the forced-release and overflow paragraphs are rewritten accordingly.
- Changelog: the forced-release paragraph and Changes item 1 rewritten, items 3 and 4 added.

Not changed: A66 (a release chain tears its groups down before the single Release DC that can
fail) stays as it is in P11; see open-items.md item 6.

### 8.5 P21 "dax: Refuse writable opens of read-only dynamic capacity"  (item 18; DAX D14)

`fsdev_open()` refuses `FMODE_WRITE` opens of a device on an `IORESOURCE_DAX_READONLY` region
with -EROFS, exactly like `dax_open()` does in the same patch.  Refusing the probe instead
would have killed the read-only famfs client case, which is what shareable + read-only capacity
exists for.  An in-kernel filesystem that writes through the dax_device itself is out of the
open check's reach; the changelog says it has to mount read-only capacity read-only, which the
region's read_only attribute tells it.  Changes item 1.

D14 as written is about writes "through a filesystem"; traced in r11.  In-tree, the only
consumer of an fsdev dax_device is FUSE's backing-device open (fs/fuse/backing.c, the S_IFCHR
case calls `fsdev_dax_from_file(file)`), which takes a file descriptor the userspace server
opened on /dev/daxX.Y, and that open is `fsdev_fops.open`, i.e. `fsdev_open()`.  A famfs
server that opens the device for writing is refused with -EROFS, so a read-write mount gets no
backing dax device.  What the check cannot reach: a server that opens O_RDONLY obtains the
dax_device, and FUSE's DAX path never looks at the backing file's f_mode, so a write through
that mapping would still reach read-only capacity.  That is the dax_device interface itself,
which is what the changelog's "out of its reach" sentence states.

### 8.6 "cxl/mem: Expose dynamic ram 1 partition in sysfs"  (D15, Anisa's "add the fix")

`cxl_pci_probe()` remembers `cxl_dcd_supported(mds)` before `cxl_event_config()` and calls
`cxl_memdev_update_perf(cxlmd)` when it is no longer set afterwards.  The memdev, with its
`dynamic_ram_1` group, is created by `devm_cxl_add_classdev()` before `cxl_event_config()`
runs, and that function disables DCD in four places (no interrupts, short interrupt policy
payload, policy write failure, no vector for the DCD log) without re-evaluating the group's
visibility.  Changes section added with item 1.

D16 (applied 9 Dec on Anisa's go-ahead, r8; Changes item 2): `struct cxl_dpa_partition` gains
`bool dsmas_applied`, set in `cxl_memdev_apply_dsmas()` where the DYNAMIC_RAM partition takes
its flags from the DSMAS entry; `cxl_dynamic_ram_1_visible()` hides `shareable` and
`read_only` while it is false, the same contract `qos_class` has while it is
CXL_QOS_CLASS_INVALID; the flags-only exit of `cxl_endpoint_parse_cdat()` (perf calculation
failed) now calls `cxl_memdev_update_perf()` so the files appear on that path too; the ABI
text says they are present once the CDAT has been read, when the endpoint port probes.  The
two files used to exist from memdev registration and read 0/0 ("non-shareable, writable")
until the endpoint probe.  qos_class's INVALID state was not reused as the signal: it also
stays INVALID when the QTG DSM answers for no entry, when the perf calculation fails (the
flags-only path) and when `cxl_qos_class_verify()` finds no matching root decoder, all cases
where the flags are known and would be hidden for good.

The cxl_test mock replaces `cxl_endpoint_parse_cdat()` with its own parser, which stamps
`shareable` on one memdev directly and never runs `cxl_memdev_apply_dsmas()`, so on the r8
branch the two files stayed hidden under cxl_test and libcxl, which reads `shareable` to pick
the decoder-mode selector, treated the shareable memdev as non-shareable: the full ndctl suite
failed at test_shared_extent_inject ("set_mode failed: Invalid argument").  The mock now marks
every DC partition's flags as applied (8.9, r9).

### 8.7 P26 "Documentation/cxl: Document DC-backed DAX regions"  (item 20; DAX D17-D21)

dax-driver.rst: the tag group holds the UUID and its members in an xarray and is the parent
of a tagged group's extent devices (no "manual refcount on the surviving siblings"); the DAX
bridge adds a group with one all-or-none `dax_region_add_resources()` call (not
`dax_region_add_resource()` per member); the release paragraph now says the DAX bridge is
asked first and `cxl_rm_tag_group()` runs only when the removal committed, that a claimed
member keeps the whole group (no "DAX device left with no backing capacity"), and that a
region teardown does not ask; a new paragraph covers a forced release and the overflow resync
(-EBUSY panics the host); the uuid attribute on non-DC devices fails at open with EACCES
rather than returning -EOPNOTSUPP.  Changes items 2 and 3.

### 8.8 Mock "tools/testing/cxl: Make event logs dynamic"  (item 21; D23, D25)

r5-r10: `mes_del_event()` refused a handle of 0 or beyond the ring and `mock_clear_event()`
checked `size_in` and the handle count.  Dropped in r11 on Anisa's call (section 10): input
checks guard against the kernel under test being wrong, which is what the mock is for.  The
commit is again as fetched.

### 8.9 Mock "tools/testing/cxl: Add DC Regions to mock mem data"  (item 21; D26, D30, D34, D39)

- Extent bookkeeping is `kzalloc()`'d and `kfree()`'d when an extent leaves the mock
  (rejected, deleted, released, lost, accepted-then-moved) and in `release_dc_ext()` for what
  is left at unbind; the devm variants and `release_accepted_extent()` are gone.
- `dc_accept_extent()` inserts into the accepted list first and only then erases from the
  sent list and bumps the generation.
- `mock_get_dc_extent_list()` checks `size_out`, returns no more extents than the output
  payload holds and sets `size_out` to what it returned (D34's output half; the `size_in`
  checks r5 added to the four DC handlers were dropped in r11, section 10).
- `mock_dc_release()` validates every named extent first and fails the command as a whole
  (Invalid Physical Address) if one is not accepted with that length; it used to ignore the
  result.
- A forced delete (`dc_force_del_extent`) also drops the extent from the accepted list with
  a generation bump, as a device that took capacity back no longer lists it.  That is what the
  new ndctl test_forced_release needs to see the host's re-read react.
- `mock_cxl_endpoint_parse_cdat()` (tools/testing/cxl/test/cxl.c) sets `dsmas_applied` on
  every DC partition, as the real `cxl_memdev_apply_dsmas()` does, so the D16 visibility rule
  shows `shareable`/`read_only` under cxl_test (r9).
- Changes items 2 (the mock CDAT parser, r9), 3 (allocation/freeing), 4 (extent list bounded
  by the output payload and whole-command Release failure), 5 (forced delete drops the extent
  from the list).

### 8.10 P14 "Documentation/cxl: Document DCD extent handling"  (consistency check, r6)

The paragraph added in round 4 for Richard (what happens when a host-sent Release DC fails)
said the fabric manager's next release of that range, "whether cooperative or forced, is
acknowledged because the host holds nothing there".  After 8.4 a forced release is never
answered, so the sentence now reads: the next release is acknowledged because the host holds
nothing there, the same path that cleans up after a host crash, and a forced release of it
needs no answer at all.  Found by re-reading the drafted replies and the documentation against
the r5 code; the Changes item from round 4 still describes the paragraph correctly.

### 8.11 Mock "tools/testing/cxl: Add DC Regions to mock mem data"  (checkpatch, r7)

The r5 loop's checkpatch flagged the new `kzalloc(sizeof(*extent), GFP_KERNEL)` in
`__add_extent()` ("Prefer kzalloc_obj over kzalloc with sizeof"); it is now
`kzalloc_obj(*extent)`, as drivers/cxl/core spells it.  Same code after preprocessing.

## 9. r10 (10 Dec): A66, the release chain's one Release DC  (P11, P14, P16; Anisa: "stick with a + b")

Alison (patch 11) asked whether each owned group should get a Release DC of its own, so that
a bad untracked entry can only get its own command refused.  Decision: keep one command per
chain.  Per-group commands would not change the order of events (each group is still torn
down host-side before its own command goes out, so a refused command still strands a group,
only a smaller one) and a chain naming N groups would cost N+1 mailbox commands on a path
that is serialised anyway.  The real hazard, groups gone host-side before the command that
can fail, is addressed in P11 instead:

- (a) `cxl_rm_pending()` allocates the response before the first teardown.  New
  `count_release_acks()` gives an upper bound on the entries (every untracked extent plus
  every member of each group an extent names; a group named twice counts twice, the mailbox
  payload caps the size), `dc_response_size()` turns a count into a payload size and the
  per-command capacity (at least one entry, so a buffer sized ahead can always chain), and
  `send_dc_response()` sends a list from a given buffer, More-chaining as before.
  `cxl_send_dc_response()` is now the allocating wrapper the other four callers keep using.
  A chain whose response cannot be allocated returns -ENOMEM before any group is touched:
  the device still holds the capacity as the host's and the host still uses it, so the FM
  may retry.  The one host-caused failure after a teardown (the payload allocation) is gone.
- (b) A refused command is reported at error level, "Failed to release %zu extents (%d);
  capacity stays assigned to the host" with the staged count, instead of only the generic
  "dcd event failed".  (r10 printed one line per extent with its range and tag and made every
  staged ack carry its tag for that; r11 reduced it to the one line, section 10.)
- The comment above `cxl_rm_pending()` no longer gives "a shareable tag is always returned
  whole (8.2.10.9.9.4)" as the reason for one command per chain (per-group commands keep a
  group whole too); it states the allocation order and the report instead.
- P14 cxl-driver.rst, release section: one sentence that the payload is allocated before any
  group is torn down, so once the host has let capacity go only the device refusing the
  command can still fail, and that a refused command is reported and recovered as described
  above (the Richard paragraph).
- Changes items: P11 item 5, P14 item 11.
- Not testable under cxl_test: the mock cannot be made to refuse a well-formed Release DC
  for extents it holds, and -ENOMEM on the payload is not injectable, so no new test; the
  existing 35 ndctl test functions cover the unchanged success path.

## 10. r11/r12 (10 Dec): the line-count review  (Anisa: "just B and C for now"; eight items to justify, change or drop)

loc-review.md measured the branch against dcd-dax-v2 from a maintainer's view and offered three
cuts.  Cut A (one full mailbox payload instead of `count_release_acks()`) was declined by Anisa
("the mailbox can be quite large, so I don't think it makes sense to alloc the full size up
front"); B and C were applied; the eight items she then listed were decided as below.  Net
effect r10 -> r12: 8 files, +95/-227 code plus 4 doc lines; the branch is 17 files +535/-230
against dcd-dax-v2 (kernel side without the mock +435/-189; of the added driver/include lines
248 are code, 89 comment, 32 blank).  Changes items were reworded wherever they described a
dropped piece.

B. Eleven comments of 5-9 lines trimmed to 2-3 (the reasoning lives in cxl-driver.rst): the
   classifier header (P06), `dc_response_size()`, the `cxl_rm_pending()` header and its
   pre-allocation comment (P11), the resync header (P16), the devres comment (P04), the
   alignment comment (P07), the D15 comment (sysfs commit), the mock's strict-accept and
   forced-delete comments, and the `cxl_dax_group_rm()` comment (gone with the array, below).

C. Dropped as hardening nobody reported: the `size_in` checks in the mock's four DC handlers
   (D34's input half; the output bounding of Get DC Extent List stays), the Clear Event Records
   handle/count checks (D23/D25; "Make event logs dynamic" is again as fetched), and the
   "overlaps accepted capacity; dropping group" warning in the classifier (the overlap case
   returns -ENXIO silently, as in v2; the duplicate case still logs).  ndctl
   test_reject_chain_duplicate no longer greps for that line; it asserts the extent count and
   that the tag cannot be claimed (folded into the first ndctl test commit).

Kept, with the justification given to Anisa:
- Zero-length or wrapped release record (P11, section 3): reported by Alison (A60) and Sashiko
  (S11); a zero-length record strictly inside an owned extent passes `range_overlaps()` and
  `range_contains()` and released the whole group (test_zero_length_release); three lines, and
  the Add side has the same check in `cxl_validate_extent()`.
- In-chain overlap check (P06, section 2): reported by Alison (A30) and Sashiko (S7), claimed
  fixed in the v2 changelog.  The device refusing the response is the failure, not a safety
  net: `cxl_add_pending()` then drops the whole chain, valid groups included, and the device
  keeps them pending.  For recovered extents (P12) there is no response to refuse: a range the
  list repeats would build two groups, and the second's failed online would send a Release DC
  for a range the first still maps.  `tag_group_classify_extent()` exists to apply one
  predicate to the three places the host keeps extents.
- Devres move in `cxl_mem_probe()` (P04): kept; the block moved to right after the EDAC
  registration (r5 had put it between the suspend comment and the `cxl_mem_active_inc()` it
  describes), comment 4 -> 2 lines.  The unbind-order side effect has none:
  `handle_dcd_chain_event()` holds the memdev device lock, so events are serialised against
  probe and unbind, and after unbind `cxl_dpa_to_region()` finds no driver and every extent is
  refused.  The move matters because `cxl_mem_probe()` fails -ENXIO routinely while the
  topology comes up and is retried: the old placement aborted an open More-chain with an empty
  response, and the remaining records then formed a second chain, two responses to one offer.
- `fsdev_open()` (P21, section 8.5): kept; the FUSE trace is there.

Changed to the suggested approach:
- HPA alignment (P07, section 8.2): the check lives in `cxl_validate_extent()`, which already
  holds the decoder; `cxl_validate_group()`, `cxl_extent_dcd_aligned()` and the second
  `cxl_dpa_to_region()` walk are gone from mbox.c.  P07 is +18 lines in extent.c.
- `cxl_report_release_failed()` (sections 7 and 9): the 30-line helper is gone; each of the
  five sites prints one `dev_err` per failed command ("Tag %pUb: failed to release (%d);
  capacity stays assigned to the host"; "... failed to release recovered extents ..."; for a
  chain "Failed to release %zu extents (%d); ..." with the staged count).  A ratelimited
  per-extent loop would be truncated exactly when it was long; the stranded ranges are the
  group's members, visible in the device's extent list against the host's sysfs.
  `stage_release_ack()` is back to two arguments.

Dropped:
- `group->devs` preallocation (P16, section 8.4): `cxl_dax_group_rm()` allocates its array per
  call again, as in v2.  The forced path panics on any failure of `cxl_flush_rm_tag_group()`,
  -ENOMEM included, so the preallocation only moved an allocation that does not fail in
  practice; a struct field, kcalloc and unwind, kfree and two comments go (about 17 lines in
  three files).  r12 makes the P16 changelog and both rst files exact about it: the host
  panics when a group cannot be removed, which the DAX layer refuses only for capacity in use
  (they said "panics only for capacity in use" and "-EBUSY from the bridge panics the host");
  the `cxl_flush_rm_tag_group()` Return: line says the DAX layer "kept it" instead of
  "refused".

Two more items:
- 9.13.3 citation: the resync comment said a release of any member releases the group "(CXL
  r4.0 Section 9.13.3)".  9.13.3 says no such thing; that is the host's own tag-group policy.
  The comment reads "since the host releases a group whole" with no citation; the rst sentence
  never carried one.  The 9.13.3 citations left in the series are Anisa's own v2 text
  (unsolicited release, log overflow, Figure 9-23 in P09).
- `fsdev_open()` and D14: traced (section 8.5); the check covers the FUSE/famfs path, and the
  one gap is the dax_device interface the changelog already names.

## 11. r13 (11 Dec): the CXL half testable on its own (A93), the attribute name (A97)

Anisa: "A93: try moving cxl_test mock DC commits into the CXL series and enable DCD just for
those and take [anisa-ndctl] dcd-v8 and split it so it just has the tests related to extent
handling (no dax)"; "A97: use shared_extn_seq".

- Order.  The two mock commits alone would not have made the half testable: `cxl create-region
  -t dynamic_ram`, `cxl list -m` (the dynamic_ram_1 size) and the extent listing read sysfs
  that four other commits of the DAX half add, none of them dax code.  So those move too.  The
  CXL half is now positions 1-14 as before, then 15 "cxl/mem: Expose dynamic ram 1 partition in
  sysfs", 16 "cxl/region/extent: Expose dc_extent information in sysfs", 17 "cxl/region/extent:
  Expose tag group uuid and size in sysfs", 18 "cxl/region: Add create_dynamic_ram*_region to
  root decoders", 19 "tools/testing/cxl: Make event logs dynamic", 20 "tools/testing/cxl: Add DC
  Regions to mock mem data" (tag cxl-half-r13).  The DAX half is 21-27 (the former 15-21), 28
  "Documentation/cxl: Document DC-backed DAX regions", 29 "cxl/mem: Enable dynamic capacity
  support", 30 the .github runner.  The reorder needed no new conflict resolution (the four
  resolutions of r11 still apply at their commits); the tip tree equals r12's except for the
  A97 rename below, so everything verified on r12 holds for the tip.  (Assumption flagged to
  Anisa: she named the mock commits; 15-18 had to come along for any ndctl test to run.)

- The mock enables DCD for itself.  cxl_walk_cel() keeps forcing `dcd_supported = false` until
  commit 29; commit 20 adds, in cxl_mock_mem_probe() after cxl_enumerate_cmds():

      /*
       * cxl_walk_cel() forces DCD off until the dax plumbing lands; the
       * mock devices are the one place the extent handling can be
       * exercised before then, so enable it for them here.
       */
      mds->dcd_supported = true;
      if (cxl_dcd_supported(mds))
              cxl_configure_dcd(mds, &range_info);

  (Changes item 2 of that commit.)  Commit 29 removes the six lines again and says so in a new
  paragraph of its message (re-wrapped once: a line of it began with "to:", which checkpatch
  reads as a mail header and reported as an ERROR); at the tip nothing of it remains.  Every other `cxl_dcd_supported()`
  consumer (memdev dynamic_ram_1 visibility, the DC event log read, cdat) sees the flag set
  before the memdev is added, as for a real device after 29.

- What the CXL half can be tested for, and what not.  Adds are refused while dax_cxl is not
  bound (the `extents_scanned` gate in cxl_validate_extent()), and an unbind returns the groups
  through devres in drivers/dax/cxl.c (both part of commit 11, which is in the CXL half), so the
  driver reload test holds.  A Forced Capacity Release panics in this half, and so does a log
  overflow that loses a group member (cxl_unlisted_group()); the DAX half replaces both with
  the re-read and Release DC, so the forced-release and overflow-group tests stay with the DAX
  suite.  Everything built over a DAX device (uuid claims, resize, mappings) is DAX-half.

- A97.  In "Expose dc_extent information in sysfs": `shared_extent_seq_show()`,
  `DEVICE_ATTR_RO(shared_extent_seq)` and the two `dev_attr_shared_extent_seq` uses renamed to
  `shared_extn_seq`, the ABI entry `extentX.Y/shared_extn_seq`, the two message lines naming
  the path; Changes item 3.  No `shared_extent_seq` remains in the tree.  libcxl reads the new
  path (ndctl commit "cxl/lib: read the extent's shared_extn_seq attribute" on dcd-v8, folded
  into "libcxl: Add extent functionality to DC regions" on the extent-only branch); the libcxl
  API name and the JSON key keep the long spelling, Anisa's call.

- ndctl branch `ndctl-part-1` (patches/ndctl-extents/, 5 patches on dcd-v8's base e859fd8):
  Ira's three libcxl/cxl commits of dcd-v8 with Anisa's fixes folded into them (the path above;
  the dynamic_ram region-level naming, 118e5a1, into "Add dynamic_ram partition mode support";
  untagged extents read directly under the dax_region, cae2cea, into "Add extent functionality to
  DC regions"; both on Anisa's request of 11 Dec, each with a bracketed note above her
  Signed-off-by saying what the fold changed, and the extent commit's message no longer says
  "or under untagged"), Anisa's partition-kind selector commit, then one test commit
  "cxl/test: Add Dynamic Capacity extent tests" (author Ira Weiny as in dcd-v8's test commit,
  Co-developed-by Anisa; Dave Jiang's Reviewed-by on the original is not carried because the
  content changed).  test/cxl-dcd.sh is dcd-v8's file minus the DAX helpers, minus 15 tests that
  create or claim a DAX device, minus the three forced-release / overflow tests, with the
  dax-device lines of eight kept tests removed (the extent assertions stay), 18 tests in all;
  test_seq_integrity_gap expects the host's refusal (count 0 plus the "must be dense 0..n-1"
  message) instead of tolerating either outcome.  dcd-v8 itself is unchanged apart from the
  libcxl path commit.

## Not changed, deliberately

- A38 (gate adds until the dax driver has scanned): still arrives in P12; see the Alison
  draft for the reasoning.  cxl-tests t10 covers it on the full stack.
- The remaining findings of the fresh sashiko sweep (sashiko-sweep.md) beyond open-items.md
  items 13-21 are reported, not applied.

## 12. r14/r15 (11 Dec, later): the chain-lock comment in P04 (Anisa)

Anisa asked what "the detaching memdev driver" in the comment above the device lock in
handle_dcd_chain_event() meant (drivers/cxl/core/mbox.c, P04 "cxl/mem: Introduce DC event
handlers"), and asked for the comment to say what happens.  Was:

    /* The detaching memdev driver drops the chain under this lock */

Is (r15; r14's interim text said only that the chain is cleaned up under this lock on
detach, which Anisa pointed out still did not say why the handler takes the lock):

    /*
     * Hold the memdev's device lock so that an Add or Release chain
     * cannot race the memdev driver's unbind, which tears down the
     * endpoint the extents resolve through and drops the open chain
     * (cxl_drop_dc_chain()).
     */

Applied by S/squash-p04-comment.py in the d66ca320bc case of squash-fixes3.sh (the comment is
in dcd-dax-v2's own P04), pipeline re-run (logs-squash-r14.txt, the same four expected conflicts
as r13), then replayed onto r13's commit 3 so that commits 1-3 keep their SHAs.  Checks: tip
tree vs squashed-r13 is exactly those 4+/1- lines in mbox.c; all 30 messages identical; the
position-20 tree differs from cxl-half-r13 by the same lines; committer Anisa Su on all 30.
Tags squashed-r14 = ff6bffc17d / cxl-half-r14 = 94fad1fbd1 (interim) and squashed-r15 =
15dc1cb973 / cxl-half-r15 = 5808cbeddb; both branches pushed with --force-with-lease each time.
Build check of P04 and the two tips at r14: logs/percommit-summary-squashed-r14.txt; r15/r16:
logs/percommit-summary-squashed-r16.txt.

## 13. r16 (11 Dec, later): two message changes and the DAX branch (Anisa's decisions)

Anisa's answers to the four open points of the cover-letter review: drop, drop, add, yes.

- P06 "cxl/mem: Drop misaligned DCD extent groups": Alison Schofield's Reviewed-by is dropped.
  Her review predates the HPA-based alignment rewrite (section 2 / Changes item of P06), so the
  tag no longer covers what the patch does; the cover letter says so.  Pipeline: the db86e459cf
  case filters the trailer out of the message.
- P20 "tools/testing/cxl: Add DC Regions to mock mem data": new Changes item 3, "The mock refuses
  an Add Dynamic Capacity Response entry that overlaps an extent it already lists as accepted, by
  an earlier response or earlier in the same one, as a device does (Invalid Physical Address, CXL
  r4.0 8.2.10.9.9.3), so that the host-side duplicate checks can be tested against it (Sashiko)."
  The code has been there since section 4 (r5); the message had not said so.
- ndctl-part-1: Dave Jiang's Reviewed-by dropped from "libcxl, cxl/region: Add dynamic_ram
  partition mode support" as well, now that the naming fix is folded into it (tip 6c8626d, tree
  unchanged, pushed; patches/ndctl-extents/ regenerated).
- origin's dcd-dax-v2 is now the DAX half on top of dcd-cxl-v2: commits 21-30, tip 6679a2997c =
  squashed-r16 (the same commit as claude/sleepy-maxwell-3t8av6).  The fetched 16-commit branch
  (tip fe11feccc8) is kept locally as tag dcd-dax-v2-fetched, which squash-fixes3.sh now checks
  ORDER against.

The r16 tree is identical to r15's (`git diff squashed-r15 squashed-r16` is empty); the message
diff is exactly the dropped trailer and the added item (plus renumbering of P20's items 3-6 to
4-7).  Commits 1-3 keep their r13 SHAs.  Tags squashed-r16 = 6679a2997c, cxl-half-r16 =
e98e6c4273.  Pushed with --force-with-lease over 15dc1cb973 (dev branch), 5808cbeddb
(dcd-cxl-v2) and fe11feccc8 (dcd-dax-v2).

## 14. r17 (12 Dec): the dax region holds its memdev (S9), and the changelog audit

Sashiko's S9 on v1 P06: a region teardown can dereference memdev state after the memdev is
gone.  The race, confirmed on the r16 code: an admin's detach (`detach_target()` ->
`__cxl_decoder_detach()`) clears the decoder's region under the region write lock, drops it,
and only then releases the region driver, whose teardown sends the Release DC through the
decoder's memdev.  A memdev removal running in between finds the decoder detached, returns
early, completes `device_del()` and frees the memdev state; the teardown then reads freed
memory.  The existing-extent scan at dax region probe has the same window (admin detach
mid-probe plus memdev removal).

Anisa's decision, after four designs were discussed (hook at detach; detach-time
`device_release_driver()` walk; both dropped as unusual or as releasing capacity behind the
DAX layer's back): pin like pmem.  `cxl_pmem_region_mapping` already holds a reference on each
memdev it maps, so the dax region now holds its memdev the same way, and reads the memdev's
driver state only under `cxl_memdev_rwsem`, the lock `cxl_memdev_shutdown()` clears
`cxlmd->cxlds` under when the memdev is deleted, as the memdev ioctls do.

- P05: `struct cxl_dax_region` gains `cxlmd`, taken with `get_device()` next to the decoder in
  `cxl_dax_region_alloc()`, dropped in the release.  `cxl_memdev_rwsem` is exported from
  memdev.c (core.h declaration with a comment on what it serializes).
  `cxl_send_group_release()` takes the mds.  `cxl_dax_region_release_groups()` takes
  `cxl_memdev_rwsem` for read before `cxl_rwsem.region`, checks `cxlmd->cxlds`, and drops the
  groups without a Release DC when the device is gone ("%s gone; dropping its groups
  unreleased", dev_dbg).  Lock order: cxl_memdev_rwsem, then cxl_rwsem.region / the chain lock;
  the event handler takes the memdev device lock, the chain lock and the region lock and never
  cxl_memdev_rwsem, so no cycle.  Unbinding cxl_mem alone (cxl disable-memdev) leaves cxlds in
  place, so a teardown racing a plain unbind still sends the Release DC.
- P11: `__cxl_process_extent_list()` holds `cxl_memdev_rwsem` across the scan, reads the mds
  through `cxlr_dax->cxlmd` and returns -ENXIO (recovers nothing) if the driver state is gone.
- P10, P13: the two host-wide list walkers compare `group->cxlr_dax->cxlmd` with the memdev
  instead of resolving the decoder.  P16: `dc_extent_visible()` reads the part through the
  recorded memdev.
- Comments: the struct members say why both are held; `cxl_dax_region_release_groups()` says
  what it does and why the reference and the lock are needed, in two short paragraphs (Anisa:
  "just explain what the current function does and why we need xyz references or locks").
- Messages: P05 item 10 and two body paragraphs, P11 item 2, body and new item 9, P16 item 2.
  Reply drafts: sashiko.md S8/S9, matrix-verdicts S8/S9, the cover letter's Add Capacity and
  existing-extents bullets.

The whole change is dcd-v2-triage/pin-memdev.diff (6 files, +65/-15 at the CXL-half tip);
pipeline steps pin-p05/p10/p11/p13/p16.py, with a new conflict resolver for P11's cxl.h hunk
(extents_scanned is added right where cxlmd now sits).

The same round audited every Changes section against the code (changelog-audit-r17.md): no
item documents a change that does not exist; the wording and the undocumented changes it found
are folded in as message edits, plus three documentation fixes (P14's recovery paragraph, P18's
ABI KernelVersion and file names, P26's uuid ABI entry).  The audit changed the messages of
P02 and P03, so the replay keeps only commit 1's r13 SHA (11cf855c0b) instead of commits 1-3.

Tags squashed-r17 = 4bc73e3ced (DAX tip), cxl-half-r17 = 3408b0ab82 (position 20).  Tree
delta from r16: pin-memdev.diff plus the three documentation edits (8 files, +71/-22 at the DAX
tip).  Committer Anisa Su on all 30.

r18 (12 Dec, later; Anisa: "add the quick check"), on the question whether the A36 reply still
holds: it does (cxl_build_tag_group() passes group_cnt straight to cxl_add_extent()), but
group_cnt is an int narrowed to the u16 seq_num at the call, which is the sweep's item 9 (a group
of more than 65536 extents wraps seq_num into the duplicate-seq_num dev_WARN_ONCE and is then
refused).  P05 now refuses such a group before building it: `list_count_nodes(group) > U16_MAX +
1` -> dev_err, -E2BIG, err_discard (a fresh group is left out of the Add response; a recovered one
is released, as for any group that fails validation).  Changes item 17 of P05; sashiko-sweep.md
#9 FIXED; the A36 draft says the position is now bounded.  Tags squashed-r18 = afc433ab6e,
cxl-half-r18 = c2a4737f91; the tree differs from r17 by that one 8-line hunk.  Per-position
message diff from r16: logs/msgdiff-r18.txt.  Verified like r17 (build-and-tests.md: per-commit
loop 30/30 clean, ndctl full and new suites at the tip, extent-only suite at the CXL-half tip,
all PASS).  Pushed with --force-with-lease over e98e6c4273 (dcd-cxl-v2) and 6679a2997c
(dcd-dax-v2 and the dev branch).

r19 (12 Dec, later; Alison's A44 on v1 patch 08): `cxl_validate_extent()` in P05 refuses a zero or
wrapping length in its own right.  Until r18 the function built `ext_range` and left a zero-length
or wrapped extent to the `end < start` clause of the decoder containment check ("not fully in
ED", -ENXIO); an extent at DPA 0 with length 0 has `end` = ULLONG_MAX, passes that clause and was
refused only because `range_contains()` fails on it, Alison's exact case, while item 11 of the
message and the A44 reply draft claimed an explicit check (matrix-verdicts.md A44, INACCURATE).
Now the function reads `u64 length = le64_to_cpu(extent->length)`, builds `ext_range.end` from
it, and before `cxl_dpa_to_region()`: `if (!length || start_dpa + length - 1 < start_dpa)` ->
`dev_err_ratelimited(..., "DC extent DPA %#llx length %#llx (%pU): invalid length (firmware
bug)\n", start_dpa, length, extent->uuid)`, -EINVAL (P05 prints through `mds->cxlds.dev`; P07,
which introduces the function's `dev` local, switches the message to it); the containment check
keeps only `!range_contains()` and loses the "zero-length or wrapped" comment, and P06's alignment
check judges `length` instead of re-reading the field.  P10's `cxl_resolve_extent()` keeps its
own `end < start` branch (Anisa's design, 12 Dec: P05 only; the release path's two -EINVAL
branches end in the same warning).  Message: P05 item 11 now reads "a zero length, or one that
wraps the address space, is refused as an invalid length in its own right, here rather than two
patches later".  Pipeline: squash-p05-zero.py in the P05 case and msg-p06-item11-*.txt;
squash-p07b.py re-anchored on the containment `if` and using `length` (the fetched P06 commit
does not touch extent.c, so the cherry-pick conflict HANDOFF.md expected does not arise: the
alignment block was always inserted by that script); squash-p08-dev.py in a new case for the
fetched P08.  Two container differences also surfaced: this clone abbreviates conflict markers to
9 hex digits (squash-pin-cxlh-conflict.py now accepts either), and the committer identity is
exported by squash-fixes3.sh itself.  Tags squashed-r19 = 991ec73090 (DAX tip), cxl-half-r19 =
be2a87c49e (position 20); P05 = d7301e5877.  The tree differs from r18 by the one hunk in
extent.c (+11/-5, logs/range-diff-r18-r19.txt: 26 commits `=`, positions 5-7 changed, 11
context lines only).  Verification: build-and-tests.md (r19 rows).

## 15. r20 (14 Dec): the Sashiko r17 run's fixes Anisa picked, B.22, no changelog on 15-29

Decisions (Anisa, 14 Dec, item by item): yes to B.22, DAX #15, DAX #5, CXL #27, the easy batch
(DAX #12, DAX #3/#4, CXL #24-#26, DAX #18), the nits (CXL #1, #18, #28, #39), D35, D37, D11, and
to dropping the .github commit from the series; no to #21 (sibling region's live extents) and to
CXL #19/#20 (abort under log_lock at the overflow-flagged payload: the spec constrains the
device, not the host's recovery, and the P13 design stands); DAX #19 (interrupt policy after
cxl_dcd_dsmas_missing()) deferred to v3; #22 left alone.  Positions 15-29 were never on the list
(v1 was 14 patches), so their Changes sections are dropped (the r19 texts are in
logs/changes-dax-half-r19.txt); the QEMU cxl-tests suite joins the verification.  Every change
is a pipeline step (pipeline/squash-*.py, listed below); the result is tag squashed-r20 =
1c4094943e (29 commits), cxl-half-r20 = dd00003f07 (position 20); commit 1 keeps 11cf855c0b.
Against r19 the tree differs in 8 files, +144/-88 (logs/range-diff-r19-r20.txt: 10 commits `=`,
positions 4, 10, 11, 14-18, 20-22, 24-28 `!`; 17, 18, 21, 27 by their message only).

Code, by position:

- **P04** (squash-p04-raw.py).  DAX #18: `CXL_MBOX_OP_ADD_DC_RESPONSE` and
  `CXL_MBOX_OP_RELEASE_DC` join `cxl_disabled_raw_commands[]`; a raw release hands back DPA
  under a live mapping and a raw response accepts an offer the host never tracked, the class
  Set Partition Info is blocked for.  CXL #1: `cxl_send_dc_response()`'s payload, sized up to
  the mailbox payload (1 MiB), is `kvzalloc()`ed with `__free(kvfree)`.  Items 7 and 8.
- **P10** (squash-p10-zero.py).  B.22: `cxl_resolve_extent()` reads `u64 length`, builds the
  range from it and refuses `!length ||` before the `end < start` test, so a zero length at
  DPA 0 (end = ULLONG_MAX) is -EINVAL, held by `cxl_rm_pending()` with "names no owned extent;
  holding for retry", as the S11 reply says again.  CXL #1: `cxl_rm_pending()`'s payload is
  `kvzalloc()`ed too; squash-p11b.py rewrites `cxl_send_dc_response()` whole with the kzalloc,
  so this step converts both allocations (the P04 step converts the first for commits 4-9).
  Item 6 added; item 4 ("A zero-length or wrapped release record is refused") is accurate again.
- **P11** (squash-p11-err.py).  CXL #18: `cxl_region_add_existing_extents()` logs "no cache
  invalidation on this host; refusing dynamic capacity" at error level before its -ENXIO; the
  driver core logs a probe's -ENXIO at debug level only, so the refusal was silent and every
  later add said only "dax driver not ready".  The triage proposed dev_err; the walkthrough
  said dev_dbg, which would have left the failure as invisible as before.  Item 10.
- **P14** (squash-p14-docs.py).  CXL #24: the chain-refusal paragraph names the log overflow as
  its fourth case.  CXL #25: the teardown paragraph says "a missing platform invalidation is
  reported" (cxl_region_invalidate_memregion() dev_WARNs only for that; it returns -ENXIO
  silently when the region has no resource) and adds that a region whose memdev was deleted
  drops its groups without a Release DC (`cxl_dax_region_release_groups()` sends one only
  `if (mds)`).  CXL #26: the release rule reads "An extent whose range lies within an extent
  the host holds releases that extent's group (the host cannot split an extent, so a record for
  part of one names the whole of it)", which is what `range_contains(&dc_extent->dpa_range,
  &dpa_range)` does.  Item 12.  Position 28's cherry-pick then conflicts on the rewritten
  bullet (it adds the DAX layer's say to it); squash-p26-conflict.py resolves the second block
  by keeping both.  The code nit of #25 (raise the dev_dbg) was not in the approved batch and
  is not applied.
- **Position 15** (squash-p22-lock.py).  CXL #27: the pci.c refresh of the memdev's sysfs groups
  after cxl_event_config() disabled DCD runs under `scoped_guard(device, &cxlmd->dev)`, the lock
  the endpoint probe's own refresh (cxl_endpoint_parse_cdat() -> cxl_memdev_update_perf()) runs
  under; two sysfs_update_group() sequences on one kobject interleave into -EEXIST and the
  group's removal.  Lock order pdev -> cxlmd already exists (the synchronous cxl_mem probe
  inside devm_cxl_add_classdev(), and unbind).  The outer `if` is braced: the first r20 build
  left it braceless and gcc warned "suggest explicit braces to avoid ambiguous 'else'"
  (scoped_guard() expands to a for loop whose body is an if/else), caught by the per-commit
  loop; the series was rebuilt with the braces, so only positions 15-29 changed SHA.
- **Position 16** (squash-p16-share.py, after pin-p16.py).  CXL #28: `dc_extent_visible()`
  tests `cxlr->shareable` (cxl_region_attach() keeps it equal to the partition's bit) instead
  of `cxlmd->cxlds->part[cxled->part].shareable`, which it read without a lock; the two locals
  go.
- **Position 20** (squash-mock-r20.py).  CXL #39: the inject comment reads
  "<start>:<length>:<tag>:<more_flag>[:<shared_extn_seq>]", "tag is "", "0" (both the null
  UUID) or a UUID string", and the More sentence is the dc_del_extent one.  D35: the offer-order
  check of an Add response runs among the entries of one tag (`dc_response_out_of_order()`
  looks back for the previous entry with the same uuid), since the host answers a chain one
  tag group at a time (cxl_add_pending() splices groups in first-appearance order, so a chain
  A(tag1), B(tag2), C(tag1) is answered A, C, B, which the r19 mock refused).  D37:
  `dc_clear_sent()` runs only when the response's More flag (the same bit the host sets,
  CXL_DCD_EVENT_MORE) is clear, so the first part of a chunked response no longer drops what
  the next part names.  **Caveat for Anisa**: the mock comment, and the r19 check, read
  8.2.10.9.9.3 as "the host lists extents in the order the device offered them"; if the spec
  means the order across the whole chain, then the host's per-tag-group response order is the
  thing to fix (keep arrival order across groups in cxl_add_pending()) and the global check
  should come back.  The ndctl suites never interleave tags in one chain, so both readings
  pass them.
- **Position 22** (squash-p16-resync.py, after squash-p16-forced.py).  DAX #3/#4: the
  `__cxl_dc_resync()` prototype sits above the "Process a staged Release chain" comment, not
  between it and cxl_rm_pending().  DAX #5: both places handle_dcd_chain_event() drops a chain
  (a record of another type inside it; `discard` at the closing record) call
  `__cxl_dc_resync()` when the dropped chain is a forced release, as the device has taken that
  capacity whether or not the host held the records; the comment says so in one line.  Before,
  a forced chain whose record could not be staged (a 32-byte kmalloc failure) or that a record
  of another type interrupted left the host holding groups over reclaimed DPA with no resync
  until the next overflow.  CXL #24's second point: the rst's overflow paragraph says what
  happens when the list cannot be read ("ten attempts are made while it keeps changing under
  the reader", then "the failure is logged and nothing is released; the next overflow or forced
  release reads it again"), which is `CXL_READ_EXTENT_LIST_RETRY` -EAGAIN loop and the
  `dev_err(dev, "DC extent list not read: %d\n", rc); goto out;`.
- **Position 24** (squash-p18-date.py).  DAX #12: the sysfs-bus-dax uuid entry is dated
  "November, 2026" / v7.5 like the series' sysfs-bus-cxl entries.
- **Position 25** (squash-p19-alloc.py; msg-p19-body2-*.txt).  D11: `__dev_dax_resize()` and
  the `dev_dax_resize_static()` wrapper return int and pass the amount allocated through
  `resource_size_t *allocated` (0 when "space not found"); `dev_dax_resize()`'s retry loop
  tests `rc` then `!alloc`.  A ssize_t return cannot hold a step of 2 GiB or more on a 32-bit
  kernel with 64-bit resource_size_t (CONFIG_PHYS_ADDR_T_64BIT): it wrapped negative, or to 0
  which reads as -ENOSPC, after the range had been committed.  The commit message says so.
  The fix is at the rename, not at position 23 which introduces the @parent argument: the
  fetched rename rewrites every signature line, which the earlier change would have conflicted
  with.
- **Position 26** (squash-p20-claim.py, after squash-p20-abi.py).  DAX #15: `uuid_store()`
  refuses with -ENXIO, under dax_dev_rwsem after the driver check, a device whose `id < 0`:
  delete_store() sets it under the same lock before dropping the locks and unregistering, so a
  claim already waiting on the rwsem no longer registers mapping devices on a dying device
  whose ranges[] is about to be freed (an oops at region unbind).  D11: uuid_claim_untagged()
  and uuid_claim_tagged() take `rc` and `&alloc` from `__dev_dax_resize()`.
- **Dropped**: the fetched commit 30 (fe11feccc8, .github workflow) is out of ORDER; the dev
  branch carries it on top of squashed-r20 before the triage commit (open-items.md A12).
- **Messages**: strip-changes.py removes the Changes section (and the `---` before one) from
  positions 15-29 after each case; the appends and the item-only msgreps for those commits are
  gone from squash-fixes3.sh, the body msgreps stay.  CXL-half items added: P04 7-8, P10 6,
  P11 10, P14 12.

Verification: build-and-tests.md (r20 rows: per-commit loop, the three ndctl suites, the QEMU
cxl-tests suite).

## 16. r21 (14 Dec, later): the tag check before the response, one invalidation per region, the dax layer asked first

Decisions (Anisa, 14 Dec, after the open-list walkthrough): "Do everything marked worth fixing
before v2": D33, D13, CXL #26, the #20 residual, the tag-collision fix (a repeated tag is to be
refused in the Add response; the reason is a spec clarification that is not public and is not
quoted anywhere in the series or these reports), plus #15 and D3 (the WBINVD items), plus D1/D8
("If they are not called anywhere they should not be exported").  Every change is a pipeline
step (pipeline/squash-*r21*.py, squash-p09-tagcheck.py, squash-p10-flush.py, squash-p11-drop.py,
squash-p21-export.py and the two new conflict resolvers, listed in pipeline/README.md); the
result is tag squashed-r21 = 90ff7c98b3 (29 commits), cxl-half-r21 = 8749fdea6d (position 20);
commit 1 keeps 11cf855c0b.  r21b (message only, see the end of this section): squashed-r21b =
e42d530279, cxl-half-r21b = 0d690e72b3, same trees.  Against r20 the tree differs in 8 files, +168/-161
(logs/range-diff-r20-r21.txt: positions 9, 10, 11, 13, 14, 20, 21, 22, 26, 28 `!`; 13 by its
conflict resolution only, 26 by its message only).

Code, by position:

- **P10, position 9** (squash-p09-tagcheck.py; msg-p09-*.txt).  `cxl_tag_online()` (extent.c,
  takes cxl_dc_group_lock and calls the static `tag_online()`; declared in core.h with a stub)
  is called by `cxl_build_tag_group()` after the u16 length check and before the extents are
  built: a non-null tag already online on the host is refused with -EBUSY, "Tag %pUb already
  online on this host; refusing the group", and the group takes `err_discard`, so a fresh
  group is left out of the Add response and the capacity stays with the device (and a
  recovered one is dropped, see position 11).  `register_tag_group()` keeps its check under
  the list lock, which is what catches two memdevs accepting the same tag at once (their
  chains run under different chain locks and both pass the pre-check); the second to register
  is refused and given back with a Release DC as before.  The changelog no longer asserts that
  the spec does not require host-wide uniqueness: it says CXL r4.0 Table 8-230 makes the tag
  an opaque context, required only for shareable capacity, and that the host keeps it unique
  across its memdevs; Changes item 1 describes the two checks, item 2 says the rule is stated
  as the host's rule "without a claim about what the spec requires".  The rst (position 14)
  says the same and that a repeated tag is refused in the Add Dynamic Capacity Response.  The
  cxl-tests t9c case greps dmesg for the refusal message, which both checks print.
- **P11, position 10** (squash-p10-flush.py; msg-p10-item1/item3-*.txt; item 7).  CXL #15 and
  #17.  `cxl_rm_pending()` resolves every record first, moving an untracked one (-ENXIO) to the
  acks and holding one that resolves to an error with the "names no owned extent; holding for
  retry" warning, and collects the distinct groups the chain names into a kcalloc'ed array
  (one slot per record is the bound); nothing is torn down while the records are walked, so
  the "sibling of a group released above" case and the two-pass order are gone (#17).
  `invalidate_group_regions()` then calls `cxl_region_invalidate_memregion()` once per distinct
  region of those groups (`region_invalidated()` looks back for an earlier group of the same
  region); when it fails, every group of that region is cleared from the array with the
  "deferred" dev_dbg and stays intact for the device to retry.  Last, each remaining group is
  staged with `stage_group_release()` (an -ENOMEM there defers the group) and removed with
  `cxl_rm_tag_group()`, and the one Release DC goes out as before.  `cxl_queue_group_release()`
  and `cxl_flush_rm_tag_group()` (extent.c, core.h decl and stub) are gone; Changes items 1 and
  3 no longer name them, item 7 says the invalidation is once per region per chain.  The rst
  release bullet reads "the region's cached lines are invalidated, once for all of the chain's
  groups in that region".  The teardown (`cxl_dax_region_release_groups()`) already invalidated
  once per region.  The forced/overflow resync still invalidates per group it finds (each is
  found by a fresh walk after the previous one is removed; a rare path), see position 22.
- **P12, position 11** (squash-p11-drop.py; msg-p11-recov-*.txt; item 11).  The #20 residual.
  `cxl_add_extent()` returns -EEXIST for CXL_EXT_OVERLAP as it does for CXL_EXT_DUPLICATE
  (both mean "capacity the host holds"; the only caller logs and discards either way).  In
  `cxl_build_tag_group()`'s `err_discard`, a recovered group (`existing`) whose failure is
  -EEXIST or -EBUSY (the tag check above) is dropped with `dev_err(... "recovered group repeats
  a tag or range the host holds; dropping it")` instead of `cxl_release_recovered()`: the
  Release DC would name DPA the host is using, and for the tag case the group list read from
  the device can include the online group's own extents (a tag read whole across the memdev's
  partitions).  Validation failures (-EINVAL, -ENXIO outside the decoder, -E2BIG, -ENOMEM) are
  still released back whole.  The changelog paragraph and the rst recovery sentence say so.
- **Position 13** (squash-p13-conflict.py).  The overflow commit adds `cxl_unlisted_group()`
  next to the flush helper that position 10 no longer has; the resolver takes the commit's
  side of the two core.h blocks and the extent.c block without the helper.  No code change.
- **P14, position 14** (squash-p14-r21.py; item 13).  The tag paragraph (above); CXL #26: the
  chain-refusal list says "when an add or release record of a different type arrives inside
  the chain (a Region Configuration Updated record is ignored and leaves the chain as it is)",
  which is `cxl_handle_dcd_event_records()`'s `case DCD_REGION_CONFIGURATION_UPDATED: dev_dbg(...
  ignored)` before `handle_dcd_chain_event()`; the recovery sentence (position 11) and the
  release bullet (position 10).
- **Position 20** (squash-mock-r21.py).  D33: `mock_get_dc_config()` computes
  `partition_ret_cnt = min(partition_requested, NUM_MOCK_DC_REGIONS - partition_start_idx)`
  (0 when the start index is past the end) and sets `resp->partitions_returned` before the
  memcpy loop that writes `partition[]`, which is `__counted_by(partitions_returned)`; the loop
  indexes from 0.
- **Position 21** (squash-p21-export.py).  D1: the exported `dax_region_add_resource()` wrapper
  and its prototype are gone (no caller in the series; the static `__dax_region_add_resource()`
  serves `dax_region_add_resources()`); the "Similar to run_dax()" comment now covers
  `dax_region_add_resources()` and sits above its prototype, after `struct dax_resource_spec`;
  the dax/cxl.c stub comment names `dax_region_add_resources()`.
- **Position 22** (squash-p22-r21.py, replacing squash-p16b.py and the mbox.c part of
  squash-p16-resync.py; msg-p22-body-*.txt).  The cherry-pick now conflicts in mbox.c,
  extent.c (its hunks target the two removed functions), dax-private.h (the removed comment)
  and dax/cxl.c (the stub comment reworded at 21); the pipeline takes HEAD for the first three
  and the commit's side for dax/cxl.c, and the script adds what the commit adds, in the r21
  shape.  D3: `cxl_rm_pending()` asks the dax layer first, `cxlr_notify_extent(group,
  DCD_RELEASE_CAPACITY)` per collected group, and a refusal (-EBUSY for capacity in use, or a
  failure) clears the group from the array with the "deferred" dev_dbg; only then are the
  regions invalidated, once each, and the groups staged and removed.  So a retry of an in-use
  group costs no WBINVD.  A failure after the dax layer consented (an invalidation the dax
  region's probe already ruled out, or -ENOMEM at staging) leaves the group registered with its
  dax_resources gone; the device's retry recovers it, as `dax_region_rm_resources()` skips
  devices without a resource.  `__cxl_dc_resync()` does the same per unlisted group inline:
  notify (a refusal panics, as the device has the capacity back), invalidate (a failure is
  reported, "the device took the capacity back regardless"), `cxl_rm_tag_group()`; the forced
  record case in `cxl_handle_dcd_event_records()`, the two resync-after-abort calls and the
  `cxl_dc_resync()` split are as in r20.  D8: `dax_region_rm_resource()` and its prototype are
  not added (the static `__dax_region_rm_resource()` is kept: `dax_region_add_resources()`'s
  rollback uses it); the comment covers `dax_region_{add,rm}_resources()`.  The changelog says
  the dax layer is asked before the invalidation; the rst's forced paragraph puts the DAX
  sentence before the invalidation sentence.
- **Position 26** (msg-p26-align-*.txt).  D13: the changelog says `dev_dax_visible()` also makes
  `align` read-only on DC dax devices, as on static ones, because a DC device's ranges are its
  extents (PMD_SIZE aligned by the CXL side), not a size it allocates; the code was already so.
- **Position 28** (squash-p26-conflict.py bullet2; squash-p28-r21.py).  The release bullet with
  the DAX layer's say reads "the DAX layer is asked to let the capacity go, the region's cached
  lines are invalidated, once for all of the chain's groups in that region, and the group's
  devices are removed"; dax-driver.rst says the CXL core invalidates (once per region for the
  chain) and calls `cxl_rm_tag_group()` only when the removal commits.

Not changed: `cxl_release_recovered()` itself (still used for validation failures); the resync's
per-group invalidation; `__dax_region_rm_resource()` (used by the add rollback).

Verification: build-and-tests.md (r21 rows).

r21b (14 Dec, later still; Anisa's request in the chat).  Position 10's message: the paragraph
"Extents are not usable until exposed through DAX.  The DAX series that adds that capability
also adds the check that an extent is not in use before it is released." is replaced by "The
check to see if an extent is not in use before it gets released is added separately."
(pipeline: msgrep msg-p10-dax-old.txt msg-p10-dax-new.txt in the 84ca060427 case).  Applied to
the built branch by amending position 10 and rebasing 11-29 onto it with the committer
exported; tags squashed-r21b = e42d530279 and cxl-half-r21b = 0d690e72b3; `git rev-parse
<tag>^{tree}` is identical to r21's at both, so the r21 verification stands.

r21c (14 Dec, later still; Anisa: "This comment is confusing").  Position 22, mbox.c, the
comment above the loop that asks the dax layer for each group in cxl_rm_pending(): "/* The dax
layer refuses capacity in use; the group then stays for a retry */" becomes "/* Capacity in
use cannot be released; wait for device to retry */" (squash-p22-r21.py).  Applied by amending
position 22 and rebasing 23-29 with the committer exported; squashed-r21c = 9d9cf78dfa, one
line against squashed-r21b; cxl-half-r21b = 0d690e72b3 is unchanged.

r21d (14 Dec, later still; Anisa).  Messages only, every tree unchanged against r21c.  (1) "I see
double spaces in all commit messages after a period.  Make them all single spaces": every message
of the 29 is rewritten with one space after a period (a closing quote or bracket after the period
included), by pipeline/msg-single-space.py as a filter-branch --msg-filter over BASE..HEAD, the last
step of squash-fixes3.sh; 69 occurrences in 28 messages plus one in commit 1, so commit 1 is now
0c617b38c8 and no longer the pushed 11cf855c0b.  (2) Position 11: the rest of that paragraph after
the first sentence ("Recovered groups belong to the bound driver, and a devres action ... before
the dax_region itself.") dropped, and the sentence ends "on every bind of the dax driver, instead
of at region creation." (first asked as dropping "and not at region creation", then "add back
'instead of at region creation'"; msg-p11-async-old/new.txt).  (3) Position 11's title: "cxl/region: Read existing extents
on cxl_dax region probe" (msg-p11-title-old/new.txt).  Tags squashed-r21d = c1290e0cf1,
cxl-half-r21d = 66b3297ea7; dcd-cxl-v2 and dcd-dax-v2 pushed to them.

r21e (14 Dec, later still; Anisa).  The one-region rule for a tag group is a Linux choice, and
every place that states the rule now says so.  Facts: the spec confines a tag group to one DC
partition (r4.0 9.13.3) and a host may map one partition with several decoders, so the device
can hand out a group across two Linux regions; a group backs one DAX device of one dax_region,
so tag_group_insert_extent() refuses an extent whose dax region differs from its group's (-EINVAL)
and the group goes whole: left out of the Add DC Response on the add path, released back with a
Release DC on the recovery path (the scan keeps the extents outside the decoder for exactly that:
Anisa's comment "Track extents outside the current decoder's range in order to release its tag
group as a whole.").  Edits: position 5 comment at the check and message item 3; position 8 the
partition paragraph ("Linux confines it to one region, a choice the Add Capacity patch makes");
position 11 the comment and the body sentence (the "can only happen when the decoder's range has
changed" claim was wrong and is gone); position 14 the `Region` rule and the recovery paragraph.
No logic changed.  squashed-r21e = 095b8dec59, cxl-half-r21e = 64e9c49fa4; W=1 builds of
extent.o/mbox.o at positions 5, 11, 20, 29 clean; checkpatch clean.

r21f (15 Dec; Anisa: "yes please apply").  tag_group_insert_extent() (position 5) splits its
check: a uuid mismatch stays a silent -EINVAL (it cannot fire, the group was built by tag); an
extent whose dax region differs from its group's logs `dev_warn_ratelimited(&cxlr_dax->dev, "Tag
%pUb spans %s and %s; refusing the group\n", &dc_extent->uuid, dev_name(&(*group)->cxlr_dax->dev),
dev_name(&cxlr_dax->dev))` and returns -EINVAL as before (squash-p05-warn.py; Changes item 18).
Behaviour unchanged otherwise.  squashed-r21f = e01d6232a2, cxl-half-r21f = 753e3edf63; W=1
extent.o at positions 5, 20, 29 clean; checkpatch clean; ndctl suites rerun (build-and-tests.md).

r21g (15 Dec; Anisa, A88: "Yes thanks please add recovery section").  cxl-driver.rst (position
14): a "Recovering Extents" section between Accepting and Releasing, holding the bind-time scan
paragraph and the failed-Release-DC paragraph as they were (one cross-reference each adjusted);
Releasing Extents' two "recovered as described above" now name the section.  The A88 reply says
the section exists instead of saying the dangling pointer was removed.  Docs only; squashed-r21g =
24aa4d9f1b, cxl-half-r21g = e9f1fed323; r21f's builds and ndctl run stand; docutils parses the
file at both tags (build-and-tests.md).

r21h (15 Dec; Sashiko r21f CXL #13, a build break).  core.h (position 10): a `static inline int
cxl_region_invalidate_memregion(struct cxl_region *cxlr) { return 0; }` stub at the top of the
CONFIG_CXL_REGION=n block, since invalidate_group_regions() in mbox.c calls it and mbox.o is built
either way (squash-p10-stub.py in the 84ca060427 case; Changes item 8).  Applied by amending
position 10 and rebasing 11-29 (no conflicts).  squashed-r21h = 493d79254e, cxl-half-r21h =
81f5a412ac; `git diff squashed-r21g squashed-r21h` is the five core.h lines.  Build results in
build-and-tests.md (r21h).

r21i (15 Dec; Anisa: "please change ' (Anisa, after Jonathan Cameron's thread)' to just (me)").
Position 4's Changes item 1 ends "(me)" (msg-p04-item1-old/new.txt, msgrep in the d66ca320bc
case).  Message only: all 29 trees identical to r21h.  squashed-r21i = d57e684fdd, cxl-half-r21i =
61345c80ff.

r21j (15 Dec; Anisa: item 6 "is not so much [new behaviour] as moving that check to be a single
check at the top of cxl_send_dc_response(), since Alison asked for 2 places to check, but we
refactored and just did a single check at the top").  Position 4's Changes item 6 now reads: "An
empty Release Dynamic Capacity command (invalid, CXL r4.0 Table 8-352) is refused by a single
check at the top of cxl_send_dc_response(). v1 refused it only when the response allocation
failed; Alison asked for the cnt == 0 path too." (msg-p04-item6-old/new.txt; the append text in
the d66ca320bc case).  v1's cxl_send_dc_response() returned -ENOMEM for a Release DC only on
the kzalloc failure branch and let cnt == 0 fall through to send_one_response(); Alison's A12
asked for that path to refuse it too (matrix-items.md: "checked once at top").  Message only:
all 29 trees identical to r21h.  squashed-r21j = 864b4c3716, cxl-half-r21j = b1e1a1dd3d.

r21k (15 Dec; Anisa: drop position 13's item 2, "since it's new in v2, it doesn't make sense to
log changes that we added during development since a previous version was never on the list").
The append in the c494394485 case is gone (msg-p13-item2-old.txt + msg-drop.py for the hand
application); the Changes section of "cxl/mem: Read the extent list when the DC event log
overflows" is the single line "New in v2 (Alison Schofield)".  sashiko-sweep.md row 24 still
records that the open-chain drop was applied in r5.  Message only: all 29 trees identical to r21h.
squashed-r21k = 1b6c73f8a7, cxl-half-r21k = 1db0b490b1.

r21l (15 Dec; Anisa: "apply what you've marked as 'small items worth applying'. You can skip
documenting these in the commit message changelogs since they're quite trivial").  Sashiko r21f
CXL #12 (position 9, squash-p09-warn.py): register_tag_group() returns -EBUSY without its own
warning; the early check in cxl_build_tag_group() warns, and cxl_online_group() reports the
late-check race with its errno.  CXL #24 (position 15, squash-p15-comment.py): the pci.c comment
names what the memdev lock serializes the refresh with (the endpoint port probe's refresh under
cxl_mem_probe(), which holds the lock; a manual cxl_port bind holds only the port lock, as the tool
said).  CXL #29 and #34 (position 20, squash-p20-small.py): static pre_ext_info and
dcd_event_rec_template; cxl_disable_dcd() on a cxl_configure_dcd() failure, as cxl_pci; position
29's hunk, which drops the mock's forced enable, was re-resolved around the new block.  CXL #33
(position 20 message, msg-p20-fixture-old/new.txt): a paragraph on the memdev 0 serial
MOCK_DC_SHAREABLE_SERIAL, the shareable partition, the skipped pre-injection and the two sysfs
knobs.  No Changes items.  Trees changed at positions 9-29 (content at 9, 15, 20 only);
logs/diff-r21k-r21l.txt.  squashed-r21l = 9e9381633d, cxl-half-r21l = 142e4e6fac.

r22 (15 Dec; Anisa: "rebase the linux branches on the latest linus tag").  The r21l series
rebased from v7.4-rc1 (6628e7d4c6) onto v7.4-rc7 (0c2bc7e77f): no conflicts, series diff
unchanged.  Pushed by Anisa from her clone (the session's shallow clone could not send the
upstream objects, HANDOFF.md r22).  squashed-r22 = e3fcb07c54, cxl-half-r22 = 2cfdef7826.

r23 (16 Dec; Anisa: "keep wonjae junhee and heesoo's tested by.  Drop Fan's").  Position 16 loses
"Tested-by: Fan Ni"; nothing else changes.  squashed-r23 = 304265e2304, cxl-half-r23 = bc0bf0abbf5.

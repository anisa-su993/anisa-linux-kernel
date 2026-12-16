# Open items and list-vs-code mismatches

## A. Said on list, not (fully) in the code

1. A17 (Alison, patch 04): closed 9 Dec, nothing to send.  Anisa's 8 Dec reply answers the
   staging-failure half with the discard flag; the other-type-record half was already answered
   in her 4 Dec reply to sashiko on the same patch (Table 8-229: chained records are
   contiguous and share one type), deliberately not repeated to Alison.
2. Richard (patch 06, Anisa's reply of 17 Nov): "If Release DC response fails, maybe we can
   retry X number of times".  Decided 9 Dec: no retry (a retry only helps a transient
   mailbox error, and the mailbox layer already serialises and times out; a device that
   rejects the release will reject it again).  Instead the failure is now reported at error
   level, one line per failed command with the group's tag (fixes-squashed.md section 7),
   and cxl-driver.rst says how the capacity is recovered: the FM's next release of the range
   is acknowledged as untracked (a forced one needs no answer), and the next dax_region bind
   reads it back from the extent list.  The log overflow resync does NOT cover this case:
   cxl_dc_resync() only finds groups the host holds that the device no longer lists, not the
   reverse.  Reply drafted in the v1 reply (sent 16 Dec; draft removed).
3. S7/A30 and S11/A60 were treated as done in the v2 changelogs but were not; now fixed and
   squashed (fixes-squashed.md).

## B. Still open for discussion (needs Anisa's reply)

4. A38 (Alison, patch 06, no reply on list yet): Alison asked for the "dax driver not bound"
   gate in the Add patch; the code has it in P12 (keyed off the completed scan of the device's
   existing extents, which does not exist before P12), and between P06 and P12 an Add can
   online extent devices under a driverless dax_region (harmless: nothing consumes them).
   Needs a reply, not a code change: the draft in the v1 reply (sent 16 Dec; draft removed) explains why the
   gate waits for the scan patch and offers a placeholder gate in P06 if she prefers.  (Listed
   under A in the first version of this report by mistake; nothing was said on the list.)
5. A15 (Alison, patch 04): can other mailbox commands run between the More-chained payloads
   of one Add DC Response / Release DC (Table 8-352 "no unrelated records")?  CLOSED for v2
   (Anisa, 11 Dec): the behaviour stays as it is; DC responses never interleave among
   themselves (chain lock; a teardown's Release DC chain under the region read lock), unrelated
   commands can.  The spec reading is to be settled on the list for v3; a follow-up in the
   patch 04 thread is drafted in the v1 reply (sent 16 Dec; draft removed).
6. A66 (Alison, patch 11): APPLIED 10 Dec as (a)+(b) below, one command per chain kept
   (Anisa: "stick with a + b for now"); fixes-squashed.md section 9, reply rewritten in
   the v1 reply (sent 16 Dec; draft removed).  It is a different path from Richard's
   point.  Richard's point was the Add path: the Add DC Response must go out before DAX sees
   the capacity, and v2 does that (cxl_add_pending() sends, then onlines).  A66 is the
   device-initiated Release path, cxl_rm_pending(): for every group the chain names it
   invalidates, asks the DAX layer to let go and frees the group host-side
   (cxl_queue_group_release() -> cxl_flush_rm_tag_group() -> cxl_rm_tag_group()), and only
   then sends the one Release DC for the whole chain.  If that send fails (payload -ENOMEM,
   mailbox timeout, or the device rejecting it because an untracked entry it named is
   invalid) the groups are already gone host-side while the device still counts them as the
   host's.  The order itself is right: the host must stop using the memory before telling the
   device it is released, so a failure after teardown can never be fully excluded.  What can
   be done: (a) build and allocate the response payload before the first teardown, which
   removes the only host-caused failure (-ENOMEM); (b) on a failed send, report the failure at
   error level with the number of extents stranded instead of the generic "dcd event failed",
   so that the recovery (FM re-release acknowledged as untracked, or re-bind) is visible;
   (c) per-group
   commands, as Alison suggested, only narrow the blast radius to one group and cost N mailbox
   commands per chain, and they break the "shareable tag returned whole" property of
   8.2.10.9.9.4 unless a group is still sent as one command.  Decision: (a)+(b) in P11, one
   command per chain, because per-group commands would not change the order of events (each
   group is still torn down before its own command) and cost N+1 mailbox commands; the
   "returned whole" clause is dropped from the reply since per-group commands keep a group
   whole too.
7. A64 (Alison, patch 11): cache-invalidation policy.  v2 decided: device releases of
   capacity that cannot be invalidated are held, teardown releases regardless, the DAX half
   refuses to probe a DC dax region without cpu_cache_has_invalidate_memregion() (except
   CXL_REGION_INVALIDATION_TEST).  Needs to be stated on list.  The sweep notes the two paths
   still differ and that the held case emits an unratelimited dev_WARN per record and per
   device retry (panic_on_warn hazard) because an auto-assembled DC region reaches
   CXL_CONFIG_COMMIT without __commit()'s check.  r5 (item 17): a forced release and the
   overflow resync give the group up regardless of a failed invalidation, and report it.
8. R2 (Richard, patch 11): no reply yet on list; fixed in v2.  Draft in
   the v1 reply (sent 16 Dec; draft removed).
9. A93 (Alison, cover): DONE (r13, 11 Dec).  The two cxl_test mock commits and the four cxl
   sysfs commits (dynamic_ram_1 partition, extentX.Y and tag_groupX.Y attributes,
   create_dynamic_ram*_region) now end the CXL half (positions 15-20); the mock enables DCD
   for its own memdevs until the enable commit (29) does it for every device.  ndctl branch
   ndctl-part-1 (pushed to github.com/anisa-su993/anisa-ndctl; patches/ndctl-extents/) holds
   the 18 extent-only tests.  Forced-release and
   log-overflow recovery tests stay with the DAX half: the CXL half panics there.
10. A97 (Alison, cover): DONE (r13).  The attribute is `shared_extn_seq` (commit "Expose
    dc_extent information in sysfs", ABI doc, libcxl path in both ndctl branches).  The libcxl
    API name cxl_extent_get_shared_extent_seq() and the JSON key "shared_extent_seq" are
    ndctl-internal and were left alone.
11. A98 posting address: CLOSED (Anisa, 11 Dec).  Authorship is anisa.su@samsung.com or Ira
    throughout; v2 goes out from the samsung address.
12. .github/workflows/ndctl-test.yml (fe11feccc8, top of dcd-dax-v2) is CI glue; drop before
    posting.  It is kept on the delivered branch so the branch stays a superset of
    dcd-dax-v2.  **Done in r20** (Anisa, 14 Dec): the pipeline leaves it out of the series
    (squashed-r20 is 29 commits); the dev branch carries it on top, before the triage commit.

22. (12 Dec, r19 reply audit) S11/A60 corner: `cxl_resolve_extent()` (P10, release path) refuses a
    malformed record only through `dpa_range.end < dpa_range.start`.  A zero length at DPA 0 does
    not wrap (end = ULLONG_MAX): it is -EINVAL while the memdev holds any extent (it straddles
    everything) and acknowledged as untracked otherwise.  r19 put the explicit `!length ||` check
    in `cxl_validate_extent()` only (Anisa, 12 Dec: P05 only).  Decide whether
    `cxl_resolve_extent()` gets the same one-line check; the S11 draft in the v1 reply (sent 16 Dec; draft removed)
    carries a `[decide]` note and currently states the `end < start` behaviour only.
    **Decided and done in r20** (Anisa, 14 Dec: yes): `!length ||` in cxl_resolve_extent()
    (fixes-squashed.md 15); the S11 draft says "zero-length or wrapped" again.

## C. Behaviour changes worth stating in the v2 cover letter

- (r20) The Add Dynamic Capacity Response and Release Dynamic Capacity commands are refused on
  the RAW mailbox path (P04); the two Get commands stay allowed.
- (r21) A repeated tag is refused in the Add response: cxl_build_tag_group() checks the
  host-wide list before the group is built, and register_tag_group() checks again at online,
  for two memdevs accepting the same tag at once (P10).  Until r20 a repeated tag was accepted
  in the response and released right after online refused it.
- (r21) A release chain asks the dax layer for every group it names first, then invalidates
  each region's cached lines once, then removes the groups (P11, DAX release commit); a
  recovered group that repeats a tag or a range the host holds is dropped, not released back
  (P12).
- A release that names any extent of a tag group releases the whole group; unnamed members go
  back as an unsolicited release (9.13.3) (P11).  cxl-tests t8 was changed accordingly.
- Forced Capacity Release: CXL half panics (P04); DAX half (P16, r5) does not act on the
  records at all but re-reads the extent list: every group with a member the device no longer
  lists is given up without a response, its still-listed members are returned with a Release
  DC, a failed cache invalidation is reported but does not keep the group, and the host panics
  only when a dax device maps the lost capacity.
- DC event log overflow triggers the same re-read (P13/P16), after dropping a chain the lost
  records may have belonged to.
- A release chain's Release DC is allocated before any group is torn down, and one the device
  refuses is reported at error level (P11, A66).
- The alignment check (P07) is made in cxl_validate_extent() on the HPA the dax region maps,
  not the DPA; Alison's Reviewed-by on P07 predates that change.
- The DC event log is drained after the four standard logs (P04).
- The fsdev dax character device refuses writable opens of read-only capacity (P21); FUSE's
  backing-device path takes an fd opened on that device, so it is covered; an in-kernel
  filesystem writing through the dax_device is out of its reach (item 18).

## D. New from the fresh sashiko sweep (not on the list yet; see sashiko-sweep.md)

Fixed on the delivered branch: intra-chain duplicate/overlap (#7), zero-length release (#14),
habanalabs hunk (#1), W=1 kernel-doc in dax/bus.c (D2/D9/D10), tagged-claim rollback leaving
mapping devices behind (D12), and, in r5 (9 Dec, fixes-squashed.md section 8), items 13-18,
20, 21 and D15 below.  Status per item:

13. APPLIED (P13, P16).  CXL #24 / DAX D6-D7: `cxl_dc_resync()` now drops a chain the lost
    records may have belonged to (P13), returns the still-listed members of a group it gives
    up with a Release DC, reports a release that fails and goes on to the next group (P16).
14. APPLIED (P04).  CXL #6: the `cxl_drop_dc_chain` devres action is registered late in
    `cxl_mem_probe()`, right after the EDAC registration and after the steps that fail while
    the port topology comes up (r11 moved it out of the suspend comment it had landed in).
    Unbind order is irrelevant: `handle_dcd_chain_event()` holds the memdev device lock, and
    a memdev without a driver refuses every extent (`cxl_dpa_to_region()` finds no region).
15. APPLIED (P04).  CXL #5: the DCD log is drained after Fatal/Failure/Warning/Info.
16. APPLIED (P07).  CXL #13: `cxl_validate_extent()`, which already holds the decoder,
    requires the HPA the extent maps to (decoder HPA base + DPA offset; linear, DC regions are
    1-way) and the length to be PMD_SIZE-aligned.  r5 had kept v2's separate gate in mbox.c
    with a second region walk; r11 moved the check into the validator and deleted the gate
    (P07 is +18 lines in extent.c).  Alison's Reviewed-by on P07 predates this; the reply asks
    whether it stands.
17. APPLIED (P16, docs in P16 and P26).  DAX D4/D5 and list A64/A66: a forced release is no
    longer handled through `cxl_rm_pending()` at all.  The records are dropped and the host
    runs the log-overflow resync: re-read the extent list, give up every group with a member
    the device no longer lists (no response; a failed cache invalidation is reported and
    ignored), return the members it still lists with a Release DC, panic only on -EBUSY from
    the DAX layer.  The DAX remove allocates its member array per call, as in v2 (the
    preallocation r5 added was dropped in r11: the forced path panics on any failure, -ENOMEM
    included); since r12 the changelog and both rst files say the host panics when a group
    cannot be removed, which the DAX layer refuses only for capacity in use.  A66 (release
    chains tearing groups down before the one Release DC) is addressed in P11 (item 6, r10).
18. APPLIED (P21).  DAX D14: `fsdev_open()` refuses writable opens of read-only capacity
    exactly like `dax_open()`.  An in-kernel filesystem that writes through the dax_device
    itself (famfs) is out of its reach; the changelog says it has to mount read-only capacity
    read-only, which the region's read_only attribute tells it.  Refusing the probe instead
    would have killed the read-only famfs client case, which is what shareable + read-only
    capacity is for.  Traced (r11): in-tree the only consumer of an fsdev dax_device is
    FUSE's backing-device open (fs/fuse/backing.c, S_IFCHR case, `fsdev_dax_from_file()`),
    which takes an fd the userspace server opened on /dev/daxX.Y through `fsdev_open()`, so a
    server opening for write gets -EROFS and a rw mount gets no backing device.  A server
    that opens O_RDONLY still obtains the dax_device, and FUSE's DAX path never checks the
    backing file's f_mode: that is the dax_device-interface gap the changelog names.
19. D15 APPLIED (sysfs commit): `cxl_pci_probe()` remembers `cxl_dcd_supported()` before
    `cxl_event_config()` and calls `cxl_memdev_update_perf()` when it turned DCD off.
    D16 APPLIED (sysfs commit, 9 Dec, on Anisa's go-ahead): a per-partition `dsmas_applied`
    flag set in `cxl_memdev_apply_dsmas()`; `shareable`/`read_only` are hidden until it is set,
    like `qos_class` while it has no value; the flags-only CDAT path also calls
    `cxl_memdev_update_perf()`; the ABI text says the two files appear when the endpoint port
    probes.  `qos_class == CXL_QOS_CLASS_INVALID` was not reused as the signal because it also
    stays INVALID when the QTG DSM answers nothing, when the perf calculation fails and when
    `cxl_qos_class_verify()` finds no matching root decoder, all with the flags known.  The
    cxl_test mock's own CDAT parser sets the flag too (mock commit), without which the ndctl
    suite could not pick the shareable selector.
20. APPLIED (P26).  DAX D17-D21: dax-driver.rst now describes the tag group as holding its
    members (no refcount), one all-or-none dax_region_add_resources() call, the DAX layer asked
    before cxl_rm_tag_group(), a claimed group kept whole (no "DAX device left with no backing
    capacity"), EACCES at open for a uuid write on a non-DC device, plus a paragraph on what a
    forced release / overflow resync means for the DAX layer.
21. PARTLY APPLIED (mock commits).  D26/D30 (plain kzalloc/kfree, freed when an extent
    leaves the mock and in release_dc_ext()), D34's output half (extent list bounded by
    size_out, size_out set), D39 (Release DC fails as a whole on an extent the host does not
    hold).  Also: a forced delete drops the extent from the accepted list, so the host's
    re-read sees it gone (needed by the new test_forced_release).  Dropped in r11 on Anisa's
    call (fixes-squashed.md 10): D23/D25 (handle and count checks in Clear Event Records) and
    the size_in checks of the four DC handlers; input checks guard against the kernel under
    test being wrong, which is what the mock is for.

## E. Test-infrastructure findings (not kernel bugs)

0. (11 Dec, found while preparing r13) The virtme-ng runs of rounds r5-r12 booted a bzImage
   built on 9 Dec and the drivers/dax modules installed on 9 Dec: the install step rebuilt and
   reinstalled only the cxl_test mock's modules (tools/testing/cxl, which carries the cxl
   core), not the tree's own modules nor the image.  CONFIG_DAX=y puts drivers/dax/bus.c in
   the image, and dax_cxl, device_dax, fsdev_dax and kmem are modules, so the dax-side fixes
   made after 9 Dec (P20 rollback, P21 fsdev refusal, the dax side of the forced release,
   the devs[] removal) were compiled by the per-commit loop but not exercised by those runs;
   the cxl side was current.  Fixed for r13 (ndctl-funcs.sh rebuilds bzImage+modules and
   reinstalls everything); the r13 full-suite run is the first since 9 Dec with the dax code
   current.  The cxl-tests QEMU runs used their own freshly built =y kernel and are not
   affected.

- QEMU DCD branch (patches/0001-hw-cxl-carry-extent-tags-...patch): an omitted QMP tag
  crashes QEMU; accepted extents lose their tag so a tag-based release matches nothing; the
  tag-based records it does build carry a null tag; a prescriptive release cannot name extents
  of two tag groups in one chain.  All four are fixed in the patch.
- QEMU exposes one HDM decoder per root port / host bridge, so two regions on one memdev
  cannot be committed; the ndctl cxl_test suite is the place for multi-region-per-device
  cases.
- cxl_dax_region has `suppress_bind_attrs`; the readiness gate can only be tested by unloading
  dax_cxl (ndctl does).
- (r21, the new cxl-tests phases) QEMU's `system_reset` leaves the type3 device in a state the
  rebooted kernel refuses (endpoint probe -6, "Range register decodes outside platform defined
  CXL ranges", "Fallback map 1 range register"), so a host crash with extents still accepted on
  the device cannot be simulated there; the crash-recovery phases were dropped from t6 and the
  ndctl pre_existing test remains the coverage of position 11.
- (r21, the new cxl-tests phases; a doc/code mismatch worth a look for v3, not a v2 blocker) On
  a DC dax_region the `dax_region/seed` attribute reads empty: cxl_dax_region_probe() adds the
  size-0 dax device through devm_create_dev_dax() without setting dax_region->seed, which
  only create_store() sets.  dax-driver.rst calls that probe-time device "the seed device"
  and says to write the tag to its uuid; daxctl's create-device flow (write `create`, read
  `seed`, claim) works, and t8h follows it.  Either register the probe-time device as the
  seed or word the rst as "a size-0 dax device of the region".

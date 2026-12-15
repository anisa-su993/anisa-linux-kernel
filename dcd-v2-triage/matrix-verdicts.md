# Verified feedback matrix: v1 thread (lore 20261104230445.66625-1) vs dcd-cxl-v2 / dcd-dax-v2

Item numbers (S1.., R1.., J1.., A1..) are defined in matrix-items.md.

Legend: VERIFIED = fix present in the v2 code/commit message as described on list.
DIFFERENT = addressed, but not the way the on-list reply said (noted).
WAS NOT APPLIED -> FIXED = absent in dcd-cxl-v2/dcd-dax-v2 as fetched; now squashed into the
named commit on branch claude/sleepy-maxwell-3t8av6 (see fixes-squashed.md).
OPEN = design question still needing a reply.
Reviewers: S=sashiko, R=Richard Cheng, J=Jonathan Cameron, A=Alison Schofield.
Base of both branches: 6628e7d4c6 (Linux 7.4-rc1).

## P01 c7fc53e19b cxl/core: Return endpoint decoder information from region search
- A1 changelog reword -> VERIFIED ("Return the endpoint decoder so that DC extent processing can use it").
- Carries R-b Jonathan, Fan Ni, Dave Jiang, Li Ming, Alison -> keep.
- !! NEW DEFECT -> FIXED (squashed into P01): the commit also edited
  Documentation/ABI/testing/debugfs-driver-habanalabs, changing the contact "osharabi@habana.ai"
  -> "oshareabi@habana.ai" (2 lines), collateral from the tree-wide s/sharab/shareab/ rename
  (A99/J1) that corrupted a real maintainer's address.  The hunk is gone from P01 on the
  delivered branch.  `git diff 6628e7d4c6 dcd-cxl-v2 --stat` listed no other unrelated file.
  (The sashiko sweep of the fetched branch flagged the same hunk.)

## P02 42655f8f32 cxl/port: Add dynamic capacity options to endpoint decoder mode
- J1/A99 shared -> shareable: VERIFIED (cxl_dc_modes[] "dynamic_ram_shareable[_ro]", hdm.c, region.c,
  sysfs-bus-cxl).  `git grep -i sharable` on both branches only hits unrelated fwctl.rst.
- J2/A2 comment: VERIFIED core.h "Type-2 devices have no memdev state, so @mds is NULL for them".
- A3 cxl_dc_mode_parse() static in port.c, not in core.h: VERIFIED (core.h declares only cxl_dc_mode_name()).
- Cover: cxl_dpa_set_part() returns -EINVAL for an unmatched mode (hdm.c:652), mode_store returns
  -ENXIO when DCD disabled.  v2 cover letter must say -EINVAL/-ENXIO accordingly (A95).
- Changelog "Changes" trailer credits Jonathan.  Alison's items (A2/A3) not credited there (optional).

## P03 50958a965e cxl/region: Add dynamic DAX region support
- S1 cxled_dcd_enabled() in cxl_region_attach(): VERIFIED (region.c cxl_region_attach has the DC block:
  DCD check + shareable/read_only match).  store_targetN() no longer checks.  construct_region() still
  checks (auto-assembly) as Anisa said.
- J3/A4 changelog: VERIFIED ("a seed that claims no capacity, as the device has not offered any yet";
  "dax_region reports 0 bytes available").
- J4 `__free(put_device)` in store_targetN: VERIFIED; out: label gone.
- J5 local dpa_part in construct_region(): VERIFIED.
- A5 identical "Interleaving DC not supported" in set_interleave_ways() and construct_region(): VERIFIED.
- A6 kernel-doc order devm_cxl_add_region (@shareable, @read_only after @type): VERIFIED.
- A7 interleave_ways != 1 refused in construct_region() (and set_interleave_ways()), not at dax region
  creation: VERIFIED; devm_cxl_add_dax_region() has no interleave check.
- Also: dax/bus.c delete_store now rejects non-dev_dax children (tag_group/extent devices) -> this hunk is in
  P03? (check per-commit: it belongs with extents; harmless).

## P04 d66ca320bc cxl/mem: Introduce DC event handlers
- S2/J6/A17 staging failure mid-chain: VERIFIED via `chain->discard`; whole chain refused at its closing
  record (`if (chain->discard || stage_pending_extent()) chain->discard = true;`).
  The *other-type-record* abort still processes the interloper as the start of a new chain and any
  later More=1 records of the original chain start another chain; the flag does not cover that, and
  Anisa deliberately did not repeat the point to Alison: the justification, Table 8-229 (chained
  records are contiguous and share one type), is already on the list in her 4 Dec reply to sashiko
  (S3).  Closed 9 Dec, nothing to send.
- J7/A18 forced release -> panic(): VERIFIED in cxl-v2 (`panic("%s: DC capacity forcibly released\n")`).
  dcd-dax-v2 (464764309c) then turns it into: release what is unused, panic only when in use.  Docs updated
  in both.  Mention in reply to Jonathan.
- J8 `if (pl_index != max_extents) continue;`: VERIFIED.
- J9 struct cxl_extent_list_node { struct cxl_extent extent; struct list_head list; }, one kmalloc: VERIFIED.
- J10 long line for cxl_handle_dcd_event_records(mds, &payload->records[i]): VERIFIED.
- J11 <linux/xarray.h> include moved to the patch adding struct cxl_dc_tag_group: VERIFIED (added in P06 41afc9c4c0).
- A8 "Until the host tracks accepted extents, refuse all ... acknowledge all": VERIFIED.
- A9 `(struct cxl_mbox_cmd)` cast: VERIFIED gone from send_one_response() (initialiser). The remaining
  compound-literal assignment in cxl_read_extent_list() is a loop re-init (pre-existing style), fine.
- A10 More-flag comment: VERIFIED verbatim.
- A11 kzalloc-fail fallback `return rc ?: -ENOMEM`: VERIFIED.
- A12 empty Release DC refused: VERIFIED (`if (!cnt && opcode == RELEASE_DC) return 0;` at top, and -ENOMEM in the
  fallback).  Note: returns 0 ("nothing to send"), not an error; cxl_rm_pending relies on that.
- A13 list_count_nodes(): VERIFIED.  A14 list_for_each_entry: VERIFIED.  A16 "nothing more to do": VERIFIED gone.
- A15 other mailbox commands between More-chained response payloads: CLOSED FOR v2 (Anisa, 11 Dec): kept as
  is, spec reading to be settled on the list for v3.  v2 only adds "aborted chain's empty Add response is sent
  under the region read lock so it cannot land inside a teardown's Release DC chain" (P06 change 14).  Unrelated
  mailbox commands (poison list, user ioctls, Get Extent List) can still interleave.  Follow-up reply drafted.
  Anisa's reply said she would check with John Groves.  Still needs a documented answer.
- A19 overflow -> Get DC Extent List: VERIFIED, new patch c494394485 (cxl_dc_resync()).
- A20 unbind with open chain: VERIFIED. cxl_mem_probe() registers devm cxl_drop_dc_chain(); add chain gets an
  empty response, release chain dropped silently.  (The "releases nacked" wording = release chain left for the
  device to retry.)
- A21 comment covers Add response + Release DC: VERIFIED.  A22 spec cite 8.2.10.2.1.6 Table 8-229: VERIFIED.
- A23 draining the DCD log after cxl_dcd_dsmas_missing(): no change (cxl_event_drain_mask() keys on
  cxl_dcd_supported()). Reasoned on list; keep.
- Behaviour note: discard path returns -ENOMEM for the chain -> "dcd event failed: -12" dev_err. Fine.

## P05 20 s watchdog: DROPPED
- VERIFIED no residue: no timeout_work/armed/watchdog/"20 s" in drivers/cxl, drivers/dax, docs, tools/testing/cxl.
- The chain mutex that came with it is now introduced in P12 (566501830c) where the scan becomes the 2nd user.
  (Per-commit grep: chain.lock appears first in 566501830c.)  P04..P11 therefore run the event path without a
  chain mutex -- single-threaded event thread, OK.

## P06 41afc9c4c0 cxl/extent: Handle DC Add Capacity events
- R1/S5 Add response before online, failed online -> Release DC: VERIFIED (cxl_add_pending(): send response,
  then cxl_online_group() per group; discard_chain_groups() if the response fails).
- S6/A28/A35 nr_extents + deferred release: VERIFIED/DIFFERENT. Teardown is synchronous (cxl_rm_tag_group()
  erases members itself), nr_extents is a fixed count, no get/put helpers: the group device's final put_device()
  is the one accounting point.  Say "fixed member count, synchronous teardown" in the reply.
- S7/A30 duplicate or overlapping extents INSIDE ONE CHAIN: WAS NOT APPLIED -> FIXED (squashed into P06).
  As fetched, cxlr_dax_classify_extent() walked only cxl_dc_groups (online groups).  The group being assembled
  (mds->dc_chain.group) and the groups already built for this chain (mds->dc_chain.tag_groups) were not
  consulted, so a chain [T:e1, T:e2 inside e1] or [T1:e1, T2:e2 overlapping e1] passed validation and both
  ranges went out in the Add response.  A device refuses that response (Invalid PA, 8.2.10.9.9.3) and the host
  then dropped every group of the chain, valid ones included.  Now: tag_group_classify_extent() is applied to
  the chain's own groups first, then to the region's online groups (the overlap case is refused silently, as in
  v2; only the duplicate logs).  P06 changelog item 15 added.  The ndctl mock also refuses an Add response that
  repeats accepted DPA (squashed into the mock commit) and ndctl test_reject_chain_duplicate covers both
  shapes (fails on the fetched branch, passes on the delivered one).
  Also S10/A32 (group spanning two regions) VERIFIED fixed via tag_group_insert_extent() cxlr_dax check.
- S8 device_lock(&cxlmd->dev) around cxl_dpa_to_region(): VERIFIED for the event path (handle_dcd_chain_event()
  guard(device)) and resync.  The existing-extent scan (__cxl_process_extent_list) does not hold it; it relies
  on cxl_rwsem.region + the pinned cxlr_dax->cxled, and since r17 holds cxl_memdev_rwsem across the read with a
  cxlmd->cxlds check, so the memdev's driver state cannot be freed mid-scan (admin detach mid-probe + memdev
  removal).  Defensible (port teardown detaches decoders under the region write lock before cxlmd->endpoint is
  cleared); flag to sashiko sweep.
- S9 UAF of dc_extent->cxled / mds vs unbind: VERIFIED/DIFFERENT. cxl_dax_region holds references on its
  decoder and its memdev (r17; before r17 only the decoder, which left point 2 open: an admin detach drops the
  region lock before the region driver release, a concurrent memdev removal early-returns from
  __cxl_decoder_detach() and frees mds under the teardown).  Lookups go through the host-wide list; the
  teardown's Release DC and the scan use mds only under cxl_memdev_rwsem with a cxlmd->cxlds check, as the
  memdev ioctls do.
- A25/A26 changelog: VERIFIED ("Add Dynamic Capacity Response"; no this/previous/subsequent commit).
- A27 cxl_ prefixes: VERIFIED (cxl_online_tag_group, cxl_rm_tag_group, cxl_send_group_release, is_cxl_dc_extent,
  struct cxl_dc_extent; discard_tag_group gone).
- A29 zero-length/wrapped extent refused here: VERIFIED (r19).  cxl_validate_extent() in P05 refuses
  `!length || start_dpa + length - 1 < start_dpa` with -EINVAL and "invalid length (firmware bug)" before the
  region lookup.  Until r18 only the `end < start` clause of the decoder containment check did it (see A44).
- A31 cxlr_add_extent -> tag_group_insert_extent(): VERIFIED.
- A33 'Release flush' comment: n/a now; the function is cxl_flush_rm_tag_group() (Alison's own name, A65).  r21: that function is gone too (the chain is handled in cxl_rm_pending()); the reply says so.
- A34 invalidate_memregion return in teardown: VERIFIED documented as "teardown cannot be refused" in
  cxl_dax_region_release_groups() + changelog + rst.
- A36 seq_num = group_cnt (dense 0..n-1), no -1 on u16: VERIFIED.
- A38 gate adds on unbound dax_region in THIS patch: PARTIAL (unchanged). The extents_scanned gate (-EBUSY)
  arrives in P12 (566501830c), not P06, because it keys off the completed scan.  Between P06 and P12 an Add can
  online extent devices under a dax_region with no driver bound.  Harmless in the CXL-only series (nothing
  consumes the extents) but it is what Alison asked for; the reply should say why it waits for the scan patch.
  cxl-tests t10 covers the gate on the complete stack.
- A39 comment ahead of code: n/a, the comment is gone with the per-region untagged device it described
  (P06 Changes 5); it is in no v2 commit (r19 audit; the line used to say it moved to P12 with its code).
- A40 kernel-doc layout (members first, then description): VERIFIED for struct cxl_dc_extent and cxl_dc_tag_group.
- A37 re-offer dropped as duplicate: VERIFIED (CXL_EXT_DUPLICATE -> -EEXIST; ndctl test_reject_duplicate).

## P07 db86e459cf cxl/mem: Drop misaligned DCD extent groups
- A41 Reviewed-by Alison: dropped in r16 (the alignment check she reviewed was rewritten; the reply says
  so and asks for another look, Anisa's decision of 14 Dec); the "alloc_dax_region() with PMD_SIZE" comment is gone with the gate (r19 audit; the
  line used to say both were present).

## P08 de2bc6f0bd cxl/extent: Validate DC extents against their partition
- A42 changelog: VERIFIED.  A43 `dev = mds->cxlds.dev`: VERIFIED.  A44 length 0 explicit: **FIXED in r19** (was INACCURATE, found 12 Dec: cxl_validate_extent() in P05 had no length test; a zero-length extent was rejected by the `end < start` clause of the decoder containment check, "not fully in ED", and with start_dpa 0 only by range_contains() itself, Alison's exact case, while the reply draft claimed an explicit check).  Now P05's cxl_validate_extent() reads `u64 length = le64_to_cpu(extent->length)` and, before cxl_dpa_to_region(), refuses `!length || start_dpa + length - 1 < start_dpa` with -EINVAL and "DC extent DPA %#llx length %#llx (%pU): invalid length (firmware bug)"; the containment check keeps only `!range_contains()`.  P10's cxl_resolve_extent() is unchanged (Anisa, 12 Dec: P05 only).  Reply rewritten from the code; P05 item 11 reworded.
- A45 single partition lookup via cxlds->part[cxled->part]: VERIFIED; cxl_extent_dc_partition() gone.

## P09 23d0997523 cxl/mem: Enforce tag-group semantics
- A46-A49 changelog (no "previous commits", Table 8-230 "carries 0" (the reply used to misquote it as "shall
  be 0"; fixed in the r19 audit), "Tag uniqueness is enforced separately"):
  VERIFIED.  A50-A53: cxl_check_group_partition()/cxl_check_group_seq()/cxl_group_is_shareable() gone; one
  comparison of shared_extn_seq against position: VERIFIED.

## P10 07891867cd cxl/extent: Enforce cross-region tag uniqueness
- S10 two-region tag group: VERIFIED (tag_group_insert_extent() refuses a differing cxlr_dax).
- A54 changelog: VERIFIED.  A55 @grp: VERIFIED none left.  A56 already_committed: VERIFIED gone;
  register_tag_group() checks under the list lock at online.  A57 unregister at teardown: VERIFIED
  (unregister_tag_group() in cxl_rm_tag_group()).  A58 "host policy, not a spec rule": VERIFIED at r19; r21 states the rule as the host's without a claim about the spec, and refuses a repeated tag in the Add response (cxl_tag_online() in cxl_build_tag_group()); the reply follows.
- Behaviour change to state in reply (r19; reversed in r21, where a repeated tag is refused in the
  response again): a repeated tag is now accepted in the response and then released
  (because the response precedes online), not left out of the response.

## P11 84ca060427 cxl/extent: Handle DC Release Capacity events
- S11/A60 end < start (length 0 / wrap) in cxl_resolve_extent(): WAS NOT APPLIED -> FIXED (squashed into P11).
  Precise behaviour as fetched: a zero-length record AT an owned extent's start fails range_overlaps() and was
  acknowledged to the device as untracked (harmless, but echoes a malformed record back in the Release DC); one
  STRICTLY INSIDE an owned extent passes range_overlaps() and range_contains() and released the whole group.
  Confirmed with the mock: ndctl test_zero_length_release releases the group on the fetched branch and holds it
  on the delivered one.  Now a zero-length or wrapped range returns -EINVAL and cxl_rm_pending() holds it with
  "names no owned extent; holding for retry".  P11 changelog item 4 added.  Qualification (r19 reply audit): the
  check is `end < start` only, so a zero length AT DPA 0 (end = ULLONG_MAX) is not caught by it; it is -EINVAL
  while the memdev holds any extent (straddles everything) and acknowledged as untracked otherwise.  r19 added
  `!length ||` to cxl_validate_extent() only (Anisa, 12 Dec); whether cxl_resolve_extent() gets it too is
  open-items.md B.22.  r20 (Anisa, 14 Dec): it does (`!length || dpa_range.end < dpa_range.start`), so the
  answer "a zero-length or wrapped record" holds again.
- S12 start in a gap but end overlapping owned capacity: VERIFIED (range_overlaps over all groups of the memdev
  -> -EINVAL held).
- S13 deferred xa_erase / unpinned group: VERIFIED (synchronous teardown; lookup under cxl_rwsem.region read
  excludes the teardown's write lock).
- S14/R2/A61 -ENXIO during teardown acks prematurely: VERIFIED fixed: cxl_resolve_extent() finds groups on the
  host-wide list; cxl_rm_pending() holds cxl_rwsem.region for read; teardown releases under the write lock.
  R2 (Richard) has had NO on-list reply yet -> reply needed.
- A59 changelog mentions held groups on cache-inval failure: VERIFIED for that half; the in-use (-EBUSY)
  hold is not in P11's changelog, which defers that check to the DAX series (the reply overstated it;
  fixed in the r19 audit).  A62 RCU comment: VERIFIED gone.
- A63 2-region lookup: VERIFIED (memdev-wide walk).  A65 renames: VERIFIED (cxl_send_group_release,
  cxl_queue_group_release, cxl_flush_rm_tag_group, cxl_rm_tag_group); r21 removes the middle two
  (fixes-squashed.md 16); the reply says the flush step is gone and that the queue step is the
  static stage_group_release(), queue only, kept under that name (Anisa, 14 Dec: "keep the code
  as is").
- A64 cache-invalidation policy: DECIDED in v2: dax_region probe of a DC region fails on a host without
  cpu_cache_has_invalidate_memregion() (unless CXL_REGION_INVALIDATION_TEST); region teardown still releases.
  Documented in cxl-driver.rst.  Needs the reply to state the policy.
- A66 one Release DC per group vs one for the chain: one command per chain kept; APPLIED 10 Dec (a)+(b):
  the response is allocated before any group is torn down (the only host-side failure, -ENOMEM, can no
  longer strike after a teardown; a chain whose response cannot be allocated is dropped untouched) and a
  command the device refuses is reported at error level, one line with the number of extents stranded
  (fixes-squashed.md 9; r11 reduced the per-extent report to that line, 10).  Per-group commands were not taken: they do not change the order of events and
  cost N+1 mailbox commands.  Reply rewritten accordingly.

## P12 566501830c cxl/region: Read existing extents on cxl_dax region probe
- S15/A73 tag group recovered whole: VERIFIED (extract_tag_group() pulls the rest of the group from `outside`);
  partial-overlap extent is released whole with its group (cxl_validate_extent !range_contains -> existing ->
  cxl_release_recovered()).  Failed release is dev_err (A73 second half; cxl_release_recovered(): "failed to release recovered extents (%d); capacity stays assigned to the host"): VERIFIED, the line used to say dev_warn (r19 reply audit).
- S16/A70 cxl_release_recovered() releasing onlined DPA: by construction a recovered extent cannot duplicate
  an online extent of the same region (unbind returned every group; adds are gated until the scan ends), and
  other regions' groups are only reached through a region-spanning tag which no region can hold online.
  Say so in the reply.  r21: `cxl_tag_online()` is checked first in cxl_build_tag_group(), and a recovered group
  refused with -EBUSY/-EEXIST is dropped with a dev_err, not released, so the sweep's #21 (tag reuse after a
  failed Release DC) ends there too; the reply's second sentence states it.
- S17/A68/A69 detach race: VERIFIED (region+dpa read locks held from list read through online; decoder is
  cxlr_dax->cxled with a reference; `cxled->cxld.region != cxlr` -> -ENXIO).
- S18 end<start in cxl_read_extent_list(): handled downstream by cxl_validate_extent() for recovered extents
  (released); an `outside` extent that shares a tag with a recovered one is pulled in by extract_tag_group()
  and goes through the same path, the rest are dropped unread (r19 reply audit).
- A67 subject "when the dax region probes": VERIFIED.  A71 %u: VERIFIED.  A72 stray space: VERIFIED none.
  A74 LIST_HEAD(recovered): VERIFIED.  A76 cxled check: VERIFIED simplified.  A77 failed scan fails probe:
  VERIFIED.  A78 probe failure returns extents: VERIFIED (devres action registered before the scan).
- A75/A19: overflow patch: VERIFIED.
- Squash note: P12 now also carries the lockdep_assert_held(&chain->lock) in cxlr_dax_classify_extent(), since
  the chain lock it asserts is introduced here (the classify change itself lives in P06).

## P13 f4261213b6 cxl/mem: Trace Dynamic capacity Event Record
- A79 "dynamic capacity changes": VERIFIED. A80 DCER: VERIFIED. A81 "Region configuration updated": VERIFIED.
- A82 host_id dropped: VERIFIED. A83 flags byte traced: VERIFIED. A84 names = shared_extn_seq everywhere: VERIFIED.
  (nit: printk uses %d for u16 shared_extn_seq / u8 updated_region_index; harmless.)

## P14 fed1035b12 Documentation/cxl: Document DCD extent handling
- A85 per-tag-group validation: VERIFIED. A86 watchdog text gone: VERIFIED. A87 no function/file names:
  VERIFIED (only cxl_region, dax_region, tag_groupX.Y, extentX.Y, PMD_SIZE). A88 no Recovery section
  reference: VERIFIED. A89 "Release Dynamic Capacity command": VERIFIED. A90 policy stated for teardown,
  device release and bind: VERIFIED. A91 re-claimed: VERIFIED gone.

## Cover letter (to be written for v2)
- A92 DCD blurb; A94 'dynamic_ram'; A95 -EINVAL vs -ENXIO (see P02); A96 directory layout; A98 author/S-o-b:
  VERIFIED all 30 commits have Author anisa.su@samsung.com or Ira, CLOSED (v2 goes out from the samsung
  address); A99 shareable: VERIFIED.
- A93 testing: DONE in r13.  The two cxl_test mock commits and the four cxl sysfs commits moved into the CXL
  half (positions 15-20), the mock enables DCD for its own memdevs, and ndctl branch ndctl-part-1 carries
  the 18 extent-only tests (open-items.md B.9, fixes-squashed.md 11).
- A97 sysfs attribute name: DONE in r13: the attribute is shared_extn_seq like the struct and trace fields
  (commit "Expose dc_extent information in sysfs", now position 16 of the CXL half; libcxl reads the new name).

## dcd-dax-v2 observations (not reviewed on list yet)
- Forced Capacity Release now goes through cxl_rm_pending() (`forced` flag) and panics only on -EBUSY from the
  dax layer; cxl_dc_resync() does the same for unlisted groups.  Consistent with Jonathan's "don't ignore" ask.
- maturity-map moves DCD to [1]; fine.
- .github/workflows/ndctl-test.yml (fe11feccc8) is CI glue; drop before posting.
- Mock commit fab680e613 now refuses an Add DC Response that names DPA already accepted (Invalid PA per
  8.2.10.9.9.3, as QEMU does), so the mock catches a host that double-reports; squashed as test fidelity for S7.

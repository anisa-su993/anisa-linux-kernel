# DCD CXL series v2: review triage, fixes, tests

Scope: every comment on the v1 thread (lore 20261104230445.66625-1-anisa.su@samsung.com:
sashiko bot, Richard Cheng, Jonathan Cameron, Alison Schofield), checked against the
dcd-cxl-v2 and dcd-dax-v2 branches and the ndctl dcd-v8 suite; a fresh sashiko sweep of both
branches; per-commit builds; the ndctl and cxl-tests DCD suites; tests for the bugs found.

**Handing over?  HANDOFF.md has the state, the to-do list and the rules; pipeline/ has the scripts.**

## What is on this branch

`claude/sleepy-maxwell-3t8av6` = dcd-cxl-v2 (14) + dcd-dax-v2 (16) rebuilt on 6628e7d4c6
(7.4-rc1) with every fix folded into the commit it belongs to, no fixup commits.  Authorship,
dates and sign-offs are untouched; 25 of the 29 commits differ from the fetched branches
(fixes-squashed.md lists each hunk and the "Changes" item it got; since r20 positions 15-29,
never posted, carry no Changes section).  Since r13 (11 Dec) the
order is: the CXL half is commits 1-20 (the 14 of dcd-cxl-v2, then the four cxl sysfs commits
and the two cxl_test mock commits that used to sit in the DAX half; tag cxl-half-r20), the DAX
half 21-29, the mock enabling DCD for its own memdevs until commit 29 enables it for every
device; the fetched .github workflow commit is out of the series since r20 and sits on the dev
branch only.  Since 12 Dec this directory is committed as the last commit of the dev branch only.
Base-to-tip the delivered branch (tag squashed-r20, 14 Dec: r16 plus the dax region holding its
memdev for Sashiko's S9, the changelog audit's message and documentation corrections, the
tag-group length check, the explicit extent-length check and the Sashiko r17 run's fixes,
fixes-squashed.md 14-15) differs from dcd-dax-v2 in 19 files:
Documentation/ABI/testing/{debugfs-driver-habanalabs,sysfs-bus-cxl,sysfs-bus-dax}, the
cxl-driver and dax-driver rst files, drivers/cxl/{mem,pci}.c, drivers/cxl/cxl.h,
drivers/cxl/core/{cdat.c,core.h,extent.c,mbox.c,memdev.c,region_dax.c}, drivers/dax/{bus,cxl,
fsdev}.c, include/cxl/cxl.h and tools/testing/cxl/test/{cxl,mem}.c.  The committer identity on
every commit is Anisa's own.

Since 11 Dec, origin's `dcd-cxl-v2` is the CXL half of the series, the 20 commits
11cf855c0b..dd00003f07 (= tag cxl-half-r20), and origin's `dcd-dax-v2` is the DAX half on top
of it, commits 21-29 (tip 1c4094943e = squashed-r20; claude/sleepy-maxwell-3t8av6 is that plus
the .github workflow commit and one commit holding this directory).  Both
replaced the branches the triage started from: dcd-cxl-v2 was 14 commits (tip fed1035b12) and
dcd-dax-v2 16 (tip fe11feccc8, kept locally as tag dcd-dax-v2-fetched; the old dcd-cxl-v2 is its
first 14 commits).  Everywhere else in these reports "dcd-cxl-v2" and "dcd-dax-v2" mean those
old branches, the ones the v1 items were checked against and the squash pipeline rebuilds from.

## Headlines

1. Three things the v2 changelogs said were fixed were not, and are now (squashed):
   - a duplicate or overlapping extent *inside one More-chain* was not caught (S7/A30, P06);
   - a zero-length Release record released the whole group (S11/A60, P11);
   - P01 carried a stray edit of a habanalabs maintainer's e-mail address (from the
     sharab->shareab rename).
   Plus from the fresh sweep: W=1 kernel-doc warnings in dax/bus.c (P15/P16/P17), and the
   tagged-claim rollback leaving stale mappingN devices (P20).  The cxl_test mock now refuses
   an Add response that overlaps accepted capacity, like real devices, so the first bug is
   reproducible: the new ndctl tests fail on the fetched branch and pass on this one.
2. Round 5 (9 Dec, Anisa's "Apply D 13-18, fix 20 and 21", "D15: add the fix"), all
   squashed (fixes-squashed.md 8):
   - a Forced Capacity Release is no longer answered or deferred: its records are dropped and
     the host re-reads the extent list, as after a log overflow, gives up every group with a
     member the device no longer lists without a response, returns the still-listed siblings
     with a Release DC, and panics only if the DAX layer refuses with -EBUSY (capacity in use);
     the overflow resync drops an open chain first and no longer stops at the first error;
   - P07's alignment check judges the HPA the dax region maps rather than the DPA, inside
     cxl_validate_extent() since r11 (Alison's Reviewed-by predates this; the reply asks
     whether it stands);
   - the DC event log is read after the fatal/failure/warning/info logs, and the DC-chain
     devres action is registered late in cxl_mem_probe() so a retried probe does not abort a
     chain in flight;
   - fsdev_open() refuses writable opens of read-only capacity, like dax_open();
   - dynamic_ram_1 visibility is refreshed when cxl_event_config() turns DCD off (D15), and
     shareable/read_only are absent until the partition's DSMAS entry has been applied, like
     qos_class, instead of reading 0 (D16, applied on Anisa's go-ahead, 9 Dec; the cxl_test
     mock's stand-in CDAT parser marks the flags applied too, which the ndctl suite caught);
   - dax-driver.rst and the cxl_test mock are brought in line with the code (D17-D21,
     D26/D30/D39, D34's output bounding; D23/D25 and the mock's input checks were dropped
     again in r11, see 4).
3. Round 6 (10 Dec, Anisa's "stick with a + b" on A66), squashed into P11/P14/P16
   (fixes-squashed.md 9): a release chain's Release DC is allocated before any of its groups
   is torn down, so the host cannot fail the command itself once capacity is gone, and a
   command the device refuses is reported at error level (since r11 one line with the number
   of extents stranded); one command per chain is kept (per-group commands would not change
   the order of events and cost N+1 mailbox commands).  The A66 reply is rewritten to say so.
4. Round 7 (10 Dec, the line-count review, loc-review.md; Anisa: "just B and C", cut A
   declined, then eight items to justify, change or drop; fixes-squashed.md 10): eleven long
   comments trimmed; the mock's input checks (D23/D25, D34's size_in half) and the in-chain
   overlap warning dropped; the group->devs preallocation dropped (the forced path panics on
   any failure anyway; r12 words the P16 changelog and both rst files accordingly); the
   alignment check moved into cxl_validate_extent() with the separate gate deleted; the
   per-extent failure report replaced by one dev_err per failed command; the devres block
   moved out of the suspend comment; a wrong 9.13.3 citation for "a release of any member
   releases the group" removed; the fsdev_open() fix traced through FUSE's backing-device
   open and kept; the zero-length release and in-chain overlap checks kept with their
   justifications.  Kernel side is now +246 lines over dcd-dax-v2 (was +348).  r12 also sets
   the committer identity of all 30 commits to Anisa's own.
5. Round 8 (11 Dec, Anisa's A93/A97/A98/A15 decisions; fixes-squashed.md 11): the series is
   reordered so the CXL half stands on its own and can be tested: the four cxl sysfs commits
   and the two cxl_test mock commits follow the 14 of dcd-cxl-v2 (positions 15-20, tag
   cxl-half-r13), and the mock enables DCD for its own memdevs until commit 29 enables it for
   every device (the hunk is added in 20 and removed in 29; the tip tree is r12's apart from
   A97).  The sysfs attribute is `shared_extn_seq`, like the struct field and the trace event.
   ndctl: branch ndctl-part-1 (pushed to github.com/anisa-su993/anisa-ndctl, 11 Dec; also
   patches/ndctl-extents/) holds the extent-only tests, 18 of
   dcd-v8's 36, nothing that needs a DAX device or a forced release; dcd-v8 gets the libcxl
   path fix (patches/0003).  Found on the way: the virtme runs of r5-r12 booted a 9 Dec
   image and 9 Dec dax modules (open-items.md E.0); fixed, and r13 is run with everything
   rebuilt.
6. Everything else reviewers asked for is in v2 (matrix-verdicts.md, 99 items), with these
   list-vs-code mismatches to clear up in the replies (open-items.md A): Richard's Release-DC
   retry idea (no retry; the failure is now logged at error level with the group's tag);
   plus A38 (dax gate lives in P12, not P06), which only needs a reply (open-items.md B).
7. The four open decisions were taken on 11 Dec (round 8): A15 kept as is for v2 and left
   to the list for v3; A93 done, the mock and the cxl sysfs commits now end the CXL half
   and the mock enables DCD for itself (r13); A97 done, the attribute is `shared_extn_seq`;
   A98 closed (samsung From: address).  No `[decide]` note remains in the replies.
8. The sweep found 26 (CXL) + 41 (DAX) items; the ones worth a v2 change are applied
   (open-items.md D, items 13-21; the mock input checks were applied and then dropped on
   Anisa's call), the rest are triaged in sashiko-sweep.md.
9. Builds: all 30 commits of r13 build individually in the new order, cxl_test included, no
   compiler or kernel-doc warnings in the series' files; checkpatch leaves one CHECK (the Add
   Capacity commit) and one WARNING + 3 CHECKs (the trace commit), all cosmetic
   (build-and-tests.md).
10. Tests: ndctl cxl-dcd.sh passes in full (36 test functions) on squashed-r13 with the image
   and every module freshly built, and the 18-test extent-only suite passes on the CXL half
   alone (tag cxl-half-r13); cxl-tests DCD suites t1-t6, t8, t9 pass (126 checks) with the
   patched QEMU.
   New ndctl tests: test_reject_chain_duplicate, test_zero_length_release,
   test_group_spanning_regions (patches/0001-cxl-test-...), test_log_overflow_group,
   test_forced_release (patches/0002-cxl-test-...); cxl-tests t9 rewritten for two memdevs,
   t8 reordered for the v2 whole-group release semantics, harness moved to the v2 sysfs ABI
   (tests-added.md).  Two QEMU DCD-model bugs surfaced on the way (omitted QMP tag crashes
   QEMU; accepted extents lose their tag so tag-based release is a no-op):
   patches/0001-hw-cxl-*.patch.

11. Round 9 (11 Dec, later): r14.  Anisa asked for the lock comment in P04's
   handle_dcd_chain_event() to say what happens rather than who does it; it now reads "The DC
   event chain is cleaned up under this lock if the memdev driver is detached
   (cxl_drop_dc_chain())".  The tree differs from r13 by those four lines only, every message is
   identical, commits 1-3 keep their SHAs; tags squashed-r14 (ff6bffc17d) and cxl-half-r14
   (94fad1fbd1); both branches re-pushed.  The r13 test results stand (no code change); P04 and
   the two tips were rebuilt (logs/percommit-summary-squashed-r14.txt).  On the ndctl side,
   two of Anisa's follow-ups were folded into Ira's commits on her request (fixes-squashed.md 11),
   ndctl-part-1 is 5 commits, each builds on its own (logs/ndctl-part-1-percommit.txt), and the
   patches/ndctl-extents/ set was regenerated.
   r15 made the comment say why the lock is taken (an Add or Release chain must not race the
   memdev driver's unbind, which tears down the endpoint and drops the open chain).  r16, on
   Anisa's decisions (drop, drop, add, yes): Alison's Reviewed-by dropped from P06 (the alignment
   check she reviewed was rewritten), the mock's overlap refusal added as Changes item 3 of P20,
   Dave Jiang's Reviewed-by dropped from the ndctl partition-mode commit (ndctl-part-1 tip
   6c8626d), and dcd-dax-v2 pushed as the DAX half on top of dcd-cxl-v2.  Tags squashed-r16
   (6679a2997c) and cxl-half-r16 (e98e6c4273); the r16 tree equals r15's.  Build check of
   P04-P06 and both tips: logs/percommit-summary-squashed-r16.txt.

12. Round 10 (12 Dec): r17.  Sashiko's S9 (a region teardown reaching freed memdev state after
   an admin detach raced a memdev removal) is closed the way pmem does it: the dax region holds a
   reference on its memdev next to the decoder's, and the teardown's Release DC and the
   existing-extent scan use the memdev's driver state only under cxl_memdev_rwsem with a
   cxlmd->cxlds check (pin-memdev.diff; fixes-squashed.md 14; sashiko.md S8/S9 rewritten).
   Every Changes section of the 30 commits was then audited against the code
   (changelog-audit-r17.md): no item documents a change that does not exist; the imprecise
   wordings and the undocumented changes it found are folded in, plus three documentation fixes
   (P14's recovery paragraph, P18's ABI version and file names, P26's uuid ABI entry).  Tags
   squashed-r17 (4bc73e3ced) and cxl-half-r17 (3408b0ab82); only commit 1 keeps its r13 SHA now
   (P02 and P03 messages changed).  r18, on Anisa's "add the quick check": P05 refuses a tag group
   of more than 65536 extents, the most the u16 seq_num can number (sweep #9).  Tags squashed-r18
   (afc433ab6e) and cxl-half-r18 (c2a4737f91).  Verification: build-and-tests.md (r17 and r18
   rows) and sashiko-sweep.md (the r17 run; r18 differs by the one hunk).
   r19 (12 Dec, later; Alison's A44): cxl_validate_extent() in P05 refuses a zero or wrapping
   length in its own right, with its own message, before the region lookup; until then only the
   `end < start` clause of the decoder containment check caught it, while P05's item 11 and the
   A44 reply draft claimed an explicit check (matrix-verdicts.md A44 was wrongly VERIFIED, the
   finding behind HANDOFF.md's to-do 2).  Tags squashed-r19 (991ec73090) and cxl-half-r19
   (be2a87c49e); the tree differs from r18 by one hunk in extent.c (fixes-squashed.md 14, r19
   paragraph; logs/range-diff-r18-r19.txt).
   r20 (14 Dec; Anisa's decisions on the Sashiko r17 run, sashiko-triage-r19.md): the memdev
   lock around the pci.c sysfs refresh (CXL #27), a resync when a forced chain is dropped
   (DAX #5), uuid_store() refusing a device delete_store() invalidated (DAX #15), the two DCD
   response commands refused on the RAW path (DAX #18), kvzalloc for the response payloads,
   a message when a region without cache invalidation refuses to probe, cxlr->shareable in
   dc_extent_visible(), the __cxl_dc_resize() return through a pointer (D11), the mock's per-tag
   offer-order check and More-flag handling (D35, D37), three rst clarifications, the uuid ABI
   date, and B.22 (`!length ||` in cxl_resolve_extent()).  Declined: CXL #19/#20, #21; DAX #19
   deferred.  The .github commit leaves the series and the DAX half's Changes sections go
   (logs/changes-dax-half-r19.txt).  Tags squashed-r20 (1c4094943e, 29 commits) and
   cxl-half-r20 (dd00003f07); 8 files, +144/-88 against r19 (fixes-squashed.md 15,
   logs/range-diff-r19-r20.txt).  Verification: build-and-tests.md r20 rows (per-commit 29/29,
   the three ndctl suites, and the QEMU cxl-tests suites re-run on the tip, 126/126;
   logs/cxl-tests/r20/, logs/verify-r20-report.md).
   r21 (14 Dec, later; Anisa: "do everything marked worth fixing before v2" on the open-list
   walkthrough, plus #15, D3 and the uncalled exports): a repeated tag is refused in the Add
   response (position 9, rst 14); the release chain resolves all records, asks the dax layer
   first (22), invalidates once per region and then removes the groups (10; the two flush
   helpers are gone); a recovered group that repeats held capacity is dropped (11); rst #26;
   mock D33 (20); the uuid changelog's align sentence (26); dax_region_add_resource() and
   dax_region_rm_resource() are not exported, not declared (21, 22).  Tags squashed-r21
   (90ff7c98b3) and cxl-half-r21 (8749fdea6d); 8 files, +168/-161 against r20
   (fixes-squashed.md 16, logs/range-diff-r20-r21.txt).  Verification: build-and-tests.md r21
   rows (logs/verify-r21-report.md).
   r21b (14 Dec, later still): one paragraph of position 10's message reworded at Anisa's
   request (the DAX in-use check "is added separately"); tags squashed-r21b (e42d530279) and
   cxl-half-r21b (0d690e72b3), trees identical to r21.  r21c: the comment above the dax-notify
   loop in cxl_rm_pending() reworded at Anisa's request ("Capacity in use cannot be released;
   wait for device to retry"), position 22 only; squashed-r21c (9d9cf78dfa), the CXL half
   unchanged.  r21d: messages only (one space after a period in all 29, position 11's second
   paragraph cut to one sentence and its title "Read existing extents on cxl_dax region probe");
   squashed-r21d (c1290e0cf1), cxl-half-r21d (66b3297ea7), trees identical to r21c.  r21e: the
   one-region rule for a tag group is stated as a Linux choice in the two comments, the rst and
   three messages (positions 5, 8, 11, 14); squashed-r21e (095b8dec59), cxl-half-r21e
   (64e9c49fa4).  r21f: the group that spans two regions is refused with a ratelimited
   warning naming both dax regions (position 5); squashed-r21f (e01d6232a2), cxl-half-r21f
   (753e3edf63).  r21g: cxl-driver.rst gained a "Recovering Extents" section (A88), position
   14 only; squashed-r21g (24aa4d9f1b), cxl-half-r21g (e9f1fed323).  r21h: a CONFIG_CXL_REGION=n
   stub for cxl_region_invalidate_memregion() in core.h, position 10 (Sashiko r21f CXL #13, a
   build break confirmed by compile); squashed-r21h (493d79254e), cxl-half-r21h (81f5a412ac);
   sashiko-triage-r21f.md holds the rest of that run.  r21i: position 4's Changes item 1
   credited "(me)"; squashed-r21i (d57e684fdd), cxl-half-r21i (61345c80ff), trees as r21h.
   r21j: position 4's Changes item 6 reworded as the consolidation of the empty Release DC
   check (Alison's A12); squashed-r21j (864b4c3716), cxl-half-r21j (b1e1a1dd3d), trees as r21h.
   r21k: position 13's Changes item 2 dropped (the commit is new in v2); squashed-r21k
   (1b6c73f8a7), cxl-half-r21k (1db0b490b1), trees as r21h.  Anisa's r21f triage answers are
   recorded in sashiko-triage-r21f.md.  r21l: the five small r21f items applied at positions 9, 15
   and 20 (one tag warning, pci.c comment, mock statics and cxl_configure_dcd() failure, position
   20 message), no Changes items; squashed-r21l (9e9381633d), cxl-half-r21l (142e4e6fac); W=1,
   checkpatch, mock build and the ndctl extent suite verified (build-and-tests.md).
   r22: the series rebased onto v7.4-rc7 (no conflicts, same diff), pushed by Anisa; squashed-r22
   (e3fcb07c54), cxl-half-r22 (2cfdef7826).  ndctl: dcd-v2-tests replaced by ndctl-part-2 (=
   ndctl-part-1 + daxctl --uuid + the DAX device tests), both branches rebased onto upstream
   pending (LIBCXL_14 for the series' symbols); see HANDOFF.md.
   cxl-tests also gained t10 (9403761):
   responses split across the 256-byte mailbox payload and recovery after a guest reboot, with
   three QEMU changes on qemu-anisa dcd-v2-tests (61f6bd5, 70ef9f9); build-and-tests.md r21g run.
   Earlier, cxl-tests gained the crash-recovery,
   DAX-held-release and Add-response-refusal phases (89d4c7c, patches/cxl-tests-r21-new-suites.patch);
   all pass (build-and-tests.md, r21 run).

## Files

| File | What |
|---|---|
| replies/richard-cheng.md, jonathan-cameron.md, alison-schofield.md, sashiko.md | draft replies per reviewer, one section per original mail, in mailing-list form: the reviewer's text quoted with `> ` and trimmed, Anisa's answer under each passage; `[decide]` marks the spots that need Anisa's call, `[A38]`-style lines carry the matrix item id (strip before sending), `[no draft answer yet: ...]` marks an ask with no answer drafted |
| matrix-items.md | every review item (S/R/J/A numbering) with the exact ask |
| matrix-verdicts.md | verdict per item against the v2 code: VERIFIED / FIXED / PARTIAL / OPEN / WAS NOT APPLIED |
| fixes-squashed.md | the fixes folded into the series, which commit, why, how tested |
| open-items.md | A: said-on-list-but-not-in-code; B: open discussions; C: cover-letter notes; D: new from the sweep; E: test-infrastructure findings |
| sashiko-sweep.md | the fresh sashiko run on both branches, every finding with a disposition |
| sashiko-triage-r19.md | triage of the Sashiko r17 run's Mediums, easy ones and 26 "new" findings against r19 (agent's reading, two Mediums spot-checked); the header lists what r20 applied and what Anisa declined |
| replies-audit-r19.md | the reply drafts checked claim by claim against the r19 code (201 claims, 20 corrected); evidence in logs/audit-replies-r19/ |
| build-and-tests.md | per-commit build table, checkpatch/kernel-doc, ndctl and cxl-tests results |
| tests-added.md | the new tests, what each asserts, before/after results |
| loc-review.md | every change against dcd-dax-v2 justified from a maintainer's view, what could be cut, and Anisa's decisions with the r12 result (10 Dec) |
| patches/ | ndctl dcd-v8 (three patches: two test commits, the libcxl `shared_extn_seq` path), ndctl-extents/ (the five commits of the extent-only branch ndctl-part-1), cxl-tests, and QEMU (dcd-tests branch) patches, authored as Anisa (the extent test commit as Ira with Anisa Co-developed-by), adjust before posting |
| logs/ | per-commit summaries, ndctl runs (before/after, r5-r13; the two *-stalemods logs are the r13 run that still booted the 9 Dec image), sashiko output, cxl-tests TAP and dmesg (r5 era at the top level, the r20 re-run in cxl-tests/r20/), the r20 verification report |

## How the branch was built

`squash-fixes3.sh` (in the session scratch, described in fixes-squashed.md): cherry-pick each
dcd-dax-v2 commit onto 6628e7d4c6 in the r13 order (1-14, 22-25, 27, 28, 15-21, 26, 29, 30 of
dcd-dax-v2); at P01 drop the habanalabs hunk; at P04, P06, P07,
P11-P17, P20, P21, the sysfs commit, the tag-group sysfs commit, P26 and both mock commits
apply a scripted edit and amend, appending a numbered "Changes" item (a "Changes" section is
added where the commit had none).  Two cherry-picks conflict on the way (P15 mbox.c, the
tag-group sysfs commit's cxl.h) and are resolved by script.  Every round is tagged in the
scratch worktree (squashed-r1..r12); the delivered tip is squashed-r12.  Since r11 the P07
change leaves the gate out of mbox.c, so P09, P12 and P15 conflict there too and are resolved
by script (squash-gate-conflict.py), as is P26's rst.

## Caveats

- The per-commit build loop and both ndctl suites ran on squashed-r13 (the loop before the
  enable commit's message was re-wrapped: trees identical, SHAs of 29-30 differ).  The ndctl
  runs of r5-r12 booted a 9 Dec image and 9 Dec dax modules (open-items.md E.0), so the dax
  side of those rounds was first exercised at runtime by the r13 run; it passed.
  The cxl-tests QEMU table in build-and-tests.md 3 is the r5-era run; the same eight suites were
  re-run on squashed-r20 with the same result (the forced-release and overflow paths are covered
  by the ndctl suite under cxl_test, where the mock can force-delete and lose extents).
- QEMU runs are TCG (no KVM in this container); the guest image is Debian 13 with the series
  kernel built =y (the image has no modules for it), which is why the dax-driver gate suite
  could not unbind a driver and was dropped in favour of the existing ndctl coverage.
- The CI workflow commit (.github/workflows/ndctl-test.yml) at the top of dcd-dax-v2 is kept
  as fetched; drop it before posting.

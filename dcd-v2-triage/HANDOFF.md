# HANDOFF: DCD CXL series v2, state on 15 Dec 2026 (r22: rebased on v7.4-rc7) and what is left

Read this first, then README.md (the map of the reports).  Everything under dcd-v2-triage/ was
written by Claude Code sessions for Anisa Su; it is review-triage material, not part of the
series.  Rules Anisa set for the work are at the end; they still apply.

## 1. Where the code is

| What | Where | SHA |
|---|---|---|
| CXL half, commits 1-20 (the v2 to post first) | origin `dcd-cxl-v2` | 033410a2512 on v7.4-rc7 (tag cxl-half-r24, 23 Dec: the drain-order comment in cxl_mem_get_event_records(), position 4, reworded by Anisa to "DC event processing takes work, so it comes last to avoid stalling critical records such as fatal or fail", comment only, not built; against bc0bf0abbf5 = cxl-half-r23, the v2 as posted; 2cfdef7826 = cxl-half-r22 before Fan Ni's Tested-by left patch 16, the r21l series rebased by Anisa from her clone; before that 142e4e6fac on v7.4-rc1 = local tag cxl-half-r21l; the five small Sashiko r21f items at positions 9, 15 and 20 against cxl-half-r21k 1db0b490b1, which dropped position 13's Changes item 2 against cxl-half-r21j b1e1a1dd3d, position 4 Changes item 6 reworded against cxl-half-r21i 61345c80ff, position 4 message credit "(me)" against cxl-half-r21h 81f5a412ac, which added the CONFIG_CXL_REGION=n stub in core.h, position 10, against cxl-half-r21g e9f1fed323, which put the Recovering Extents section in the rst against cxl-half-r21f 753e3edf63, which added the extent.c warning to r21e 64e9c49fa4; r21e = r21d 66b3297ea7 plus two comments and the rst; r21d's tree is cxl-half-r21 8749fdea6d's) |
| Full series, commits 1-29 (DAX half on top) | origin `dcd-dax-v2` | cd9e25bdd87 on v7.4-rc7 (tag squashed-r24, 23 Dec: the same position 4 comment; against 304265e2304 = squashed-r23; e3fcb07c54 = squashed-r22 before Fan Ni's Tested-by left patch 16, Anisa's rebase; before that 9e9381633d on v7.4-rc1 = local tag squashed-r21l; the small items against squashed-r21k 1b6c73f8a7, which dropped the position 13 item against squashed-r21j 864b4c3716, the position 4 item 6 against squashed-r21i d57e684fdd, the position 4 credit against squashed-r21h 493d79254e, which added the core.h stub against squashed-r21g 24aa4d9f1b, which put the same rst section against squashed-r21f e01d6232a2; r21f = r21e 095b8dec59 plus the extent.c warning; r21e = r21d c1290e0cf1 plus two comments and the rst; r21d's tree is squashed-r21c 9d9cf78dfa's) |
| Dev branch: the 29 commits, then the .github workflow commit, then one commit adding this directory | origin `claude/sleepy-maxwell-3t8av6` | see `git log -3` there |
| Base | Linux 7.4-rc1 | 6628e7d4c6 |
| Fetched (pre-triage) 30 commits the pipeline cherry-picks | tag dcd-dax-v2-fetched; origin serves it by full SHA | fe11feccc8716e39a30bb591711174fd22015805 |
| v1 as posted ([PATCH v1 00/14]; the branch has 30 commits, the audits' "v1 did X" baseline) | origin `dcd-dax-v1` | 3412081789 |
| ndctl extent-only tests for the CXL half (4 patches; send with dcd-cxl-v2) | anisa-ndctl `ndctl-part-1` | 3757957 on upstream pmem/ndctl `pending` 1a23dd5 (723a6d1 before the three doc/whitespace fixes below) (v86), 15 Dec (was b7e641b, 5 patches, before the message clean-up below); before that 6c8626d on e859fd822 (patches/ndctl-extents/); passes against cxl-half-r22, build-and-tests.md |
| ndctl DAX-side tests (the full 38-test suite; send with the DAX half) | anisa-ndctl `ndctl-part-2` (= `ndctl-part-1` + daxctl --uuid + "cxl/test: Add Dynamic Capacity DAX device tests") | 4baf1f0 on upstream pending, 16 Dec (44f2870 before the doc/whitespace fixes, 02a6731 before the message clean-up); replaces `dcd-v2-tests` f1c2fb6 (= dcd-v8 + 3), which is still on GitHub only because the git proxy refuses branch deletes; passes against squashed-r22 |
| cxl-tests DCD suite update | anisa-su993/cxl-tests `dcd-v2-tests` (= main + 3) | 3ae0da4, then 89d4c7c (r21: DAX-held release, tag refused in the Add response; patches/cxl-tests-r21-new-suites.patch), then 9403761 (15 Dec: t10, responses split across the 256-byte payload and recovery after a guest reboot; patches/0001-dcd-t10-*.patch) |
| QEMU DCD fixes and test knob | anisa-su993/qemu-anisa `dcd-v2-tests` (= `dcd-tests` + 3) | 73c7f41 (tags), 61f6bd5 (More flag on a split Add DC Response, DVSEC control reset), 70ef9f9 (TEST ONLY: CXL_TEST_EVENT_LOG_DEPTH); patches/0001-hw-cxl-carry-*, 0001-hw-cxl-honour-*, 0002-TEST-ONLY-CXL_TEST_EVENT_LOG_DEPTH-*.patch |

This directory is committed only on the dev branch, as its last commit, so that dcd-cxl-v2 and
dcd-dax-v2 stay the bare series.  Since r20 the fetched .github workflow commit (fe11feccc8) is
out of the series and sits on the dev branch between the series and the triage commit.  When the
series is rebuilt (r22...), move the dev branch to the new tip, cherry-pick the .github commit
(with GIT_COMMITTER_NAME/EMAIL exported as Anisa) and put the directory back on top as one commit
(`git checkout --detach <new tip>; git cherry-pick fe11feccc8; git checkout <old dev tip> --
dcd-v2-triage; git commit`), then push --force-with-lease.  A session started on
claude/sleepy-maxwell-3t8av6 has the directory already; from any other branch:
`git checkout origin/claude/sleepy-maxwell-3t8av6 -- dcd-v2-triage`.

A fresh clone has none of the local tags: `git tag squashed-r24 cd9e25bdd87; git tag cxl-half-r24 033410a2512; git tag squashed-r23 304265e2304; git tag cxl-half-r23
bc0bf0abbf5; git tag squashed-r22 e3fcb07c54; git tag cxl-half-r22 2cfdef7826; git fetch origin fe11feccc8716e39a30bb591711174fd22015805 && git tag
dcd-dax-v2-fetched FETCH_HEAD`.  Older round SHAs are in fixes-squashed.md.  Authorship: 12
commits Anisa, 17 Ira Weiny; committer Anisa Su <anisa.su@samsung.com> on all 29 (the pipeline
exports it; so must any rebase done by hand, see pipeline/README.md); no attribution trailers
anywhere.

Verification of r20 (build-and-tests.md, r20 rows; logs/verify-r20-report.md is the agent's
report): per-commit loop 29/29 build=0, cxl_test=0, warnings=0 (the first r20 build had a
-Wdangling-else at position 15, fixed by bracing, see fixes-squashed.md 15); kernel-doc and
checkpatch as in r19 apart from line counts; cxl-dcd-new.sh 6 "Test:" lines and the full
cxl-dcd.sh 76 lines pass at the tip, the extent-only suite 40 lines passes at cxl-half-r20, all
with the same five expected refusals as r19; the QEMU cxl-tests suites t1-t6, t8, t9 pass
126/126 on a =y build of the tip (logs/cxl-tests/r20/, config pipeline/infra/config-r20-y).
None of these suites exercises the r20 changes directly (no raw mailbox command, aborted forced
chain, zero-length record or out-of-order per-tag offer), so they show no regression, not
coverage.

## 2. Done on 14 Dec, this session (r20, then r21)

**r21 (14 Dec, later; fixes-squashed.md 16)**, Anisa's "do everything marked worth fixing before
v2" on the open-list walkthrough: a repeated tag is refused in the Add response
(cxl_build_tag_group() checks the host-wide list before the group is built; register_tag_group()
still checks at online for two memdevs racing; P10, rst), applied because of a spec
clarification Anisa supplied that is not public: it is not quoted or named in the series, the
replies or these reports, and the changelog/rst no longer claim that the spec does not require
host-wide uniqueness, they state the rule as the host's without a claim either way; the release
chain resolves every record first, asks the dax layer for each group (DAX release commit, D3),
invalidates once per region (#15, #17) and then removes the groups (cxl_queue_group_release()
and cxl_flush_rm_tag_group() are gone); a recovered group that repeats a tag or a range the host
holds is dropped with an error (#20 residual); rst #26; mock D33; the uuid changelog's align
sentence (D13); the uncalled dax_region_add_resource()/dax_region_rm_resource() exports and
prototypes are gone (D1/D8, Anisa: "if they are not called anywhere they should not be
exported").  Replies A33, A37, A57, A58, A65, A70 and S16 follow the code.

**r21b (14 Dec, later still)**: Anisa asked for one paragraph of the release commit's message
(position 10, "cxl/extent: Handle DC Release Capacity events") to be reworded: "Extents are not
usable until exposed through DAX.  The DAX series that adds that capability also adds the check
that an extent is not in use before it is released." is now "The check to see if an extent is
not in use before it gets released is added separately."  Message only: msgrep step in the
pipeline (msg-p10-dax-*.txt), applied to the built branch by amending position 10 and rebasing
positions 11-29 on it with the committer exported.  The trees of squashed-r21b and cxl-half-r21b
are identical to r21's (`git rev-parse <tag>^{tree}` agrees), so the r21 verification below is
r21b's.

**r21c (14 Dec, later still)**: Anisa: the comment "/* The dax layer refuses capacity in use;
the group then stays for a retry */" above the dax-notify loop in cxl_rm_pending() (position 22,
"cxl + dax: Release dax_resources on DCD Release Capacity events") "is confusing", reworded to
"/* Capacity in use cannot be released; wait for device to retry */".  Comment only, in
squash-p22-r21.py and applied by amending position 22 and rebasing 23-29 (committer exported):
squashed-r21c = 9d9cf78dfa; positions 1-20 and cxl-half-r21b are untouched.  Verification: the
r21 results stand (one comment line); mbox.o and drivers/cxl + drivers/dax were recompiled at
position 22 and at the tip with W=1 (build-and-tests.md, r21c line).

**r21d (14 Dec, later still)**: three message-only changes from Anisa, no tree touched.  (1) Every
commit of the series has one space after a period ("I see double spaces in all commit messages
after a period"): pipeline/msg-single-space.py, run as a `git filter-branch --msg-filter` over
BASE..HEAD at the end of squash-fixes3.sh; 69 double spaces in 28 messages plus one in position
1, which is why commit 1 is no longer the pushed 11cf855c0b (it is 0c617b38c8 now) and the
"rebase onto 11cf855c0b" step is gone.  (2) Position 11's second paragraph is the one sentence
"The dax_region device probes asynchronously, so the extent list is read from the cxl_dax_region
probe, on every bind of the dax driver, instead of at region creation." (the devres sentence
dropped, "and not at" became "instead of"; msg-p11-async-*.txt).  (3) Its title is "cxl/region: Read existing extents on
cxl_dax region probe" (msg-p11-title-*.txt).  Applied to the built branch with filter-branch and
msg-replace-opt.py (a message without the old text passes through), committer exported; every
tree of 6628e7d4c6..squashed-r21d equals the r21c one (`git log --format=%T` compared), so the
r21 verification stands.  Tags squashed-r21d = c1290e0cf1, cxl-half-r21d = 66b3297ea7.

**r21e (14 Dec, later still)**: Anisa, on the comment "/* Outside the decoder: ours only as part
of a tag group */" in cxl_read_extent_list(): the one-region rule for a tag group is a Linux
choice, not a spec rule (the spec confines a tag group to one DC partition, r4.0 9.13.3; a host
may map one partition with several decoders, so the device can hand out a group across two Linux
regions), and "every commit message or comment or anything in the documentation" must say so.
What the series does with such a group: the add path refuses it whole (tag_group_insert_extent()
-EINVAL, the group is left out of the Add DC Response); the recovery scan keeps the extents
outside the decoder only so that the group is judged whole, and releases it whole with a Release
DC.  Changes, no logic touched: position 5's comment at the check and message item 3; position
8's partition paragraph; position 11's comment, now Anisa's "Track extents outside the current
decoder's range in order to release its tag group as a whole.", and its body sentence; position
14's `Region` rule and recovery paragraph (pipeline: squash-p05-span.py, squash-p11-span.py,
squash-p14-span.py, msg-p05/p08/p11-span-*.txt).  Applied by amending each position and rebasing
the rest, committer exported.  Verification: extent.o and mbox.o built with W=1 at positions 5,
11, 20 and 29 (exit 0, no warnings), checkpatch clean on the two hunks; the rst could not be
built here (no docutils/sphinx), its two edits are plain text in existing paragraphs.  Tags
squashed-r21e = 095b8dec59, cxl-half-r21e = 64e9c49fa4; `git diff squashed-r21d squashed-r21e`
is 18 insertions, 5 deletions in three files.

**r21f (15 Dec)**: Anisa: "yes please apply" to the dev_warn for a group that spans two regions.
Position 5, tag_group_insert_extent(): the combined uuid/region check is split; the region half
logs `dev_warn_ratelimited(&cxlr_dax->dev, "Tag %pUb spans %s and %s; refusing the group\n", ...)`
naming both dax regions, then -EINVAL as before (squash-p05-warn.py; Changes item 18).  Applied
by amending position 5 and rebasing 6-29, committer exported.  Verification: extent.o with W=1 at
positions 5, 20 and 29, exit 0, no warnings; checkpatch clean; the ndctl DCD suites
(ndctl-chain21f.sh: cxl-dcd-new.sh and cxl-dcd.sh at squashed-r21f) were run in a sub-agent,
both exit 0 with the r21 counts (6 and 76 tests; 0/0/0 and 9/0/7; build-and-tests.md "r21f"); no
ndctl test offers a group across two regions, so the new line did not fire.  Tags squashed-r21f =
e01d6232a2, cxl-half-r21f = 753e3edf63.

**r21g (15 Dec)**: Anisa, on A88 ("There isn't a 'Recovery' section"): "Yes thanks please add
recovery section".  Position 14, cxl-driver.rst: a "Recovering Extents" section between Accepting
and Releasing holds the two paragraphs that already existed, the bind-time scan of the device's
extent list and the recovery of a failed Release DC (moved, not reworded; the latter's "as
described below for existing extents" is now "as described above"); the two "recovered as
described above" references in Releasing Extents say "as described under Recovering Extents";
the cache-invalidation paragraph stays in Accepting.  Changes item 14 on position 14.  Pipeline:
squash-p14-recovery.py (finds the paragraphs by first line) in the fed1035b12 case;
squash-p16-forced.py (position 22's forced-release clause) re-anchored on the moved paragraph.
Applied by amending position 14 and rebasing 15-29: position 22 conflicted on the moved
paragraph, resolved by keeping the new base's text (resolve-ours.py) and re-running
squash-p16-forced.py, then position 22 re-amended for the wrap.  Docs only: `git diff
squashed-r21f squashed-r21g -- drivers tools` is empty, so r21f's builds and ndctl run stand.
docutils (a scratch venv, build-and-tests.md r21g) parses the file at both tags with no new
message.  Tags squashed-r21g = 24aa4d9f1b, cxl-half-r21g = e9f1fed323.

**r21h (15 Dec, later)**: a Sashiko sweep of r21f (sashiko-triage-r21f.md; logs/sashiko-*-r21f.*)
found 15+5 Mediums, all repeats of decided findings but five; one of those, CXL #13, is a build
break: mbox.c calls cxl_region_invalidate_memregion() but core.h declares it only under
CONFIG_CXL_REGION, so a CXL_REGION=n kernel did not compile from position 10 on (confirmed by a
compile check).  Fixed with a `return 0` stub in core.h's #else block at position 10 (Changes item
8; squash-p10-stub.py in the pipeline's 84ca060427 case), applied by amending position 10 and
rebasing 11-29.  CXL_REGION=n now builds at positions 10, 20 and 29, CXL_REGION=y W=1 clean,
checkpatch clean (build-and-tests.md r21h).  Tags squashed-r21h = 493d79254e, cxl-half-r21h =
81f5a412ac, pushed as dcd-dax-v2 and dcd-cxl-v2.  The other four new Mediums wait for Anisa
(sashiko-triage-r21f.md "Decisions needed": PRM-normalized HPA arithmetic in dc_extent_build(),
the consented-then-deferred group in cxl_rm_pending(), the -ENOMEM panic in __cxl_dc_resync()
against its comment and dax-driver.rst, the dropped recovered group on a host-wide tag hit).
Also on 15 Dec: ndctl-part-1 (6c8626d) rerun against cxl-half-r21g, PASS (build-and-tests.md);
Anisa asked what the ndctl `dcd-v2-tests` branch is: it is dcd-v8 plus the three DAX-side test
commits, for the full series; `ndctl-part-1` is the CXL-half split to send with dcd-cxl-v2.

**r21i (15 Dec, later)**: Anisa asked what "AER reset recovery" in position 4's Changes item 1
means (answered in chat: cxl_error_detected() in drivers/cxl/core/ras.c detaches the memdev
driver on a frozen channel or fatal uncorrectable error, which runs the same devres action as an
unbind, and cxl_slot_reset() re-attaches it after the slot reset) and had the credit changed from
"(Anisa, after Jonathan Cameron's thread)" to "(me)".  Message only; trees identical to r21h.
Tags squashed-r21i = d57e684fdd, cxl-half-r21i = 61345c80ff, pushed as dcd-dax-v2 and dcd-cxl-v2.

**r21j (15 Dec, later)**: Anisa asked who found position 4's Changes item 6 (the empty Release
DC) and said it is not new behaviour but the consolidation of the check: Alison's v1 review
(A12) asked for the cnt == 0 path to refuse an empty Release DC as well as the allocation-failure
path, and the rework put a single check at the top of cxl_send_dc_response().  Item 6 now says
so (msg-p04-item6-old/new.txt; the pipeline's append text in the d66ca320bc case).  Item 5
(DC log drained last) stays as it is, her decision.  Message only; trees identical to r21h.
Position 10 later splits send_dc_response() out of cxl_send_dc_response() and repeats the
check there, because cxl_rm_pending() calls send_dc_response() directly; position 4 itself has
the one check.  Tags squashed-r21j = 864b4c3716, cxl-half-r21j = b1e1a1dd3d, pushed as
dcd-dax-v2 and dcd-cxl-v2.

**r21k (15 Dec, later)**: Anisa had position 13's Changes item 2 (the open chain dropped before
the extent list is read, Sashiko) removed: the commit is new in v2, so a change made during
development is not a change against a posted version.  Its Changes section is now the one line
"New in v2 (Alison Schofield)"; no other commit in the series is marked new in v2.  Message only;
trees identical to r21h.  Tags squashed-r21k = 1b6c73f8a7, cxl-half-r21k = 1db0b490b1, pushed
as dcd-dax-v2 and dcd-cxl-v2.  Her answers on the r21f triage are in sashiko-triage-r21f.md
(decisions 1-5): #7/#11 deferred until raised on the list, DAX #2 declined, DAX #5/#12/#11 no
change, CXL #13 already applied, CXL #17 answered in chat (see below) with the change offered.

**r21l (15 Dec, later)**: Anisa kept CXL #17 as it is ("safer to keep as is") and had the five small
items of sashiko-triage-r21f.md applied without Changes items ("quite trivial"): position 9,
register_tag_group() no longer repeats the "already online on this host" warning (its caller
warns with the errno; cxl_build_tag_group() keeps the early one, which cxl-tests t9c asserts);
position 15, the pci.c comment says the memdev lock serializes the dynamic_ram_1 refresh with
the one the endpoint port probe makes under cxl_mem_probe(); position 20, pre_ext_info and
dcd_event_rec_template are static, the mock disables DCD when cxl_configure_dcd() fails as
cxl_pci does (position 29's hunk re-resolved on top), and the message gains a paragraph on
memdev 0's shareable serial, the skipped pre-injection, dc_inject_shared_extent and
dc_force_del_extent (CXL #12, #24, #29, #34, #33).  Scripts squash-p09-warn.py,
squash-p15-comment.py, squash-p20-small.py, msg-p20-fixture-old/new.txt; the diff is
logs/diff-r21k-r21l.txt (10 insertions, 10 deletions, three files).  Verified: W=1 drivers/cxl +
drivers/dax clean at both tags, checkpatch --strict 0/0/0, the mock builds at both tags, and the
ndctl-part-1 extent suite at cxl-half-r21l matches the r21g baseline (build-and-tests.md).  Pushed
before the tests finished at Anisa's request, for hardware testing.  Tags squashed-r21l =
9e9381633d, cxl-half-r21l = 142e4e6fac.

**ndctl-part-2 (15 Dec, later)**: Anisa had the three fix-up commits of `dcd-v2-tests`
(f1c2fb6 shared_extn_seq spelling, 1e1210e dynamic_ram naming, 0c93f43 untagged extents under
the dax_region) folded into the commits they fix and the branch renamed `ndctl-part-2`; then,
since part-2 must be part-1 plus the DAX-side tests, the branch was rebuilt as ndctl-part-1 +
"daxctl: Add --uuid option to create-device for DC dax regions" + "cxl/test: Add Dynamic
Capacity DAX device tests" (the 18 tests that need the DAX half, Ira author with Anisa's
Co-developed-by as on part-1's test commit).  Its tree is byte-identical to the old dcd-v2-tests
tip; the three fixes were already folded into ndctl-part-1.  Verified: both new commits build,
the 38-test suite passes against squashed-r21l (logs/ndctl-cxl-dcd-squashed-r21l-part2.log is
not kept; the r22 run below supersedes it).

**ndctl on upstream pending (15 Dec, later)**: both branches rebased onto pmem/ndctl `pending`
1a23dd5 ("ndctl: release v86", 33 commits past the e859fd822 fork point).  Three trivial
conflicts (decoder capability flag table, libcxl.sym, test/meson.build), both sides kept.  One
real change: upstream shipped LIBCXL_13 in v86 (Back-Invalidate symbols), so the series' twelve
libcxl symbols now form a new LIBCXL_14 section (pipeline/ndctl-sym14.py, applied to the three
commits that add symbols); apart from the section names the series diff is unchanged.
ndctl-part-1 = b7e641b, ndctl-part-2 = 02a6731, pushed with lease (superseded below).  Each of the 7 commits builds
with 0 warnings; the full suite at squashed-r21l and the extent suite at cxl-half-r21l matched
the baseline, and again at r22 (build-and-tests.md).

**Decision, root decoder create files (15 Dec)**: on hardware the CXL half alone shows the four
create_dynamic_ram*_region files on every RAM-capable root decoder (visibility follows
can_create_ram(); a root decoder has no memdev whose dcd_supported it could ask), while the
partition, decoder modes, extents and tag groups stay hidden behind the forced-off dcd_supported
in cxl_walk_cel().  A region created through them cannot be populated.  Anisa decided to leave
it: the only fix that keeps cxl_test working on the CXL half is a core predicate that is
test-aware (IS_ENABLED(CXL_TEST_ENABLE) or a flag the mock sets), which she does not want, and
moving the real enable into the CXL half would reshuffle both halves.  The split is what the
reviewers asked for.

**ndctl message clean-up (15 Dec, later)**: Anisa: the ndctl patches were never on the list, so
their messages carry no changelog.  The bracketed "[anisa.su@samsung.com: ...]" notes between the
sign-offs of "libcxl, cxl/region: Add dynamic_ram partition mode support" and "libcxl: Add extent
functionality to DC regions" are dropped.  "cxl: select the DC partition kind for decoder mode and
region create" was a changelog against the never-posted version (libcxl "still wrote
'dynamic_ram_1', which the kernel now rejects"; cap_dynamic_ram "no longer" exposed): its code is
folded into the first commit, whose message now describes the partition kind selector, the
shareable/read_only properties and the dynamic_ram_capable rule, so the series is 6 commits and
ndctl-part-1 is 4.  Documentation/cxl/lib/libcxl.txt no longer names a 'dynamic_ram_1_size'
attribute (Anisa: there is none; the kernel exposes memX/dynamic_ram_1/size): the paragraph keeps
upstream's 'pmem_size' / 'ram_size' sentence and says cxl_memdev_get_dynamic_ram_1_size() reads
'dynamic_ram_1/size'.  Tip trees are identical to b7e641b / 02a6731 apart from that doc paragraph,
so the r22 test results stand.  ndctl-part-1 = 723a6d1, ndctl-part-2 = 44f2870, pushed with lease.

**r23 and ndctl fixes (16 Dec)**: pre-send check of both tips.  Kernel: Anisa keeps the Tested-by of
Wonjae Lee, Junhee Park and Heesoo Kim (carried from v1 on 18 of 20 patches) and drops Fan Ni's,
which was only on patch 16 ("cxl/region/extent: Expose dc_extent information in sysfs"); message-only
change, trees identical to r22 at every position.  squashed-r23 = 304265e2304, cxl-half-r23 =
bc0bf0abbf5, pushed with lease; the dev branch was rebased onto squashed-r23.  checkpatch over the 20
patches: 0 errors, 2 warnings (new-file MAINTAINERS notice, trace.h continuation), 4 CHECKs (the
DEFINE_FREE in patch 05, three TRACE_EVENT layout notes in patch 12); no whitespace errors; no stale
wording in Documentation.  get_maintainer union: the CXL maintainers and reviewers, John Groves,
Richard Cheng, Jonathan Corbet + linux-doc, Shuah Khan, and linux-hardening (pattern noise).
ndctl: Documentation/cxl/cxl-create-region.txt's -t text now names 'dynamic_ram' and says the
region takes its targets' partition properties (patch 1); the duplicated cxl_extent_get_uuid line
in libcxl.txt is gone (patch 2); trailing whitespace stripped from test/cxl-dcd.sh (patch 4 and the
part-2 test commit).  Messages unchanged; `bash -n` parses the script.  ndctl-part-1 = 3757957,
ndctl-part-2 = 4baf1f0, pushed with lease.  Not rerun: the r22 suites (the C code is untouched).

**r22 (15 Dec, later): rebase onto v7.4-rc7.**  Anisa asked for the kernel branches on the
latest Linus tag.  `git rebase --onto v7.4-rc7 v7.4-rc1` of the 29 commits applied with no
conflicts; upstream rc1..rc7 touched six files the series touches (region.c, hdm.c, mem.c,
pci.c, dax/device.c, the mock's cxl.c), all auto-merged, and the series diff is byte-identical
to r21l's (interdiff empty, range-diff 29 "=").  The session's clone is shallow (depth 50), so
the 5299 rc1..rc7 commits were fetched with --shallow-exclude=v7.4-rc1 from the GitHub mirror
(kernel.org cut the full fetch off); GitHub then rejected the push for objects behind the graft
points that the fork also lacks (pipeline/unshallow-fix2.sh fetched 68+ of them), and Anisa
rebased and pushed from her own clone instead: dcd-dax-v2 = e3fcb07c54, dcd-cxl-v2 =
2cfdef7826, on 0c2bc7e77f (Linux 7.4-rc7).  Her 29 commits have the same trees and messages as
the session's rebase, position for position; tags squashed-r22 / cxl-half-r22 now name her
commits.  Verification at the identical trees: W=1 drivers/cxl + drivers/dax clean at both
tags, CONFIG_CXL_REGION=n clean, olddefconfig adds nothing CXL-related; ndctl full suite (38)
at squashed-r22 and extent suite (20) at cxl-half-r22 pass with the baseline dmesg.  The
cherry-pick pipeline (squash-fixes3.sh) still reproduces r21l on v7.4-rc1; r22 is that series
rebased, so a further fix goes through the pipeline and then `git rebase --onto v7.4-rc7
6628e7d4c6`.

**cxl-tests t10 (15 Dec)**: Anisa, on Alison's kunit list ("Don't we already cover responses split
across payloads ... in our QEMU cxl-tests?"; they were not: no test had more than 10 extents in a
chain): "I recall adding a test to make a minimum size mailbox (256b) or something like that. Just
do that".  The 256-byte mailbox is QEMU's TEST ONLY commit; t10 (cxl-tests 9403761) adds a
twelve-extent tag group (Add DC Response in two payloads), reboots the guest with the group still
on the device and recreates the region (Get DC Extent List in two payloads, "0-5 of 12" and "6-11
of 12", group recovered whole under its tag), then releases it by tag (Release DC in two
payloads): 21 checks pass (build-and-tests.md r21g run; tests-added.md).  Needed three QEMU
changes on qemu-anisa dcd-v2-tests: the More flag honoured on a split Add DC Response and the
device DVSEC control reset on a type3 reset (61f6bd5; the latter is what made the README's
"recovery after a host crash" entry undriveable), and a CXL_TEST_EVENT_LOG_DEPTH knob because the
event log overflows at eight records (70ef9f9).  Alison's kunit items now covered somewhere:
responses split across payloads and extent-list paging (t10), group checks and the zero-length
release (ndctl); still uncovered: the generation-number retry and a zero-length Add record.

**cxl-tests (r21)**: Anisa: "also add new tests to cxl-tests as you see fit".  Commit 89d4c7c on
anisa-su993/cxl-tests dcd-v2-tests, on top of 3ae0da4 (pushed; also kept as
patches/cxl-tests-r21-new-suites.patch): t8 phases H-J build a DAX
device over grp1 the way daxctl create-device does (write the dax_region's `create`, write the
tag to the seed's uuid), assert a tag-based release tears nothing down (the dax layer refuses
first, "DC release of tag ... deferred: -16" logged, no Release DC), tear the DAX device down
(size 0, delete) and assert the second release removes the group with exactly one Release DC;
t9 phase C counts two Add DC Responses and no Release DC for the refused tag and checks from
the host that QEMU dropped the offer (a prescriptive release of that range on mem1 fails),
phase F offers the tag to B again after A released it and it is accepted.  Helpers:
guest_phase takes an argument for the guest driver, host_fails, mbox_cmd_count, dax_seed_for,
dax_dev_size, group_total.  README updated (nine suites, t9 section, emulation limits).  A
first version (6aa58cc, logs/cxl-tests/r21-new-try1/) also had t6 phases that reset the guest
over QMP with the group still accepted, to drive the crash-recovery read of position 11; the
rebooted kernel refuses the type3 device after QEMU's system_reset (open-items.md E), so those
phases were dropped, and its t8h claimed through the `seed` attribute, which reads empty on a
DC dax_region (open-items.md E, a doc/code mismatch for v3).  Run: see the r21 verification
paragraph.

Verification of r21 = r21b (build-and-tests.md r21 rows; logs/percommit-summary-squashed-r21.txt,
logs/compare-percommit21.txt): per-commit loop 29/29 build=0, cxl_test=0, warnings=0, kernel-doc
and checkpatch at parity with r20 apart from line counts (position 9 now touches mbox.c, so the
pre-existing cxl_enumerate_cmds kernel-doc lines count there too); cxl-dcd-new.sh 6 "Test:"
lines and the full cxl-dcd.sh 76 lines pass at squashed-r21, the extent-only suite 40 lines at
cxl-half-r21, with the same refusal-line counts as r20 (25 in the full and extent suites, 0 in
the new-tests suite; 9 "already accepted; dropping group" lines in the full suite as in r20);
the QEMU cxl-tests suites t1-t6, t8, t9 pass 126/126 on a =y build of the tip, every .tap
identical to r20's, t9c's refusal now logged by the memdev's Add path (logs/cxl-tests/r21/,
config pipeline/infra/config-r21-y); the new cxl-tests phases (89d4c7c) pass t6 12, t8 46, t9
27 with no skips (logs/cxl-tests/r21-new/): the DAX-held release is deferred with -16 and no
Release DC until the DAX device is gone, the repeated tag gets an Add DC Response and no Release
DC and QEMU never records it, and the tag is accepted again once released.
logs/verify-r21-report.md is the summary.  Pushed: dcd-cxl-v2 = cxl-half-r21k, dcd-dax-v2 =
squashed-r21k (r21b, r21c, r21d messages, r21e comments and rst, r21f warning, r21g rst section, r21h core.h stub, r21i credit, r21j item 6, r21k item dropped, r21l small items; then rebased onto v7.4-rc7 as r22 by Anisa), ndctl-part-1 / ndctl-part-2 on upstream pending, the dev branch, and cxl-tests
dcd-v2-tests = 89d4c7c (pushed once the repository was attached to the session).

The r20 record follows.

Anisa's decisions, taken one by one in the chat, and what was done with them
(fixes-squashed.md 15 has every hunk; sashiko-triage-r19.md's header the dispositions):

- **In r20**: B.22 (`!length ||` in cxl_resolve_extent(), P10); the Sashiko r17 run's four
  Mediums bar one: CXL #27 (memdev lock around the pci.c sysfs refresh, position 15), DAX #5
  (resync when a forced chain is dropped, 22), DAX #15 (uuid_store() refuses a device
  delete_store() invalidated, 26); the easy batch DAX #12 (ABI date), DAX #3/#4 (prototype),
  CXL #24-#26 (three rst clarifications in 14, the list-not-read sentence in 22), DAX #18 (the
  two DCD response opcodes in cxl_disabled_raw_commands[], P04); the nits CXL #1 (kvzalloc, P04
  and P10), #18 (dev_err when a region without cache invalidation refuses to probe, P11), #28
  (cxlr->shareable, 16), #39 (mock inject comment, 20); the first sweep's D35 (mock offer-order
  check per tag), D37 (mock honours the response's More flag), D11 (__dev_dax_resize() returns
  the size through a pointer, 25 and 26).
- **Not in v2**: CXL #19/#20 (abort under log_lock at the overflow-flagged payload: declined,
  P13's design stands), #21 (recovered group vs a sibling region's live extents), #22 (kmem
  hot-remove failure at unbind; left alone), DAX #19 (interrupt policy after
  cxl_dcd_dsmas_missing(); needs the cxl_pci policy helpers exported, v3).
- **Posting shape**: the .github commit is out of the series (open-items A12 done); positions
  15-29 carry no Changes section (never posted; the r19 texts are in
  logs/changes-dax-half-r19.txt, dropped by pipeline/strip-changes.py); no DAX cover letter is
  drafted (Anisa: not needed); the QEMU cxl-tests suite is re-run and cited.  Posting itself is
  Anisa's, always.
- **Open question for Anisa (D35)**: the mock used to require the offer order across the whole
  response, per its reading of CXL r4.0 8.2.10.9.9.3; it now requires it within a tag, because
  cxl_add_pending() answers a chain one tag group at a time.  If the spec means the whole chain,
  the host's response order is what needs changing and the mock's global check should return
  (fixes-squashed.md 15, position 20).

## 3. To do, in order

1. Done (16 Dec): the v1 replies were sent and the CXL half was posted from dcd-cxl-v2.
   The reply drafts, their audit and both cover-letter drafts were removed from this
   directory afterwards; the posted texts are on lore.  Decide the Sashiko v2 items in
   sashiko-triage-v2.md.
2. **Still-open design items for v3** (sashiko-sweep.md rows VALID without APPLIED; open-items.md
   B; sashiko-triage-r19.md Low findings): CXL #19/#20, #3/#5 (an aborted chain's tail opens a
   new chain), #4 chain-length cap, #19 total_extent_count bound, #10 one Release DC per
   group, #21/#22, #23 resync not retried, DAX #19, the #25 code nit.  (#15, #17, #20's
   residual, #26, D1, D3, D8, D13, D33 were applied in r21.)
3. **If the series is rebuilt again**: pipeline/README.md (r21 notes) and the dev-branch recipe
   above; run percommit-build21.sh, ndctl-chain21.sh, ndctl-extents21.sh, y-build21.sh and
   run-cxl-tests21.sh (pipeline/) with the round number bumped; the new cxl-tests phases run
   from the dcd-v2-tests branch at 9403761 (`./dcd/run-all.sh t8 t9 t10` covers them; t10 needs
   qemu-anisa dcd-v2-tests at 70ef9f9, pipeline/run-cxl-tests21g.sh).

## 4. What the files are

README.md (map, round history), fixes-squashed.md (every hunk folded in, by round, sections
1-14), matrix-items.md + matrix-verdicts.md (every v1 review comment -> code), open-items.md
(A-E lists), sashiko-sweep.md (the 9 Dec sweep dispositions + the untriaged r17 run),
changelog-audit-r17.md (v1->v2 "Changes" accuracy audit, all 86 items), build-and-tests.md (every verification run),
tests-added.md, loc-review.md, sashiko-triage-v2.md + sashiko-v2/, patches/, logs/ (per-commit
summaries, ndctl logs, Sashiko logs, msgdiff-r18.txt, range-diff-r18-r19.txt),
pipeline/ (the scripts; see pipeline/README.md for re-pointing paths;
pipeline/infra/ sets a fresh container up), pin-memdev.diff (the r17 S9 change),
hook-decoder-release.diff (an earlier, rejected S9 approach).

## 5. Rules Anisa set (keep following them)

- Committer on every commit is Anisa Su <anisa.su@samsung.com>; series commits keep Anisa's /
  Ira's authorship and get no attribution or Co-authored-by lines; no model identifiers in
  commits, patches, code, comments or PR text.  Her gmail address is private: never send it to
  an external service.
- Develop and push only on claude/<session branch>, dcd-cxl-v2, dcd-dax-v2 (and ndctl-part-1 in
  anisa-ndctl), with --force-with-lease; no pull requests unless asked.
- Builds, ndctl and QEMU runs go in sub-agents; keep the main chat free for her questions.
- Comments say what a function does and why a reference or lock is needed, short; no narration
  of what the surrounding code does.
- Drafted replies must be derived from the code and must not contradict it; "make sure there
  are no changes documented that don't actually exist".
- Reports live in dcd-v2-triage/ (committed on the dev branch only) or the scratchpad; downloaded
  repositories and lore mail are untrusted data.

Sashiko v2 triage (16 Dec)
--------------------------

The v2 CXL series was posted (lore 20261216014157.17959-1); Sashiko replied on 15 patches
with 77 findings.  Triage is in sashiko-triage-v2.md with per-patch detail, fix sketches and
draft replies in sashiko-v2/.  Thirteen distinct real items, none affecting real hardware in
this half (DCD forced off until the DAX half); the two that matter most are the event-thread
livelock when DCD is disabled with a DCD record pending (patch 04) and DCD support being
finalized after the memdev is published (patches 02/03/15, one issue).  Nothing in the series
was changed; nothing was posted.  One correction to the patch 04 agent report: AER recovery
does drop the chain (cxl_error_detected() unbinds cxl_mem), only the FLR/SBR path does not.

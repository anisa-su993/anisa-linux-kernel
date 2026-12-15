# Build and test results

Base: 6628e7d4c6 (Linux 7.4-rc1).  Delivered branch: claude/sleepy-maxwell-3t8av6 = the series
(since r20 29 commits: dcd-cxl-v2 = positions 1-20, dcd-dax-v2 = 1-29, with the fixes of
fixes-squashed.md folded in), the .github workflow commit kept out of the series, and the
dcd-v2-triage commit.  Rounds before r20 counted 30 commits with the workflow in the series.
Host: x86_64 container, gcc 14, ccache, no KVM (every guest below runs under TCG).

## 1. Every commit builds on its own

Loop (`percommit-build10.sh`, the same loop as the earlier rounds): for each commit in order, `make olddefconfig`, then
`make W=1 bzImage modules` (incremental, same config), `make W=1 M=tools/testing/cxl` (the
cxl_test mock), `checkpatch.pl --strict --no-signoff --ignore FILE_PATH_CHANGES` on the
commit, and `kernel-doc -none -Wall` on every C/H file the commit touches.  Config: the
distro-style =m config used for the ndctl runs (CXL, DAX, cxl_test, DCD all enabled).

Columns: build / cxl_test = make exit code; W=1 warnings = compiler *and* kernel-doc output
of `make W=1` (W=1 runs `kernel-doc -none` on every compiled file) in drivers/cxl, drivers/dax,
include/cxl or tools/testing/cxl; checkpatch = errors/warnings/checks; kernel-doc -Wall =
`scripts/kernel-doc -none -Wall` over every file the commit touches, including 7.4-rc1's own
warnings in mbox.c / region.c (cxl_enumerate_cmds, cxl_port_pick_region_decoder,
cxl_port_attach_region, cxl_validate_translation_params: 20 lines, present at the base commit).

Correction to the first pass of this report: the fetched dcd-dax-v2 did add kernel-doc
warnings.  drivers/dax/bus.c is clean at 7.4-rc1 and from P15 onward printed seven
"function parameter ... not described" lines on every W=1 build (dax_region_add_resources(),
dax_region_rm_resources()), plus three -Wall "No description found for return value" lines
(those two and __dev_dax_resize()).  The first loop's warning grep matched only the compiler's
lower-case "warning:" and missed them.  They are fixed on the delivered branch
(fixes-squashed.md 5); `kernel-doc -none -Wall drivers/dax/bus.c` is empty at the tip, and the
base-vs-tip kernel-doc diff over every file the series touches is empty.

### Delivered branch (tag squashed-r17, 12 Dec; logs/percommit-summary-squashed-r17.txt)

All 30 commits of squashed-r17 (4bc73e3ced; position 20 = cxl-half-r17 = 3408b0ab82): build=0,
cxl_test=0, warnings=0 on every commit; kernel-doc output byte-identical to r13/r16 per subject
except one extra pre-existing line at P05 (`cxl_set_capacity` has no Return: section in memdev.c,
which the commit now touches for the cxl_memdev_rwsem export); checkpatch identical in content
(P05's one CHECK on the DEFINE_FREE alignment, P12's trace.h messages, both pre-existing), only
"lines checked" moved at P05/P14/P22/P26 with the message and documentation edits.  The loop ran
twice: once on the trees before the audit's documentation fixes (identical results) and once on the
final commits.

### Delivered branch (tag squashed-r21 = r21b, 14 Dec, later; logs/percommit-summary-squashed-r21.txt)

All 29 commits of squashed-r21 (90ff7c98b3; position 20 = cxl-half-r21 = 8749fdea6d; r21b
e42d530279 / 0d690e72b3 has the same trees, one message reworded): build=0, cxl_test=0,
warnings=0 on every commit; no warning:/error: line in any of the 58 build and cxl_test logs
for drivers/cxl, drivers/dax, include/cxl or tools/testing/cxl.  Kernel-doc identical to r20 at
28 positions; position 9 goes 0 -> 2 because its r21 form touches mbox.c, where the
pre-existing upstream cxl_enumerate_cmds lines are counted (the same two lines positions 8, 10,
11, 12, 13, 15 and 29 report in both rounds).  Checkpatch identical to r20 except "lines
checked" at the positions r21 edits (9, 10, 11, 14, 21, 22, 28; 13, 20 and 26 keep their
counts), still 0 errors / 0 warnings / 0 checks there; the one CHECK at position 5 and the
WARNING + 3 CHECKs at position 12 are the known pre-existing ones.  Same container and config as
r20; 15 min.  logs/compare-percommit21.txt is the position-by-position comparison.

r21c (squashed-r21c 9d9cf78dfa): one comment line in drivers/cxl/core/mbox.c at position 22
against r21b (the CXL half is unchanged).  mbox.o recompiled with W=1 at position 22 (da428ea20f) and at the tip, and
drivers/cxl + drivers/dax at the tip, with the per-commit loop's .config: exit 0, no warning:
or error: line; `git diff squashed-r21b squashed-r21c` is that one line.

r21d (squashed-r21d c1290e0cf1, cxl-half-r21d 66b3297ea7): commit messages only (single
spacing in all 29, position 11's title and second paragraph).  `git log --format=%T
6628e7d4c6..squashed-r21d` equals r21c's list commit for commit and `git diff squashed-r21c
squashed-r21d` is empty, so nothing was rebuilt; the r21/r21c results stand.

r21e (squashed-r21e 095b8dec59, cxl-half-r21e 64e9c49fa4): two comments (extent.c position 5,
mbox.c position 11) and two rst paragraphs (position 14) against r21d, plus three messages.
extent.o (5, 20, 29) and mbox.o (11, 20, 29) built with W=1 in src/linux-build with the
per-commit .config: exit 0, no warning: or error: line; `git diff squashed-r21d squashed-r21e --
drivers | checkpatch.pl` clean.  The rst was not built (no sphinx/docutils here).

r21f (squashed-r21f e01d6232a2, cxl-half-r21f 753e3edf63): the spanning-group warning in
extent.c position 5 (10 insertions, 2 deletions against r21e).  extent.o with W=1 at positions 5,
20 and 29: exit 0, no warnings; checkpatch clean.  ndctl: pipeline/ndctl-chain21f.sh (the r21
chain script at squashed-r21f, 30 fresh modules): cxl-dcd-new.sh CXL_DCD_EXIT=0, VNG EXIT 0, 6
"Test:" lines, 0/0/0 for "already accepted; dropping group" / "already online on this host" /
"names no owned extent"; cxl-dcd.sh CXL_DCD_EXIT=0, VNG EXIT 0, 76 "Test:" lines, 9/0/7; the same
as r21.  The new "spans ... refusing the group" line did not fire (no ndctl test offers a group
across two regions).  No FAIL/WARNING/BUG/Oops/Call Trace in either log.  Logs:
logs/ndctl-new-tests-r21f.log, logs/ndctl-cxl-dcd-r21f.log.

r21g (squashed-r21g 24aa4d9f1b, cxl-half-r21g e9f1fed323): cxl-driver.rst only (Recovering
Extents section, position 14; 23 insertions, 20 deletions against r21f at the tip), `git diff
squashed-r21f squashed-r21g -- drivers tools` empty, so the r21f builds and ndctl run stand.  The
rst was parsed with docutils (pip-installed into a scratch venv; sphinx is not here) at both
tags: the only messages are the pre-existing kernel-figure/graphviz directive ones that sphinx
provides, no title-underline or structure error; no line over 79 columns in the new section.  Later on 15 Dec, the extent-only ndctl suite of ndctl-part-1 (6c8626d, the same 20 test
functions as r21) was rerun against cxl-half-r21g: PASS, CXL_DCD_EXIT=0, VNG EXIT 0, exactly the
five expected refusal lines in dmesg (3x "already accepted; dropping group", one "names no owned
extent; holding for retry", one "not in accepted state"), nothing else; logs/ndctl-extents-cxl-half-r21g.log.
  A CONFIG_CXL_REGION=n build (x86_64_defconfig + CXL as modules, CXL_REGION off; Sashiko r21f
CXL #13) FAILS at squashed-r21g: mbox.o, `error: implicit declaration of function
'cxl_region_invalidate_memregion'` in invalidate_group_regions() (position 10 onward); core.h's
#else block stubs every other region-only helper mbox.c uses but not this one, and extent.o /
region_dax.o are not built without CXL_REGION.  Fixed in r21h.

r21h (squashed-r21h 493d79254e, cxl-half-r21h 81f5a412ac): the CONFIG_CXL_REGION=n stub for
cxl_region_invalidate_memregion() in core.h, position 10 (fixes-squashed.md r21h); `git diff
squashed-r21g squashed-r21h` is those five lines.  Compile checks in a fresh worktree:
x86_64_defconfig with CXL as modules and CXL_REGION off builds drivers/cxl/ and drivers/dax/ with
W=1 at position 10, at cxl-half-r21h and at squashed-r21h, exit 0, no diagnostic; the same config
with CXL_REGION=y at cxl-half-r21h and squashed-r21h, exit 0, no diagnostic; checkpatch on the diff
clean.  Object code with CXL_REGION=y is unchanged (the stub is in the #else block), so r21f's ndctl
runs and the r21g ndctl-part-1 rerun stand.  The cover letter may now say the series builds with
CONFIG_CXL_REGION=n.

r21i (squashed-r21i d57e684fdd, cxl-half-r21i 61345c80ff): position 4's message only ("(me)"); all
29 trees identical to r21h, so every r21h result stands.

r21j (squashed-r21j 864b4c3716, cxl-half-r21j b1e1a1dd3d): position 4's message only (Changes
item 6); all 29 trees identical to r21h.

r21k (squashed-r21k 1b6c73f8a7, cxl-half-r21k 1db0b490b1): position 13's message only (Changes
item 2 dropped); all 29 trees identical to r21h.

r21l (squashed-r21l 9e9381633d, cxl-half-r21l 142e4e6fac; the five small Sashiko items): W=1
drivers/cxl + drivers/dax at squashed-r21l and cxl-half-r21l, CONFIG_CXL_REGION=y: exit 0, no
warnings; checkpatch --strict on `git diff squashed-r21k squashed-r21l`: 0 errors, 0 warnings, 0
checks, 51 lines; `make M=tools/testing/cxl` at squashed-r21l: exit 0, no warnings, and at
cxl-half-r21l as part of the ndctl run below.  ndctl-part-1 extent-only suite at cxl-half-r21l
(logs/ndctl-extents-cxl-half-r21l.log): PASS, CXL_DCD_EXIT=0, VNG EXIT 0, 20 "Test:" lines, the
same five refusal lines as r21g (3x "already accepted; dropping group", 1x "names no owned
extent; holding for retry", 1x "not in accepted state"), 0 "already online on this host", no
WARNING/BUG/Oops.  cxl-tests was not rerun (t9c asserts the warning that stays, in
cxl_build_tag_group()).

r22 (squashed-r22 e3fcb07c54, cxl-half-r22 2cfdef7826, on v7.4-rc7; the session's own rebase had
identical trees): `make olddefconfig` for the rc1->rc7 base adds nothing CXL/DAX-related (only
CONFIG_CC_OPT_WNO_CONSTANT_LOGICAL_OPERAND and NET_9P_VSOCK unset).  W=1 drivers/cxl + drivers/dax,
CONFIG_CXL_REGION=y: exit 0, no warnings at either tag.  CONFIG_CXL_REGION=n drivers/cxl at
cxl-half-r22: exit 0, no warnings.  ndctl-part-2 (02a6731, on upstream pending) full suite at
squashed-r22 (logs/ndctl-cxl-dcd-squashed-r22.log): PASS, CXL_DCD_EXIT=0, VNG EXIT 0, 38 tests,
the five baseline dmesg lines, no WARNING/BUG/Oops.  ndctl-part-1 (b7e641b) extent suite at
cxl-half-r22 (logs/ndctl-extents-cxl-half-r22.log): PASS, 20 tests, same five lines.  Each of
the 7 ndctl commits builds with 0 warnings on pending.  cxl-tests (QEMU) not rerun at r22.

### Delivered branch (tag squashed-r20, 14 Dec; logs/percommit-summary-squashed-r20.txt)

All 29 commits of squashed-r20 (1c4094943e; position 20 = cxl-half-r20 = dd00003f07; the .github
commit is no longer in the series, see README): build=0, cxl_test=0, warnings=0 on every commit;
kernel-doc counts identical to r19 at all 29 positions (the pre-existing upstream lines only; the
mbox.c cxl_enumerate_cmds line moved by two with position 4's edit); checkpatch identical to r19
except "lines checked" at the positions r20 edits (4, 10, 11, 14, 15, 16, 20, 22, 25, 26, 28); the
one CHECK at position 5 and the WARNING + 3 CHECKs at position 12 are the known pre-existing
ones.  The loop ran twice: the first r20 build had one new compiler warning, pci.c:1041
-Wdangling-else from a braceless `if` around `scoped_guard()` at position 15 (counted at 15, 17 and
21, where pci.o is recompiled); the pipeline step was changed to brace it and the loop ran again on
the rebuilt commits (positions 1-14 keep their SHAs): no warning line of any kind in the 58 build
and cxl_test logs.  Same container and config as the r19 run (pipeline/infra/config-r19); 12 min.

### Delivered branch (tag squashed-r19, 12 Dec, later; logs/percommit-summary-squashed-r19.txt)

All 30 commits of squashed-r19 (991ec73090; position 20 = cxl-half-r19 = be2a87c49e): build=0,
cxl_test=0, warnings=0 on every commit; kernel-doc counts identical to r18 at all 30 positions (the
pre-existing upstream lines only); checkpatch identical to r18 except two "lines checked" counts,
position 5's 1186 -> 1192 (the length check in cxl_validate_extent()) and position 7's 36 -> 40
(the check's message now prints through the function's dev local, which that commit adds); the one
CHECK at position 5 (the DEFINE_FREE alignment in region_dax.c) and the WARNING + 3 CHECKs at
position 12 (trace.h) are the known pre-existing ones (logs/05-d7301e587.checkpatch.log,
logs/12-359c4eb85.checkpatch.log).  Run in a fresh container with the config pipeline/infra/config-r19
(`vng --kconfig` plus the CXL/DAX/lockdep options, pipeline/infra/infra-config.sh), not the old
container's config, so the outcome is comparable, not the logs byte for byte; 22 min for the loop,
alongside the ndctl runs.  One warning in position 1's cold rebuild is upstream's
drivers/firmware/efi/cper-x86.c -Wformat-truncation, outside the series' files.

### Delivered branch (tag squashed-r18, 12 Dec; logs/percommit-summary-squashed-r18.txt)

All 30 commits of squashed-r18 (afc433ab6e; position 20 = cxl-half-r18 = c2a4737f91): build=0,
cxl_test=0, warnings=0 on every commit; kernel-doc logs byte-identical to r17 at all 30 positions;
checkpatch identical in content, the only delta being P05's "lines checked" 1178 -> 1186 for the
eight-line group-length check in cxl_build_tag_group() (the pre-existing DEFINE_FREE CHECK moved
with it).  r18 differs from r17 only at position 5 (range-diff: 29 commits `=`, one `!`).

### Delivered branch (tag squashed-r13, 11 Dec; the loop ran on the r13 commits, logs/percommit-summary-squashed-r13.txt; the enable commit's message was reflowed after the loop, which changes the SHAs of commits 29-30 only, trees identical)

| # | commit | subject | build | cxl_test | W=1 warnings (series files) | checkpatch --strict (E/W/C) | kernel-doc -Wall (touched files, incl. those already in 7.4-rc1) |
|---|--------|---------|-------|----------|------------------------------|------------------------------|-------------------------|
| 1 | 11cf855c0b | cxl/core: Return endpoint decoder information from region search | ok * | ok * | 0 * | 0/0/0 * | 10 * |
| 2 | 13d402d0a8 | cxl/port: Add dynamic capacity options to endpoint decoder mode | ok * | ok * | 0 * | 0/0/0 * | 31 * |
| 3 | 7bfa912141 | cxl/region: Add dynamic DAX region support | ok * | ok * | 0 * | 0/0/0 * | 8 * |
| 4 | 7925a5530d | cxl/mem: Introduce DC event handlers | ok | ok | 0 | 0/0/0 | 5 |
| 5 | 4e3cd7a806 | cxl/extent: Handle DC Add Capacity events | ok | ok | 0 | 0/0/1 | 9 |
| 6 | f67924af0c | cxl/mem: Drop misaligned DCD extent groups | ok | ok | 0 | 0/0/0 | 0 |
| 7 | e05a900a05 | cxl/extent: Validate DC extents against their partition | ok | ok | 0 | 0/0/0 | 0 |
| 8 | eeb15f518d | cxl/mem: Enforce tag-group semantics | ok | ok | 0 | 0/0/0 | 2 |
| 9 | dd90136d8b | cxl/extent: Enforce cross-region tag uniqueness | ok | ok | 0 | 0/0/0 | 0 |
| 10 | 7157ba6ca5 | cxl/extent: Handle DC Release Capacity events | ok | ok | 0 | 0/0/0 | 2 |
| 11 | a0237671f3 | cxl/region: Read existing extents on cxl_dax region probe | ok | ok | 0 | 0/0/0 | 2 |
| 12 | 8a343ada33 | cxl/mem: Trace Dynamic capacity Event Record | ok | ok | 0 | 0/1/3 | 2 |
| 13 | 630d9ba79e | cxl/mem: Read the extent list when the DC event log overflows | ok | ok | 0 | 0/0/0 | 2 |
| 14 | 708f2cf930 | Documentation/cxl: Document DCD extent handling | ok | ok | 0 | 0/0/0 | 0 |
| 15 | 671a7b3ce8 | cxl/mem: Expose dynamic ram 1 partition in sysfs | ok | ok | 0 | 0/0/0 | 2 |
| 16 | 2e9d532f28 | cxl/region/extent: Expose dc_extent information in sysfs | ok | ok | 0 | 0/0/0 | 0 |
| 17 | 2bd9d6f96a | cxl/region/extent: Expose tag group uuid and size in sysfs | ok | ok | 0 | 0/0/0 | 0 |
| 18 | 8dd485b45b | cxl/region: Add create_dynamic_ram*_region to root decoders | ok | ok | 0 | 0/0/0 | 29 |
| 19 | 3935f50cbe | tools/testing/cxl: Make event logs dynamic | ok | ok | 0 | 0/0/0 | 0 |
| 20 | 9fb4694705 | tools/testing/cxl: Add DC Regions to mock mem data | ok | ok | 0 | 0/0/0 | 0 |
| 21 | 5c2c7e53e7 | cxl + dax: Surface dax_resources on DCD Add Capacity events | ok | ok | 0 | 0/0/0 | 2 |
| 22 | fc749cce6c | cxl + dax: Release dax_resources on DCD Release Capacity events | ok | ok | 0 | 0/0/0 | 2 |
| 23 | 4b376fb2ae | dax/bus: Factor out dev dax resize logic | ok | ok | 0 | 0/0/0 | 0 |
| 24 | 0fcbbc1267 | dax/bus: Add uuid sysfs attribute to dax devices | ok | ok | 0 | 0/0/0 | 0 |
| 25 | 404954677e | dax/bus: Reject resize on DC dax devices and enforce 0-size creation | ok | ok | 0 | 0/0/0 | 0 |
| 26 | 98c47e0d11 | dax/bus: Tag-aware uuid claim and show on DC dax devices | ok | ok | 0 | 0/0/0 | 0 |
| 27 | d278665960 | dax: Refuse writable opens of read-only dynamic capacity | ok | ok | 0 | 0/0/0 | 7 |
| 28 | 81c98d2a75 | Documentation/cxl: Document DC-backed DAX regions | ok | ok | 0 | 0/0/0 | 0 |
| 29 | 5fea37ad67 | cxl/mem: Enable dynamic capacity support | ok | ok | 0 | 0/0/0 | 2 |
| 30 | b448b86a53 | .github: add ndctl-test-runner | ok | ok | 0 | 0/0/0 | 0 |

r13 check: the loop ran on the r13 commits themselves (the reorder changed SHAs throughout).
Every row matches r11/r12 by subject; the two commits whose content changed, 20 (the mock's
`dcd_supported = true` hunk) and 29 (its removal), are 0/0/0 and 0/0/0 after a message reflow:
the loop had reported one checkpatch ERROR on 29, "Unrecognized email address", because a
wrapped line of the new paragraph began with "to:", which checkpatch reads as a mail header;
the paragraph was re-wrapped and the commit re-checked (`checkpatch.pl --strict`: "no obvious
style problems").  logs/percommit-summary-squashed-r13.txt is the loop's record and still shows
the pre-reflow SHA and the 1 error for that row.  The kernel-doc column counts `kernel-doc -none
-Wall` lines over whole touched files, 7.4-rc1's own warnings included (cxl_enumerate_cmds,
devm_cxl_add_port and friends, kmem.c); it is identical to r11 per subject, and empty for every
function the series adds.

\* Commits 1-3 have not changed since the first squash (P01 lost the habanalabs hunk there;
P02 and P03 are the fetched commits): their trees are identical to the ones the first loop built
(logs/percommit-summary-squashed.txt), so the later loops start at commit 4.  Their SHAs
changed in r12 with the committer identity and again in r13 with the rebuild (trees identical).

Remaining checkpatch noise (unchanged from the fetched branches, both cosmetic):
- P05 (e2fc27237e) 1 CHECK: region_dax.c:117 `DEFINE_FREE(unpublish_cxl_dax_region, ...)`
  continuation-line alignment.
- P12 (f8c73ad7fc) 1 WARNING + 3 CHECKs in trace.h:1130-1173: `TRACE_EVENT(` / `TP_STRUCT__entry(` /
  `TP_fast_assign(` "lines should not end with a '('" (the standard tracepoint layout, every
  TRACE_EVENT in that file trips it) and "avoid unnecessary line continuations" on the
  `CXL_EVT_TP_printk(... " \` string.  The `\` can simply be dropped.

### Fetched dcd-cxl-v2 + dcd-dax-v2 (before squashing), for comparison

Same build/cxl_test/checkpatch results commit for commit (logs/percommit-summary-dcd-dax-v2.txt
vs logs/percommit-summary-squashed-r11.txt; logs/percommit-summary-squashed.txt is the first
squash's loop).  The only differences are the kernel-doc numbers of the
DAX commits (the fetched branch's bus.c warnings, now gone) and the P12 mbox.c Return: line.  The
two P01 hunks that were dropped did not affect any build.

## 2. ndctl `test/cxl-dcd.sh` (anisa-ndctl dcd-v8) under cxl_test

Run with virtme-ng on the =m kernel (`vng --rwdir ... -- meson test`-style direct invocation of
`test/cxl-dcd.sh` with the cxl_test mock modules from `.virtme_mods`).

Correction (11 Dec, open-items.md E.0): the rows from r5 to r12 booted a bzImage built on 9 Dec
with the drivers/dax modules installed on 9 Dec; only the cxl_test mock's modules (which carry
the cxl core, cxl_mem, cxl_port etc.) were rebuilt and reinstalled each round.  The cxl-side
code those rows exercised was current; the dax-side fixes of r5-r12 (P20 claim rollback, P21
fsdev refusal, the dax side of the forced release, the devs[] removal) were only compiled.
From r13 the image and every module are rebuilt and reinstalled before each run, so the r13
rows below are the first since 9 Dec that exercise the dax side as delivered.

| Kernel | Script | Result | Log |
|---|---|---|---|
| dcd-dax-v2 as fetched | cxl-dcd.sh (dcd-v8, unmodified) | PASS, CXL_DCD_EXIT=0 | logs/ndctl-cxl-dcd-dax-v2-unfixed.log |
| dcd-dax-v2 as fetched + strict mock | pre_existing + test_reject_chain_duplicate + test_zero_length_release | FAIL at the first new assertion: `kernel did not log 'already accepted; dropping group'` (CXL_DCD_EXIT=1) | logs/ndctl-new-tests-before-fix.log |
| dcd-dax-v2 as fetched + strict mock | pre_existing + test_zero_length_release only | FAIL: `region6: found wrong number of extents 0; expect 1` (the zero-length record released the group) (CXL_DCD_EXIT=1) | logs/ndctl-zero-length-before-fix.log |
| delivered branch (first squash) | pre_existing + both new tests | PASS, CXL_DCD_EXIT=0; dmesg shows the three expected refusals | logs/ndctl-new-tests-after-fix.log |
| delivered branch (second squash: + kernel-doc, claim rollback) | full cxl-dcd.sh with the three new tests wired in (33 test functions) | PASS, CXL_DCD_EXIT=0 | logs/ndctl-cxl-dcd-squashed.log |
| r5 (9 Dec: open items 13-18, 20, 21, D15; fixes-squashed.md 8) | pre_existing + test_log_overflow_group + test_forced_release (patches/0002-...) | PASS, CXL_DCD_EXIT=0 | logs/ndctl-new-tests-r5.log |
| r5 | full cxl-dcd.sh with the two further tests wired in (35 test functions) | PASS, CXL_DCD_EXIT=0 | logs/ndctl-cxl-dcd-r5.log |
| delivered branch (squashed-r7) | pre_existing + test_log_overflow_group + test_forced_release | PASS, CXL_DCD_EXIT=0 | logs/ndctl-new-tests-r7.log |
| delivered branch (squashed-r7) | full cxl-dcd.sh (35 test functions) | PASS, CXL_DCD_EXIT=0, no FAIL / Call Trace / BUG / WARNING | logs/ndctl-cxl-dcd-r7.log |
| squashed-r8 (D16 without the mock's side) | pre_existing + the two r5 tests | PASS | logs/ndctl-new-tests-r8.log |
| squashed-r8 | full cxl-dcd.sh | FAIL at test_shared_extent_inject, 11 of 35 run: `create-region ... set_mode failed: Invalid argument`; the mock never set `dsmas_applied`, `shareable` was hidden, libcxl chose the non-shareable selector for the shareable memdev (fixes-squashed.md 8.6) | logs/ndctl-cxl-dcd-r8-FAIL.log |
| delivered branch (squashed-r9: + mock sets `dsmas_applied`) | pre_existing + test_log_overflow_group + test_forced_release | PASS, CXL_DCD_EXIT=0 | logs/ndctl-new-tests-r9.log |
| delivered branch (squashed-r9) | full cxl-dcd.sh (35 test functions, test_shared_extent_inject / test_seq_integrity_gap / test_shared_group_all_or_nothing among them) | PASS, CXL_DCD_EXIT=0, no FAIL / Call Trace / BUG / WARNING | logs/ndctl-cxl-dcd-r9.log |
| delivered branch (squashed-r10: + A66 release-path change) | pre_existing + test_log_overflow_group + test_forced_release | PASS, CXL_DCD_EXIT=0 | logs/ndctl-new-tests-r10.log |
| delivered branch (squashed-r10) | full cxl-dcd.sh (35 test functions) | PASS, CXL_DCD_EXIT=0, no FAIL / Call Trace / BUG / WARNING, no "not released" | logs/ndctl-cxl-dcd-r10.log |
| delivered branch (squashed-r11 = r12's code: + the line-count round, fixes-squashed.md 10) | pre_existing + test_log_overflow_group + test_forced_release | PASS, CXL_DCD_EXIT=0 | logs/ndctl-new-tests-r11.log |
| delivered branch (squashed-r11) | full cxl-dcd.sh (35 test functions) | PASS, CXL_DCD_EXIT=0, no FAIL / Call Trace / BUG / WARNING, no "not released"; the dmesg tail has the same five driver messages as r10 minus the four "overlaps accepted capacity" lines, whose warning was dropped | logs/ndctl-cxl-dcd-r11.log |
| squashed-r13 (11 Dec; first run with image and every module rebuilt, see the correction above) | cxl-dcd-new.sh (pre_existing + test_log_overflow_group + test_forced_release) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0 | logs/ndctl-new-tests-r13.log |
| squashed-r13 | full cxl-dcd.sh (dcd-v8 + the three patches: 36 test functions, 38 "Test:" lines) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0; dmesg holds only the five expected refusals (three "already accepted; dropping group", one "names no owned extent; holding for retry", one mock "not in accepted state"); no FAIL / Call Trace / BUG / WARNING | logs/ndctl-cxl-dcd-r13.log |
| cxl-half-r13 (position 20: the CXL half alone, mock enabling DCD for itself) | extent-only cxl-dcd.sh of branch ndctl-part-1 (18 tests, 20 "Test:" lines) | PASS, CXL_DCD_EXIT=0; same five expected dmesg refusals, nothing else | logs/ndctl-extents-cxl-half-r13.log |
| squashed-r14 (11 Dec, later): P04 d9a27cb1f7, cxl-half-r14 94fad1fbd1, tip ff6bffc17d | per-commit loop (W=1 build, cxl_test, checkpatch --strict, kernel-doc) on the three commits the comment rewording touched | PASS: build=0, cxl_test=0, warnings=0 on all three; checkpatch clean; kernel-doc identical to r13 (pre-existing upstream warnings only); only delta vs r13 is P04's lines checked 537 -> 540 | logs/percommit-summary-squashed-r14.txt |
| ndctl-part-1 (5 commits, tip 0393ae8; 6c8626d after the Reviewed-by drop, same tree) | meson compile at base e859fd8 and at each commit | PASS: exit 0, no compiler warning at any commit, committer Anisa Su on all five | logs/ndctl-part-1-percommit.txt |
| squashed-r16 (11 Dec, later): positions 4, 5, 6 (805559dc81), 20 (e98e6c4273 = cxl-half-r16), 30 (6679a2997c) | per-commit loop (W=1 build, cxl_test, checkpatch --strict, kernel-doc) on the commits r15/r16 touched | PASS: build=0, cxl_test=0, warnings=0 on all five; checkpatch and kernel-doc identical to r13 per subject, only P04's lines checked 537 -> 542 (the comment) | logs/percommit-summary-squashed-r16.txt |
| squashed-r17 (12 Dec: the memdev reference, fixes-squashed.md 14) | cxl-dcd-new.sh (pre_existing + test_log_overflow_group + test_forced_release) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0; 6 "Test:" lines as in r13; no driver messages, as in r13 | logs/ndctl-new-tests-r17.log |
| squashed-r17 | full cxl-dcd.sh (38 tests, 76 "Test:" lines) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0; the same five expected dmesg refusals as r13 (three "already accepted; dropping group", one "names no owned extent; holding for retry", one mock "not in accepted state"), nothing else; no FAIL / Call Trace / BUG / WARNING | logs/ndctl-cxl-dcd-r17.log |
| cxl-half-r17 (position 20) | extent-only cxl-dcd.sh of branch ndctl-part-1 (20 tests, 40 "Test:" lines) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0; same five expected refusals, nothing else | logs/ndctl-extents-cxl-half-r17.log |
| squashed-r18 (12 Dec: the >65536-extent group check in P05, fixes-squashed.md 14) | cxl-dcd-new.sh (pre_existing + test_log_overflow_group + test_forced_release) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0; 6 "Test:" lines as in r17; no driver messages | logs/ndctl-new-tests-r18.log |
| squashed-r18 | full cxl-dcd.sh (38 tests, 76 "Test:" lines) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0; the same five expected dmesg refusals as r17, nothing else; no FAIL / Call Trace / BUG / WARNING | logs/ndctl-cxl-dcd-r18.log |
| cxl-half-r18 (position 20) | extent-only cxl-dcd.sh of branch ndctl-part-1 (20 tests, 40 "Test:" lines) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0; same five expected refusals, nothing else | logs/ndctl-extents-cxl-half-r18.log |
| squashed-r19 (12 Dec, later: the explicit extent-length check in P05, fixes-squashed.md 14; a fresh container, pipeline/infra/) | cxl-dcd-new.sh (pre_existing + test_log_overflow_group + test_forced_release) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0; 6 "Test:" lines as in r18; no driver messages | logs/ndctl-new-tests-r19.log |
| squashed-r19 (991ec73090) | full cxl-dcd.sh (anisa-ndctl dcd-v2-tests f1c2fb6 = dcd-v8 + the three patches; 38 tests, 76 "Test:" lines, the ordered list identical to r18) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0; the same five expected dmesg refusals as r18, nothing else; no FAIL / Call Trace / BUG / WARNING.  No test injects a zero or wrapping length, so the new "invalid length (firmware bug)" message does not appear | logs/ndctl-cxl-dcd-r19.log |
| cxl-half-r19 (position 20, be2a87c49e) | extent-only cxl-dcd.sh of ndctl-part-1 6c8626d (20 test functions, 18 called at top level and two from test_driver_reload; 40 "Test:" lines, identical to r18) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0; same five expected refusals, nothing else | logs/ndctl-extents-cxl-half-r19.log |
| squashed-r20 (14 Dec: the r20 decisions, fixes-squashed.md 15; same container as r19) | cxl-dcd-new.sh (pre_existing + test_log_overflow_group + test_forced_release) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0; 6 "Test:" lines as in r19; no driver messages | logs/ndctl-new-tests-r20.log |
| squashed-r20 (1c4094943e) | full cxl-dcd.sh (anisa-ndctl dcd-v2-tests f1c2fb6; 38 tests, 76 "Test:" lines, the ordered list identical to r19) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0; the same five expected dmesg refusals as r19, nothing else; no FAIL / Call Trace / BUG / WARNING.  Run twice, before and after the pci.c brace fix (section 1), identical both times.  No test sends a raw ADD_DC_RESPONSE or RELEASE_DC, a forced-release chain that is aborted (the resync case), or a zero-length record, so the r20 changes are exercised only by the paths they share with v1 | logs/ndctl-cxl-dcd-r20.log |
| cxl-half-r20 (position 20, dd00003f07) | extent-only cxl-dcd.sh of ndctl-part-1 6c8626d (20 test functions, 40 "Test:" lines, identical to r19) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0; same five expected refusals, nothing else.  The mock's per-tag offer-order check and its handling of the response More flag (D35, D37) are in this half; the suite's tag tests pass against them unchanged | logs/ndctl-extents-cxl-half-r20.log |
| squashed-r21 (14 Dec, later: the r21 decisions, fixes-squashed.md 16; same container as r20; r21b has the same tree) | cxl-dcd-new.sh (pre_existing + test_log_overflow_group + test_forced_release) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0; 6 "Test:" lines as in r20; no driver refusal lines, the same 7 jq noise lines as r20 | logs/ndctl-new-tests-r21.log |
| squashed-r21 (90ff7c98b3) | full cxl-dcd.sh (anisa-ndctl dcd-v2-tests f1c2fb6; 38 tests, 76 "Test:" lines) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0; 25 refusal lines and 9 "already accepted; dropping group" lines, the same counts as r20; no FAIL / Call Trace / BUG / WARNING.  The r21 tag pre-check is exercised by the suite's duplicate-tag tests (the message is unchanged at both checks); the dax-first release order and the once-per-region invalidation are on the paths the release tests take | logs/ndctl-cxl-dcd-r21.log |
| cxl-half-r21 (position 20, 8749fdea6d = cxl-half-r21b 0d690e72b3) | extent-only cxl-dcd.sh of ndctl-part-1 6c8626d (20 test functions, 40 "Test:" lines) | PASS, CXL_DCD_EXIT=0, VNG EXIT 0; 25 refusal lines, as r20, nothing else | logs/ndctl-extents-cxl-half-r21.log |
| squashed-r13, before the install fix (for the record) | cxl-dcd-new.sh and full cxl-dcd.sh | PASS, CXL_DCD_EXIT=0 both, but booted the 9 Dec image and dax modules (cxl side current) | logs/ndctl-new-tests-r13-stalemods.log, logs/ndctl-cxl-dcd-r13-stalemods.log |

The delivered branch (tag squashed-r12) differs from the r5 kernel of those two runs by one
paragraph of Documentation/driver-api/cxl/linux/cxl-driver.rst, the `kzalloc_obj()` spelling
of one mock allocation, the D16 visibility change and the mock's side of it (fixes-squashed.md
8.10, 8.11, 8.6, 8.9), the A66 release-path change (fixes-squashed.md 9) and the r11 line-count
round (fixes-squashed.md 10: trimmed comments, dropped mock input checks and overlap warning,
dropped `devs[]` preallocation, alignment check moved, one-line failure reports); both suites
were run again on r7, r8, r9, r10 and r11 (rows below), and the per-commit build loop of
section 1 ran on r11.  r12 adds only two rst sentences and a same-length kernel-doc comment to
r11 (object code identical, see section 1), so the r11 runs stand for it.  Before r5, the final
branch differed
from the kernel of the "second squash" run only by one kernel-doc comment line in
drivers/cxl/core/mbox.c (fixes-squashed.md 5).

The two r5 tests exercise the forced-release redesign (fixes-squashed.md 8.4): a forced delete
of one member empties the whole group without a Release DC for the forced member, the still
listed sibling goes back with a Release DC, and both ranges can be offered again afterwards.
On dcd-dax-v2 as fetched the mock keeps a force-deleted extent in its accepted list and the
host answers the forced record with a Release DC the device refuses, so neither test can pass
there.  The vng guest has no journal, so the kernel's own messages for these runs are not in
the logs; the tests assert the resulting sysfs state (extent counts, re-add succeeding).

"strict mock" = the tools/testing/cxl/test/mem.c change squashed into "tools/testing/cxl: Add DC
Regions to mock mem data": `dc_accept_extent()` refuses an Add response that names a DPA range
overlapping an already accepted extent (Invalid Physical Address, r4.0 8.2.10.9.9.3), as the
QEMU model and real devices do.  Without it the mock accepted the double report and the
duplicate case was caught later by the dax layer, which is why the first "before" run of the
new test passed by accident.

Kernel lines from the after-fix run (r5; since r11 the overlap case of the two-tag shape is
refused silently again, as in v2, and the test no longer greps for its line):
```
cxl decoder11.0: Extent [range 0x0000000081000000-0x0000000081ffffff] already accepted; dropping group
cxl_mock_mem cxl_mem.6: DC release [range 0x0000000082000000-0x0000000081ffffff] (11111111-...) names no owned extent; holding for retry
```

## 3. cxl-tests `dcd/run-all.sh` under QEMU (DCD model)

Setup: anisa-su993/qemu branch dcd-tests built here; delivered branch built =y
(CXL/DAX/DCD built in, plus FAT so the Debian 13 cloud image's /boot/efi mounts); Debian 13
guest image, 2 vCPU TCG, 4G; suites t1-t6, t8-t10 (t7 is
the slow topology sweep).

### r21g run (15 Dec; logs/cxl-tests/r21g/)

Kernel squashed-r21g (24aa4d9f1b, the =y recipe, pipeline/y-build21g.sh), QEMU qemu-anisa
dcd-v2-tests at 70ef9f9 (73c7f41 + the More-flag/DVSEC-reset fix + the event-log-depth knob),
cxl-tests dcd-v2-tests at 9403761 (89d4c7c + t10), pipeline/run-cxl-tests21g.sh.  First run
(run-all-first.out, QEMU at the fixes without the knob): t10 t5 t6 t8 t9 t1 t2 t3 t4, 13 min,
"suites failed: 1": every suite but t10 all ok (t1 9, t2 12, t3 12, t4 12, t5 19, t6 10, t8 35, t9
21), t10 failed in B and C because the twelve-record chain overflowed QEMU's eight-record event
log and the driver aborted it (one Add DC Response, 0 extents); the reboot itself worked and the
region was created again.  Second run (run-all-t10.out, with the knob): t10 alone, "suites failed:
0", 21 ok, 0 skips: 0x4802 count 2, 0x4801 count 2 with "Got extent list 0-5 of 12" and "6-11 of
12", 0x4803 count 2.  No WARNING / BUG / Oops / Call Trace in any dmesg; the only "error" lines are
the pre-existing Set Shutdown State "cmd is not supported" (t1, t2) and t9's expected
"failed to attach decoder4.0 to region2: -6" during its two-region setup.  The t10 kernel is r21g;
r21h differs by the CONFIG_CXL_REGION=n stub only, which is dead code in a CXL_REGION=y build.

### r21 run (14 Dec, later; logs/cxl-tests/r21/, logs/verify-r21-report.md)

Re-run on squashed-r21 (90ff7c98b3; r21b has the same tree) in the r20 container: cxl-tests
dcd-v2-tests 3ae0da4, qemu-anisa dcd-v2-tests 73c7f41, the =y kernel from the r20 recipe
(pipeline/infra/config-r21-y, byte-identical to config-r20-y), 2 vCPU TCG, 4G, BOOT_TIMEOUT 600.
Suites t1 t2 t3 t4 t5 t6 t8 t9, 9 min: 126 ok, 0 not ok, "suites failed: 0", every .tap identical
to r20's; no Call Trace / BUG / WARNING / Oops in any guest dmesg.  The one refusal line, t9c's,
is now logged by the memdev's Add path ("cxl_pci 0000:df:00.0: Tag ... already online on this
host; refusing the group") where r20 logged it from the dax_region at online: the r21 pre-check.

The new phases (cxl-tests 89d4c7c, patches/cxl-tests-r21-new-suites.patch; `run-all.sh t6 t8
t9` from a worktree, own RUNDIR and ssh port, 6 min; logs/cxl-tests/r21-new/): "suites failed:
0", t6 12 ok, t8 46 ok, t9 27 ok, no skips (the mailbox trace is present, so every count
assertion ran).

| Suite | New phases | Result |
|---|---|---|
| t8 H-J | grp1 re-added; the guest writes `create` on the dax_region and the tag to the seed's uuid: the DAX device has the group's size and tag.  Tag-based release while claimed: 2 extents and the tag_group stay, the DAX device keeps its size, "DC release of tag ... deferred: -16" logged, 0x4803 count 0 (QEMU status "Committed").  size 0 + delete: still 2 extents.  Release again: 0 extents, 0 groups, dax_region intact, 0x4803 count 1 (status "Released") | 17/17 ok (D3: the dax layer is asked before anything is torn down; the device retries) |
| t9 C, F | after grp1 in A and the same tag offered to B: 0x4802 count 2, 0x4803 count 0, and QEMU refuses a prescriptive release of that range on mem1 ("never recorded the refused extent"); after A's tag-based release the tag offered to B again is accepted, B holds two groups, A none | 2 + 1 host + 3 ok (the tag collision is refused in the Add response, not accepted and returned; the tag leaves the host-wide list with its group) |

A first version of the phases (6aa58cc, logs/cxl-tests/r21-new-try1/) also reset the guest over
QMP with grp1 still accepted on the device to drive the crash-recovery read at dax_region bind;
the rebooted kernel refuses the type3 device after QEMU's system_reset ("Range register decodes
outside platform defined CXL ranges", endpoint probe -6), so those phases were dropped
(open-items.md E).  Its t8h claimed through the dax_region's `seed` attribute, which reads
empty on a DC dax_region because the probe-time size-0 device is not registered as the seed
(open-items.md E, a doc/code mismatch for v3); the daxctl flow, `create` then `seed`, works.

### r20 run (14 Dec; logs/cxl-tests/r20/, logs/verify-r20-report.md)

Re-run on squashed-r20 (1c4094943e) in the r19/r20 container: qemu-anisa branch dcd-v2-tests
73c7f41 (QEMU 10.2.91) built here, cxl-tests dcd-v2-tests 3ae0da4, the kernel built =y from the
r19 ndctl config with the CXL/DAX/NVDIMM, e1000, AHCI, EFI/GPT, 8250 console and dyndbg options
(pipeline/infra/config-r20-y; pipeline/infra/ describes the guest image and the harness), 2 vCPU
TCG, 4G, BOOT_TIMEOUT 600 (each guest answered ssh about a minute after launch).  Suites t1 t2 t3
t4 t5 t6 t8 t9, one boot each, 8m39s in all: every suite passes with the same counts as the table
below (126 ok, 0 not ok, "suites failed: 0"); no Call Trace / BUG / WARNING / Oops in any guest
dmesg; the only refusal line is the one t9c expects ("Tag ... already online on this host;
refusing the group").  Nothing in these suites sends a raw mailbox command, a forced release or a
malformed record, so for the r20 changes they show no regression rather than coverage.

### r5-era run (the table below)

Suites run: t1 t2 t3 t4 (enumeration, unchanged this round), t5 t6 t8 t9 (extent suites,
updated); t7 (the malformed Get DC Configuration matrix, one boot per case) was not run: nothing
in this round touches it.  Each suite boots its own topology; host phases drive the device over
QMP, guest phases assert sysfs state over ssh and emit TAP (logs/cxl-tests/*.tap, *.dmesg).

| Suite | What | Result |
|---|---|---|
| t1 dcd-basic | DCD enumerated, dynamic_ram_1 partition, DC region commits, dax_region appears | 9/9 ok |
| t2 dcd-x8 | 8 DC regions enumerated | 12/12 ok |
| t3 dcd-volatile-only | DC partition after a volatile-only device | 12/12 ok |
| t4 dcd-nostatic | DC partition with no static capacity | 12/12 ok |
| t5 dcd-extents | two untagged extents added, surfaced as direct extentX.Y children, released one by one | 23/23 ok |
| t6 dcd-tags | two-extent tag group surfaced under one tag_group with uuid and size; tag-based release removes the whole group | 12/12 ok |
| t8 dcd-release-semantics | untagged release of a tagged group held; one named extent releases the whole group; re-add + reverse-order release; two one-extent groups; one chain naming both groups | 26/26 ok |
| t9 dcd-two-regions | two devices, one DC region each; grp1 on A refused again on B ("already online on this host; refusing the group"); grp2 on B; tag-based release of grp1 empties only A | 20/20 ok (fourth run, after the targeting fix; logs/cxl-tests/t9.tap) |

Three runs were needed to get here; the failures were all in the test infrastructure, not the
kernel (tests-added.md lists them): QEMU died on an omitted QMP tag (t5, t8), QEMU dropped
tags on accept and sent tag-based release records with a null tag (t6c, t9e), a prescriptive
release could not carry two tags (t8g), the t6b size check compared strings, QEMU routes one
region per root port so t9 moved to two devices, and the two-device targeting had to go
through a wrapper to survive `host_ok`'s exec.  The kernel-side behaviour asserted by t5-t9
matches the v2 design on the first attempt in every case.


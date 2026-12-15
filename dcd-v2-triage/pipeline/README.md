# pipeline/: the scripts that build and verify the series

Copied from the session scratchpad on 12 Dec 2026.  Every `.sh` here sets
`S=/tmp/claude-0/s/801040892204/scratchpad`, the scratchpad of the session that wrote
them, and expects this layout under it:

    $S/src/linux-fix        worktree of this repo, branch dcd-v2-squashed (squash-fixes3.sh rebuilds it)
    $S/src/linux-percommit  worktree of this repo (percommit-build18.sh checks out each commit here)
    $S/src/linux-build      worktree of this repo (the ndctl scripts build the kernel here)
    $S/src/anisa-ndctl      anisa-su993/anisa-ndctl, branch dcd-v8 + ../patches/0001..0003-*.patch, meson build in build/
    $S/src/ndctl-extents    anisa-su993/anisa-ndctl, branch ndctl-part-1 (6c8626d), meson build in build/
    $S/src/sashiko          sashiko-dev/sashiko main (2323881c), `cargo build --release`
    $S/src/cxl-tests        anisa-su993/cxl-tests + ../patches/0001-dcd-follow-the-v2-kernel-ABI-*.patch (QEMU suite)
    $S/src/qemu-dcd         anisa-su993/qemu-anisa branch dcd-tests + ../patches/0001-hw-cxl-carry-extent-tags-*.patch
    $S/ccache               ccache dir (the kernel builds use CC="ccache gcc")
    $S/lore/thread.mbox     the v1 thread from lore (msgid 20261104230445.66625-1-anisa.su@samsung.com)

In a new session: `sed -i "s#/tmp/claude-0/s/801040892204/scratchpad#$NEW_S#g" *.sh` and recreate
the worktrees (`git worktree add $S/src/linux-fix`, ...).  The scripts also refer to the local
tags squashed-r18 / cxl-half-r18 / r17 variants; a fresh clone has none, so create them from
the SHAs in ../HANDOFF.md (`git tag squashed-r18 afc433ab6e; git tag cxl-half-r18 c2a4737f91`)
or substitute the SHAs.  squash-fixes3.sh needs the tag dcd-dax-v2-fetched = fe11feccc8 (the
30 fetched commits it cherry-picks; the SHAs in ORDER are reachable from it) and BASE
6628e7d4c6.

## What each file is

- squash-fixes3.sh: rebuilds the 30-commit series from BASE by cherry-picking the fetched commits
  in ORDER and applying the per-commit edits below.  Result: branch dcd-v2-squashed in
  $S/src/linux-fix.  Up to r21c commit 1 was then kept at its r13 SHA by
  `git rebase --onto 11cf855c0b <pipeline commit 1> dcd-v2-squashed`; since r21d the final
  single-space pass rewrites commit 1's message too, so no rebase follows (see ../fixes-squashed.md
  14 and 16).  Never edit it while a run is in progress.
- append-item.py / msg-replace.py: helpers (`append "<item>"` adds a numbered Changes item to
  HEAD's message; `msgrep old.txt new.txt` replaces text exactly once).
- msg-*.txt: the old/new texts msgrep uses.
- squash-p*.py, squash-mock*.py, squash-a97.py, pin-p*.py: the code edits, one file per commit
  and topic (take the tree root as argv[1] where they do; otherwise run from the tree root).
- squash-*-conflict.py: resolvers for the cherry-pick conflicts the edits cause (listed in the
  `case` at the top of squash-fixes3.sh).
- msgdiff17.sh <tag>: per-position tree and message diff of <tag> against squashed-r16.
- percommit-build18.sh: for each of the 30 commits: W=1 bzImage+modules, M=tools/testing/cxl,
  checkpatch --strict, kernel-doc -none -Wall on the touched files; summary.txt per run.
- ndctl-funcs.sh, ndctl-chain18.sh, ndctl-extents18.sh: rebuild ndctl, build the kernel and
  cxl_test at a tag, install into .virtme_mods, run test/cxl-dcd-new.sh and test/cxl-dcd.sh
  (dcd-v8) or the extent-only test/cxl-dcd.sh (ndctl-part-1) under virtme-ng (`vng --run`).
- sashiko-r17.sh, sashiko-Settings.toml, parse-sashiko.py: the Sashiko review of both halves and
  the parser that turns its logs into ../logs/sashiko-findings-r17.md
  (`python3 -I parse-sashiko.py <repo> <out.md> CXL=<log> DAX=<log>`).
- run-cxl-tests4.sh: the QEMU cxl-tests DCD suite (needs the qemu-dcd build and the guest image
  the session made; not re-run since an early round).

r19 notes (12 Dec, a new container): the fetched commits are not in a fresh clone, but origin
still serves them by full SHA (`git fetch origin fe11feccc8716e39a30bb591711174fd22015805`, then
tag it dcd-dax-v2-fetched; the 30 full SHAs are in ../logs/sashiko-dax-v2.log).
This clone abbreviates conflict markers to 9 hex digits where the old one used 10, so
squash-pin-cxlh-conflict.py matches the marker by prefix now.  squash-fixes3.sh exports
GIT_COMMITTER_NAME/EMAIL (Anisa's) itself, and its closing diff --stat is against squashed-r18.
New in r19: squash-p05-zero.py (P05 case), squash-p08-dev.py (a new case for the fetched P08,
de2bc6f0bd), msg-p06-item11-*.txt; squash-p07b.py is anchored on the containment `if` since the
comment it used to precede is gone.  The expected cherry-pick conflict at db86e459cf did not
arise: that fetched commit does not touch extent.c (the alignment block comes from
squash-p07b.py).  After the run: `git rebase --onto 11cf855c0b <pipeline commit 1>
dcd-v2-squashed`, then tag squashed-r19 (tip) and cxl-half-r19 (position 20).

r20 notes (14 Dec): squash-fixes3.sh's ORDER drops fe11feccc8 (the .github commit; the
coverage check adds it back for the comparison) and counts positions; after each case from
position 15 on it pipes the message through strip-changes.py, which removes the Changes section
(and the `---` append-item.py puts before one) up to the trailers.  The appends and the item-only
msgreps for positions 15-29 are gone from the script; the body msgreps stay.  New steps:
squash-p04-raw.py (P04), squash-p10-zero.py (P10; converts both response allocations, as
squash-p11b.py rewrites cxl_send_dc_response() whole), squash-p11-err.py (P11), squash-p14-docs.py
(P14), squash-p22-lock.py (position 15), squash-p16-share.py (16, after pin-p16.py, whose
dc_extent_visible() edit it then replaces), squash-mock-r20.py (20), squash-p16-resync.py (22,
after squash-p16-forced.py), squash-p18-date.py (a new case for 55167fbd80, position 24),
squash-p19-alloc.py + msg-p19-body2-*.txt (25), squash-p20-claim.py (26).  squash-p26-conflict.py
now resolves two blocks: the second is the release-rule bullet P14 rewrote (CXL #26) and
position 28 extends.  After the run: `git rebase --onto 11cf855c0b <pipeline commit 1>
dcd-v2-squashed` **with GIT_COMMITTER_NAME/EMAIL exported** (the first r20 rebase was done
without and re-committed 28 commits as the container's git user; redone from ORIG_HEAD), then
tag squashed-r20 (tip, 29 commits) and cxl-half-r20 (position 20).  *20.sh are the r20 runs of
the verification scripts (percommit-list-squashed20.txt is `git rev-list --reverse
6628e7d4c6..squashed-r20`); run-cxl-tests20.sh the QEMU suite (see ../build-and-tests.md 3).

r21 notes (14 Dec, later): new steps squash-p09-tagcheck.py + msg-p09-*.txt (a new case for
07891867cd, position 9: cxl_tag_online() before the group is built; its core.h declaration and
stub sit before cxl_add_extent()'s, where no later commit touches, so positions 10, 11 and 21
merge cleanly), squash-p10-flush.py + msg-p10-item1/item3-*.txt (position 10, after
squash-p10-zero.py: cxl_rm_pending() rewritten, cxl_queue_group_release() and
cxl_flush_rm_tag_group() removed from mbox.c, extent.c and core.h), squash-p11-drop.py +
msg-p11-recov-*.txt (11), squash-p14-r21.py (14), squash-mock-r21.py (20), squash-p21-export.py
(21: the dax_region_add_resource() wrapper, export, prototype and comment), squash-p22-r21.py +
msg-p22-body-*.txt (22; replaces squash-p16b.py and the mbox.c half of squash-p16-resync.py,
whose rst sentence it carries; squash-p16.py and squash-p16-forced.py stay), msg-p26-align-*.txt
(26, a msgrep before the code edits), squash-p28-r21.py (28, after squash-p26.py).
squash-p26-conflict.py's bullet2 has the DAX-first, once-per-region wording.  New conflict cases
in the `if ! git cherry-pick` block: c494394485 (position 13; squash-p13-conflict.py takes the
commit's side of the core.h and extent.c blocks without cxl_flush_rm_tag_group()) and
464764309c (22; mbox.c, extent.c and dax-private.h are taken from HEAD and re-added by
squash-p22-r21.py, dax/cxl.c from the commit, whose cxl_dax_group_rm() replaces the stub
comment squash-p21-export.py reworded).  The final diff --stat is against squashed-r20.  After
the run: the same rebase onto 11cf855c0b with the committer exported, then tags squashed-r21
(tip, 90ff7c98b3) and cxl-half-r21 (position 20, 8749fdea6d).  *21.sh are the r21 runs of the
verification scripts (sed s/20/21/ of the r20 ones; y-build21.sh needs `git checkout --detach
squashed-r21` in src/linux-y-build first); percommit-list-squashed21.txt is `git rev-list
--reverse 6628e7d4c6..squashed-r21`.  r21b: the 84ca060427 case gained `msgrep msg-p10-dax-old.txt
msg-p10-dax-new.txt` (the DAX in-use check paragraph); applied by hand to the built branch
(amend position 10, rebase 11-29, committer exported), tags squashed-r21b e42d530279 and
cxl-half-r21b 0d690e72b3, trees identical to r21.  r21c: squash-p22-r21.py's comment above the
dax-notify loop reworded ("Capacity in use cannot be released; wait for device to retry");
applied by hand the same way (amend position 22, rebase 23-29), tag squashed-r21c 9d9cf78dfa,
the CXL half unchanged.  r21d: the 566501830c case gained `msgrep msg-p11-async-old.txt
msg-p11-async-new.txt` (position 11's second paragraph cut to one sentence) and `msgrep
msg-p11-title-old.txt msg-p11-title-new.txt` (title "Read existing extents on cxl_dax region
probe"), and the script ends with `git filter-branch -f --msg-filter "python3 msg-single-space.py"
BASE..HEAD` (one space after a period in every message, position 1 included).  Because commit 1's
message changes, the rebase onto 11cf855c0b is no longer done: the series now starts at
0c617b38c8.  Applied to the built branch with two filter-branch passes using msg-replace-opt.py
(msg-replace.py that passes a message without the old text through), committer exported; tags
squashed-r21d c1290e0cf1 and cxl-half-r21d 66b3297ea7, every tree equal to r21c's.  r21e: the
41afc9c4c0 case gained squash-p05-span.py and `msgrep msg-p05-span-*`, a new 23d0997523 case
`msgrep msg-p08-span-*`, the 566501830c case squash-p11-span.py and `msgrep msg-p11-span-*`, the
fed1035b12 case squash-p14-span.py (the one-region rule for a tag group stated as a Linux
choice).  Applied by amending positions 5, 8, 11 and 14 and rebasing the rest after each; tags
squashed-r21e 095b8dec59 and cxl-half-r21e 64e9c49fa4.  r21f: the 41afc9c4c0 case gained
squash-p05-warn.py and an `append` (Changes item 18: the spanning group is refused with a warning
naming both regions); applied by amending position 5 and rebasing 6-29; tags squashed-r21f
e01d6232a2 and cxl-half-r21f 753e3edf63.  ndctl-chain21f.sh is ndctl-chain21.sh at squashed-r21f.
r21g: the fed1035b12 case gained squash-p14-recovery.py and an `append` (the Recovering Extents
section, A88); squash-p16-forced.py is re-anchored on the moved paragraph.  Applied by amending
position 14 and rebasing (position 22 conflicted on the moved paragraph: resolve-ours.py kept the
new base's text, squash-p16-forced.py re-added the clause, then position 22 was re-amended for
the wrap); tags squashed-r21g 24aa4d9f1b and cxl-half-r21g e9f1fed323.
compare-percommit21.py/.txt compare the r21 per-commit summary with r20's.

infra/ (12 Dec, r19 session): how this container was set up, so the ndctl runs can be repeated
in a fresh one.  infra-tools.sh (apt + pip: ccache, flex, kmod, qemu-system-x86, udev (virtme-ng
needs udevd for its virtio console symlinks, else `vng` exits 255 with an empty log), virtme-ng
1.42, meson, the ndctl build deps), infra-ndctl.sh (clones anisa-ndctl dcd-v2-tests = f1c2fb6 =
dcd-v8 + the three test patches, and ndctl-part-1 = 6c8626d, builds both with
`meson setup build -Ddocs=disabled -Dasciidoctor=disabled -Dsystemd=disabled -Dtest=enabled
-Ddestructive=enabled`, and recreates test/cxl-dcd-new.sh, an untracked file: cxl-dcd.sh reduced
to test_pre_existing_extents, test_log_overflow_group, test_forced_release; copy in
infra-cxl-dcd-new.sh), infra-config.sh (the kernel .config: `vng --kconfig`, then scripts/config
for the CXL stack =m with CXL_REGION=y, libnvdimm =m, DAX=y with the dax drivers =m, PROVE_LOCKING,
DEBUG_FS, TRACING; result in config-r19, no new Kconfig symbol in the series).  *19.sh are the r19
runs of the three verification scripts (ndctl-chain19.sh checks out dcd-v2-tests; the clone has no
dcd-v8 ref).  The r19 extent-only run used ndctl-part-1 as pushed (6c8626d): 20 test functions, 18 called at
top level and two from test_driver_reload, hence the rows' "20 tests, 40 Test: lines".

Tools the session had: virtme-ng 1.42 (pip), meson/ninja, ccache, cargo 1.97, qemu-system-x86_64,
the claude CLI for Sashiko's provider.  python3 lacked `ply`, so checkpatch's SPDX check prints a
traceback at P05 (harmless, noted in ../build-and-tests.md).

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
  $S/src/linux-fix.  Commit 1 is then kept at its r13 SHA by
  `git rebase --onto 11cf855c0b <pipeline commit 1> dcd-v2-squashed` (only commit 1 is identical
  to the pushed one; see ../fixes-squashed.md 14).  Never edit it while a run is in progress.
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

# r20 re-verification after the tag move (squashed-r20 = 1c4094943 tip, cxl-half-r20 = dd00003f0 pos 20; 14 Dec 2026 02:52-03:35 UTC)
Only change vs the previous r20 build (bad20b2ab): braces around scoped_guard() in drivers/cxl/pci.c at position 15 -> positions
15-29 have new SHAs.  Baseline = $S/verify-r20-report.md (previous r20 run).  All phases serial; the given scripts ran UNMODIFIED.

## Phase 1: ndctl chain (bash $S/ndctl-chain20.sh; 02:52:55-03:06:39 = 13m44s; dcd-v2-tests f1c2fb6; tip rebuild: 30 fresh modules, 0 warnings)
| run | Test: lines | CXL_DCD_EXIT | VNG EXIT | FAIL/Call Trace/BUG/WARNING | dmesg refusals | vs previous r20 |
| cxl-dcd-new.sh ($S/ndctl-new-r20.log)  |  6 | 0 | 0 | none | none | identical (6, 0/0, none) |
| full cxl-dcd.sh ($S/ndctl-full-r20.log) | 76 | 0 | 0 | none | 5 (below) | identical (76, 0/0, same 5) |
Ordered "Test:" lists identical to the r19/previous-r20 logs.  The only grep hit for "Call Trace" in either log is the test
script's own `+ grep -q 'Call Trace'` echoed by set -x.  Full-run refusals (the five expected; now on decoder17.1 as in r19,
previous r20 had decoder19.1 - boot-time enumeration only):
  cxl decoder17.1: Extent [range 0x0000000089000000-0x0000000089ffffff] already accepted; dropping group   (x2)
  cxl decoder17.1: Extent [range 0x0000000081000000-0x0000000081ffffff] already accepted; dropping group
  cxl_mock_mem cxl_mem.4: DC release [range 0x0000000082000000-0x0000000081ffffff] (11111111-...-111111111111) names no owned extent; holding for retry
  cxl_mock_mem cxl_mem.4: Extent 0x80000000 not in accepted state
The previous report's anomaly 1 (pci.c:1041 -Wdangling-else) is GONE: `grep warning: $S/ba-build-r20b-tip.log` -> 0 lines.

## Phase 2: extent-only suite at cxl-half-r20 (bash $S/ndctl-extents20.sh; 03:06:39-03:13:45 = 7m06s; ndctl-extents 6c8626d)
| cxl-dcd.sh ($S/ndctl-extents-r20.log) | 40 | 0 | 0 | none | 5 (same five; decoder19.0 / cxl_mem.6 this boot) | identical (40, 0/0, same 5) |
Ordered "Test:" list identical.  Rebuild at dd00003f0: 30 fresh modules, 0 warnings ($S/ba-build-r20b-half.log; position 20 > 15,
so the old warning would have shown here too - it does not).

## Phase 3: per-commit (bash $S/percommit-build20.sh; 03:13:55-03:25:48 = 11m53s; $S/percommit-logs-squashed-r20/summary.txt)
29 commits, all build=0 cxl_test=0.  Compared with the saved previous summary ($S/percommit-logs-squashed-r20-prev-summary.txt)
by $S/compare-percommit20b.py.  Positions 1-14 keep their SHAs; 15-29 are new.
pos  hash      build cxl_test warn kdoc checkpatch(lines/W/E/C)  vs previous r20
 1   11cf855c0  0 0 0 10   83/0/0/0   same          16  b34c78bc8  0 0 0  0  106/0/0/0   same
 2   18bb6d601  0 0 0 31  191/0/0/0   same          17  39e8ef3ce  0 0 0  0   80/0/0/0   warnings 1->0
 3   7f679f9d2  0 0 0  8  262/0/0/0   same          18  391371703  0 0 0 29  129/0/0/0   same
 4   7687b2282  0 0 0  5  550/0/0/0   same          19  9930b0068  0 0 0  0  396/0/0/0   same
 5   d0e2ff705  0 0 0 10 1192/0/0/1   same (known)  20  dd00003f0  0 0 0  0 1076/0/0/0   same
 6   b9a1ab6fa  0 0 0  0   32/0/0/0   same          21  5666f9e12  0 0 0  2  678/0/0/0   warnings 1->0
 7   695e68347  0 0 0  0   40/0/0/0   same          22  9bf0c33fa  0 0 0  2  437/0/0/0   same
 8   a755b694c  0 0 0  2   80/0/0/0   same          23  5f2a2ee72  0 0 0  0  193/0/0/0   same
 9   4e528c33d  0 0 0  0   38/0/0/0   same          24  42e1a6e8a  0 0 0  0   50/0/0/0   same
10   482afb2bc  0 0 0  2  395/0/0/0   same          25  d20524f04  0 0 0  0  153/0/0/0   same
11   c7c4066d0  0 0 0  2  633/0/0/0   same          26  e9367db16  0 0 0  0  352/0/0/0   same
12   fb2374b93  0 0 0  2   91/1/0/3   same (known)  27  b18ac00a2  0 0 0  7   55/0/0/0   same
13   68c14b2de  0 0 0  2  135/0/0/0   same          28  ab65206f8  0 0 0  0  240/0/0/0   same
14   482629d90  0 0 0  0  183/0/0/0   same          29  1c4094943  0 0 0  2   27/0/0/0   same
15   32396f221  0 0 0  2  249/0/0/0   warnings 1->0; checkpatch lines 248->249 (the added `}` line); "no obvious style problems"
Dangling-else warning: 0 occurrences in the 29 new build logs (was 1 each at 15, 17, 21); pci.o was recompiled at 1,3,4,5,11,15,17,21.
No warning line of any kind in the 58 new build+cxltest logs (grep 'warning:|error:|Warning:' -> empty), i.e. no new warning.
checkpatch: only the known pre-existing items - pos 5 CHECK "Alignment should match open parenthesis" (+ the known ply
ModuleNotFoundError traceback in the SPDX check), pos 12 WARNING "Avoid unnecessary line continuations" + 3 CHECKs (trace.h).
kernel-doc counts identical at all 29 positions and the per-position logs are line-for-line identical to the previous run.
Note: $S/percommit-logs-squashed-r20/ still contains the previous run's NN-<oldhash>.* files for positions 2-29 (different
file names); only summary.txt and 01-11cf855c0.* were overwritten.  The comparison above used only the new-SHA files.

## Phase 4: built-in kernel ($S/src/linux-y-build detached at squashed-r20 = 1c4094943; $S/y-build20b.out, $S/y-build.log)
.config identical to $S/config-r20-y (cmp rc 0); `make olddefconfig` changed nothing.  `nice make -j3 CC="ccache gcc" bzImage`:
YBUILD EXIT 0, 24 s (only drivers/cxl/pci.o recompiled + relink; ccache), 0 warning lines in $S/y-build.log.
bzImage 15,816,192 bytes, $S/src/linux-y-build/arch/x86/boot/bzImage (03:26 UTC).

## Phase 5: QEMU cxl-tests (bash $S/run-cxl-tests20.sh; 03:26:46-03:35:25 = 8m39s for all eight boots under TCG, 2 vCPU/4G)
First boot came up without any fix (ssh ~60 s after launch; BOOT_TIMEOUT=600 unchanged).  "suites failed: 0", CXL-TESTS EXIT 0.
| suite | TAP ok | not ok | baseline (build-and-tests.md s.3) | dmesg Call Trace/BUG/WARNING/Oops |
| t1 dcd-basic             |  9 | 0 |  9/9  | 0 |
| t2 dcd-x8                | 12 | 0 | 12/12 | 0 |
| t3 dcd-volatile-only     | 12 | 0 | 12/12 | 0 |
| t4 dcd-nostatic          | 12 | 0 | 12/12 | 0 |
| t5 dcd-extents           | 23 | 0 | 23/23 | 0 |
| t6 dcd-tags              | 12 | 0 | 12/12 | 0 |
| t8 dcd-release-semantics | 26 | 0 | 26/26 | 0 |
| t9 dcd-two-regions       | 20 | 0 | 20/20 | 0 (1 expected refusal, below) |
Total 126 ok / 0 not-ok, identical counts to the r5-era baseline.  Only refusal line in any guest dmesg (expected by t9c):
  cxl_dax_region dax_region1: Tag 0f1e2d3c-4b5a-6978-8796-a5b4c3d2e1f0 already online on this host; refusing the group
Copies: $S/cxl-tests-logs-r20/ (t*.tap, t*.dmesg, run-all.out = stdout, console-last-t9.log = last guest console).

## Anomalies
None new.  Previous anomaly 1 (pci.c dangling-else) is fixed and confirmed gone at 15, 17, 21, in the two ndctl rebuilds and in the
=y build.  Previous anomaly 2 (checkpatch SPDX check "No module named 'ply'" at position 5) persists, harmless, unchanged.
No FAIL/Call Trace/BUG/WARNING/Oops in any ndctl log or guest dmesg.  No test, checkpatch or kernel-doc regression.

## Environment changes (all under $S; no kernel source, cxl-tests, dcd-v2-triage or main-repo change; nothing committed/pushed)
- New: $S/compare-percommit20b.py (copy of compare-percommit20.py pointing at the saved previous summary; label "vs prev r20").
- New backups: $S/percommit-logs-squashed-r20-prev-summary.txt, $S/ba-build-r20b-tip.log, $S/ba-build-r20b-half.log,
  $S/config-r20-y.before-olddefconfig (= config-r20-y), $S/y-build20b.out, $S/percommit20.{start,end}, $S/cxl-tests20.{start,end},
  $S/percommit20b-tags.txt, $S/cxl-tests-logs-r20/.
- Worktrees now: linux-build at cxl-half-r20 (dd00003f0), linux-percommit and linux-y-build at squashed-r20 (1c4094943).

## Logs
$S/ndctl-chain20.out, $S/ndctl-new-r20.log, $S/ndctl-full-r20.log, $S/ba-build.log (= last rebuild, cxl-half-r20)
$S/ndctl-extents20.out, $S/ndctl-extents-r20.log
$S/percommit20.out, $S/percommit-logs-squashed-r20/summary.txt (+ NN-hash.{build,cxltest,checkpatch,kerneldoc}.log, .patch)
$S/y-build20b.out, $S/y-build.log, $S/config-r20-y
$S/cxl-tests20.out, $S/cxl-tests-run20/results/*.tap|*.dmesg, $S/cxl-tests-run20/console.log, $S/cxl-tests-logs-r20/

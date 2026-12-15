# r21 verification (squashed-r21 = 90ff7c98b tip, cxl-half-r21 = 8749fdea6 position 20; 14 Dec 2026 21:08-21:48 UTC)
r21b (e42d530279 / 0d690e72b3) rewords one commit message on the same trees, so this report is r21b's.
Scripts: pipeline/percommit-build21.sh, ndctl-chain21.sh, ndctl-extents21.sh, y-build21.sh, run-cxl-tests21.sh, all
run unmodified by two agents; the new cxl-tests phases ran afterwards from a worktree.  Baseline = the r20 logs.

## Phase 1: per-commit loop (21:08-21:23, 15 min; logs/percommit-summary-squashed-r21.txt, logs/compare-percommit21.txt)
29/29 build=0 cxl_test=0 warnings=0; no warning:/error: line in any build or cxl_test log for drivers/cxl, drivers/dax,
include/cxl, tools/testing/cxl.  Kernel-doc identical to r20 at 28 positions; position 9 reports 2 instead of 0 because its
r21 form touches mbox.c, whose pre-existing upstream cxl_enumerate_cmds lines are what positions 8, 10-13, 15 and 29 report
in both rounds.  Checkpatch: identical totals at the 19 unchanged positions; at the 10 r21 positions 0 errors / 0 warnings /
0 checks, only "lines checked" moved (9: 38->78, 10: 395->393, 11: 633->647, 14: 183->190, 21: 678->663, 22: 437->378,
28: 240->244; 13, 20, 26 unchanged).  The CHECK at 5 and the WARNING + 3 CHECKs at 12 are the known pre-existing ones.

## Phase 2: ndctl chain at squashed-r21 (bash ndctl-chain21.sh; 21:09-21:24; dcd-v2-tests f1c2fb6; 30 fresh modules)
| run | Test: lines | CXL_DCD_EXIT | VNG EXIT | FAIL/Call Trace/BUG/WARNING | refusal lines | vs r20 |
| cxl-dcd-new.sh (logs/ndctl-new-tests-r21.log) | 6 | 0 | 0 | none | 0 | identical |
| full cxl-dcd.sh (logs/ndctl-cxl-dcd-r21.log) | 76 | 0 | 0 | none | 25 lines: 9 "already accepted; dropping group", 7 "names no owned extent", the rest the mock's | identical counts |
End-of-log dmesg grep, the five expected lines (decoder11.1 this boot, decoder17.1 in r20: enumeration only):
  cxl decoder11.1: Extent [range 0x0000000089000000-0x0000000089ffffff] already accepted; dropping group   (x2)
  cxl decoder11.1: Extent [range 0x0000000081000000-0x0000000081ffffff] already accepted; dropping group
  cxl_mock_mem cxl_mem.4: DC release [range 0x0000000082000000-0x0000000081ffffff] (11111111-...) names no owned extent; holding for retry
  cxl_mock_mem cxl_mem.4: Extent 0x80000000 not in accepted state
No "already online on this host" line in r20 or r21: the suite's duplicate cases repeat a range, not a tag that is
online (a repeated online tag would now log it), so the r21 pre-check is exercised only by the QEMU t9 suite below.

## Phase 3: extent-only suite at cxl-half-r21 (bash ndctl-extents21.sh; 21:24-21:31; ndctl-part-1 6c8626d)
| cxl-dcd.sh (logs/ndctl-extents-cxl-half-r21.log) | 40 | 0 | 0 | none | 25 lines, the same five messages (decoder17.0 / cxl_mem.2) | identical |

## Phase 4: =y kernel and the QEMU cxl-tests (y-build21.sh 21:31-21:32, ccache; run-cxl-tests21.sh 21:33-21:42, 9 min)
config pipeline/infra/config-r21-y is byte-identical to config-r20-y.  cxl-tests dcd-v2-tests 3ae0da4, qemu-anisa
dcd-v2-tests 73c7f41, 2 vCPU TCG, 4G.  Suites t1 t2 t3 t4 t5 t6 t8 t9: 126 ok, 0 not ok, "suites failed: 0"; every .tap
identical to r20's (logs/cxl-tests/r21/).  t9c's refusal is now logged by the memdev's Add path, where the r21 pre-check
sits, instead of the dax_region at online:
  cxl_pci 0000:df:00.0: Tag 0f1e2d3c-4b5a-6978-8796-a5b4c3d2e1f0 already online on this host; refusing the group
No WARNING/BUG/Oops/Call Trace/panic in any guest dmesg.

## Phase 5: the new cxl-tests phases (worktree src/cxl-tests-r21; ./dcd/run-all.sh t6 t8 t9, own RUNDIR and ssh port)
First run (6aa58cc, 21:42-21:47; logs/cxl-tests/r21-new-try1/): t9 27 ok / 0 not ok (t9c 6, t9f 3 new checks pass:
two Add DC Responses, no Release DC, QEMU dropped the refused offer, grp1 accepted in B after A released it).
t6 phases E/F (crash recovery via QMP system_reset) bailed: the rebooted kernel refuses the type3 device ("Fallback map 1
range register", "Range register decodes outside platform defined CXL ranges", endpoint probe -6), so no region could be
created; a QEMU reset gap (open-items.md E), the phases were dropped.  t8 phases H/I failed on the test's own claim:
dax_region/seed reads empty on a DC dax_region (open-items.md E), so no DAX device held the group and the release went
through; t8h now claims through `create` then `seed`, as daxctl does.
Second run (89d4c7c, 21:58-22:04; logs/cxl-tests/r21-new/): "suites failed: 0"; t6 12 ok, t8 46 ok, t9 27 ok, 0 not ok, no
skips, no WARNING/BUG/Oops/Call Trace/panic.  t8 H-J: create adds a seed, the claim gives the DAX device the group's size
(32M) and tag; the tag-based release tears nothing down, the kernel logs "DC release of tag 0f1e2d3c-... deferred: -16"
and sends no Release DC (QEMU's release status reads "Committed"); after size 0 + delete the extents are still there; the
second release removes the group with exactly one Release DC (status "Released").  t9: the 0x4802 count after phase C is
2 on the two memdevs with 0x4803 at 0, QEMU refuses to release the never-accepted range on mem1, and the re-offer of grp1
to B after A's release is accepted (B holds two groups).

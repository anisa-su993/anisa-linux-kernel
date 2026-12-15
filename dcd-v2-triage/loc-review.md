# Line-by-line review of the delivered branch against dcd-dax-v2 (maintainer's view)

Sections 1-3 are the review as written on r10 (10 Dec); section 4 records Anisa's decisions
and what r11/r12 did about them.

Measured on tag squashed-r10 against dcd-dax-v2 as fetched (`git diff --stat`):

| area | + | - | net |
|---|---|---|---|
| drivers/cxl | 408 | 111 | +297 |
| drivers/dax | 38 | 23 | +15 |
| include/cxl | 2 | 0 | +2 |
| Documentation | 64 | 30 | +34 |
| tools/testing/cxl (mock) | 133 | 44 | +89 |
| **total** | **645** | **208** | **+437** |

"+350" in the other review is the kernel side without the mock (+348).  Of the 448 added
driver/include lines, 134 are comment lines and 38 blank; 276 are code.

## 1. The forced-release redesign (point A)

What changed in behaviour, deliberately (open-items.md 17; sashiko D4/D5; Alison A64/A66):

- dcd-dax-v2 answered a Forced Capacity Release like a cooperative one: `cxl_rm_pending()`
  with a `forced` flag tore the group down and then sent a Release DC for the forced
  extents.  CXL r4.0 9.13.3.3 wants no response to a forced release and a compliant device
  refuses that command (the extents are no longer assigned); the mock accepted it only
  because it kept force-deleted extents in its accepted list (a mock bug, fixed).
- A forced release whose cache invalidation failed was *deferred* ("held for retry") by
  `cxl_flush_rm_tag_group()`, so the host kept mapping memory the device had reassigned.
  A forced release cannot be held: the capacity is gone whatever the host thinks.
- The forced remove allocated a `devs[]` array on the spot; -ENOMEM there also deferred a
  release that cannot be deferred.  The array is now built when the group comes online.
- When the device force-releases one member of a group the host must give up the whole
  group (a group is one allocation) and the device still counts the surviving siblings as
  the host's: they must go back with a Release DC.  dcd-dax-v2 never returned them.

The redesign makes the forced path and the overflow path the same code: drop the records,
re-read the extent list, give up every group with a member no longer listed, return the
listed siblings, panic only when the DAX layer refuses with -EBUSY (capacity in use).  The
records are not "ignored" in the sense of lost information: after a forced release the
extent list is the only authoritative state (9.13.3), and the records carry nothing the
list does not.  The one assumption is that the list reflects the removal by the time the
event is read, which follows from the event being logged after the removal.

**The A/B split is preserved.**  Verified at commit 13 of the CXL half on the delivered
branch ("cxl/mem: Read the extent list when the DC event log overflows", standalone):
`cxl_dc_resync()` still ends in
`else if (cxl_unlisted_group(mds, &listed)) panic("...forcibly released")`, byte for byte
the fetched behaviour, plus four lines that drop an open chain before the re-read.  Commit
4 of the CXL half still panics on any Forced Capacity Release record.  The DAX half (commit
16 of 30) is where the panic narrows to -EBUSY, as before; what it adds is the sibling
return and the error reporting.  The `cxl_flush_rm_tag_group()` stub in core.h returns
-ENXIO for the CXL half as before.

Cost of the redesign: about +108 net lines (mbox.c +75, extent.c +27, cxl.h +3, core.h +1,
dax/cxl.c -13, docs +15).  Of that, `stage_listed_members()` (33 lines) is the sibling
return, the resync loop body (~25) is the give-up/return/report sequence, the `devs[]`
array is 17 lines across three files, and `cxl_dc_resync()` as a 15-line wrapper exists so
the overflow path can drop an open chain before taking the shared body.  Could be shorter:
the two long comments (resync header 9 lines, `devs` allocation 5 lines) can lose half.
Nothing else in it is removable without losing the sibling return or the no-retry-on-forced
behaviour.

## 2. Every other change, with its justification

| # | change (where) | net | why a maintainer should carry it | shorter? |
|---|---|---|---|---|
| 2.1 | Failed host-sent Release DC reported at error level with range and tag: `cxl_report_release_failed()` + 3 callers (mbox.c), Richard paragraph + teardown sentence (cxl-driver.rst) | +34 code, +13 doc | A failed release strands capacity on the device as "the host's" with no retry; the fetched code logged it at `dev_dbg`, i.e. not at all.  Anisa's decision on Richard's retry question. | Comment 8 -> 3 lines (-5); the policy text already lives in cxl-driver.rst. |
| 2.2 | A66 (a): response allocated before the first teardown: `dc_response_size()`, `send_dc_response()` split out of `cxl_send_dc_response()`, `count_release_acks()`, pre-allocation in `cxl_rm_pending()`; one rst sentence | +45 code, +5 doc | Removes the only host-caused failure after groups are gone.  But that failure is -ENOMEM on a small GFP_KERNEL allocation, and `count_release_acks()` (31 lines) exists only to size it tightly: an upper-bound pass with its own correctness argument a reviewer must check. | **Yes, -33**: drop `count_release_acks()` and the `max(cnt, 1)` floor, allocate one full mailbox payload up front (`send_dc_response()` already More-chains a longer list).  Keeps the property Alison was told about at ~+12 net. |
| 2.3 | A66 (b): acks carry their tag (`stage_release_ack()` gains a parameter), refused chain command reported per extent | +10 | Without it a refused chain logs only "dcd event failed: -22"; the operator cannot tell which capacity is stranded.  Two of the 10 lines are the two call sites. | No. |
| 2.4 | Intra-chain duplicate/overlap detection: `tag_group_classify_extent()` factored out, `cxlr_dax_classify_extent()` also checks the group under construction and the chain's earlier groups (extent.c); overlap warning | +36 (+3 warn) | The v2 changelog claimed S7/A30 fixed; it was not.  A device offering a DPA twice inside one More-chain was accepted, and the device then refuses the whole Add response (8.2.10.9.9.3).  ndctl test_reject_chain_duplicate fails without it. | Comment 10 -> 5 (-5).  The overlap warning (3 lines) is optional; the duplicate case already logs. |
| 2.5 | Zero-length / wrapped release record refused (`cxl_resolve_extent()`) | +3 code, +2 doc | "Hardening nobody reported" is wrong on two counts: Alison (A60) and Sashiko (S11) both reported it, and the effect is not cosmetic: `range_contains()` with end < start matches every extent, so a zero-length record released a whole group (ndctl test_zero_length_release shows it).  Three lines. | No. |
| 2.6 | DC-chain devres action registered last in `cxl_mem_probe()` (mem.c) | +4 | A probe that fails while the port topology comes up is retried; the action ran on the failed attempt and dropped a chain cxl_pci was already processing. | Comment 4 -> 2 (-2). |
| 2.7 | DC event log read after fatal/failure/warning/info (mbox.c) | +1 | A fatal record must not wait behind extent processing.  One line moved, one comment line. | No. |
| 2.8 | Alignment gate judges the HPA the dax region maps (mbox.c) | +11 | PMD alignment matters where the mapping is, in HPA; HPA and DPA bases of a decoder may differ by 256 MiB multiples, which on an arm64 64K kernel (PMD_SIZE 512 MiB) is not PMD-aligned.  Valid because DC regions are 1-way only (region.c refuses other interleave_ways). | Comment 6 -> 3 and say "1-way, so the offset maps linearly" (-3). |
| 2.9 | D15: dynamic_ram_1 group re-evaluated when `cxl_event_config()` turns DCD off (pci.c) | +9 | Otherwise sysfs shows a DCD partition group for a device the driver has just decided not to run DCD on. | Comment 5 -> 3 (-2). |
| 2.10 | D16: `shareable`/`read_only` hidden until the DSMAS entry is applied (memdev.c, cdat.c, include/cxl, ABI, mock cxl.c) | +15 | Before the endpoint probe both files read 0, i.e. "non-shareable, writable", which ndctl takes at face value and writes the wrong decoder mode (the r8 run showed the failure mode).  Approved by Anisa after the qos_class alternative was weighed. | No. |
| 2.11 | fsdev_open() refuses writable opens of read-only capacity (dax/fsdev.c) | +5 | `dax_open()` already refuses them; the fsdev path silently let writes through to capacity the device drops them on. | No. |
| 2.12 | D12: tagged-claim rollback unregisters the mapping devices it created (dax/bus.c) | +11 | The rollback trimmed ranges but left mappingN devices behind under a registered dev_dax: stale sysfs and a second removal at device teardown. | No. |
| 2.13 | W=1 kernel-doc: parameters and Return: for dax_region_add/rm_resources, cxl_process_extent_list; "Return:" spelling in __dev_dax_resize | +18 | New exported functions with kernel-doc headers that warn under W=1 would be a review comment on day one. | No. |
| 2.14 | dax-driver.rst brought in line with the code (five sentences: no refcount, one all-or-none add, DAX asked before `cxl_rm_tag_group()`, no "device left with no backing", EACCES on non-DC uuid write) | +8 | Documentation that contradicts the code is worse than none. | No. |
| 2.15 | habanalabs: stray edit from the sharab->shareab rename reverted | 0 | Must not be posted. | - |
| 2.16 | Mock: strict `dc_accept_extent()` refuses an Add response that overlaps accepted capacity (mem.c) | +25 | Real devices and QEMU refuse it; without it the mock accepted the double report and test_reject_chain_duplicate passed by accident on the unfixed kernel. | Comment 5 -> 2 (-3). |
| 2.17 | Mock: extents allocated with kzalloc and freed when they leave the mock and at unbind; `devm_` dropped from the helper names | +16 | The devm allocations were never freed when an extent was erased from an xarray (leak on every delete/accept), and the names lied once devres was gone. | No; the renames are the churn that makes the names true. |
| 2.18 | Mock: `mock_dc_release()` validates all named extents first and fails the command whole; forced delete drops the extent from the accepted list | +11 | Device semantics the host now depends on: a refused Release DC fails as a whole (A66 report path), and a device that took capacity back no longer lists it (what the forced-release resync and test_forced_release observe). | No. |
| 2.19 | Mock: payload size checks in the four DC handlers; extent list bounded by the output payload and size_out set | +22 | Output bounding (+7): the mock wrote past the output buffer for a long list.  Input checks (+15): the mock indexes `extent_list[i]` for whatever list_size the host sent; a host bug corrupts the test kernel instead of failing the test. | **Optional -12**: the input `size_in` checks guard against the kernel under test being wrong, which is what the mock is for, but they are cheap and silent.  Keep the output bounding. |
| 2.20 | Mock: Clear Event Records handle range and count checks (D23/D25) | +12 | Out-of-range handle indexes `log->events[]` out of bounds; too many handles means the host clears records it never read. | **Optional -12** for the same reason as 2.19. |

## 3. What can be cut, and what it buys

| cut | lines | effect |
|---|---|---|
| A. 2.2: one-payload pre-allocation instead of `count_release_acks()` | -33 | Same guarantee to Alison, less to review. |
| B. Comments at 5-9 lines trimmed to 2-3 where cxl-driver.rst carries the reasoning (2.1, 2.4, 2.6, 2.8, 2.9, 2.16, resync header, `devs` allocation, `cxl_rm_pending()` header, `dc_response_size()`, `cxl_dax_group_rm()`) | -35 | No behaviour change. |
| C. Optional mock input checks (2.19 input half, 2.20) and the overlap warning (2.4) | -27 | Leaner mock; a kernel bug in those paths then corrupts the test kernel instead of failing a test. |

A + B bring the branch to about +370 (+280 kernel side); A + B + C to about +340 (+277).
Nothing in section 1 or in 2.3, 2.5, 2.10-2.14, 2.17, 2.18 is removable without reopening
a reported bug, a spec violation, a W=1 warning or a documentation contradiction.

## 4. Decisions (10 Dec) and the result, r12

Anisa: "just B and C for now. the mailbox can be quite large, so I don't think it makes sense
to alloc the full size up front" (cut A declined); then eight items to justify, change or drop.

| item | decision | what r11/r12 did |
|---|---|---|
| A: one-payload pre-allocation instead of `count_release_acks()` | declined | `count_release_acks()` stays (2.2) |
| B: long comments trimmed | applied | eleven comments cut to 2-3 lines (fixes-squashed.md 10 B) |
| C: mock input checks, D23/D25, overlap warning | applied | dropped (10 C); ndctl test no longer greps the warning |
| Zero-length / wrapped release record (2.5) | justified, kept | reported by A60 and S11; a zero-length record strictly inside an extent released the whole group |
| In-chain overlap check (2.4) | justified, kept | reported by A30 and S7; the device's refusal drops the whole chain, and recovered extents have no response to refuse |
| `group->devs` preallocation (section 1) | dropped | per-call array as in v2; the forced path panics on any failure, so -ENOMEM was already covered.  r12 makes the P16 changelog and both rst files say "panics when a group cannot be removed, which the DAX layer refuses only for capacity in use" |
| HPA alignment (2.8) | changed as suggested | check moved into `cxl_validate_extent()`, gate and second region walk deleted; P07 is +18 lines in extent.c |
| Devres move (2.6) | kept, placement fixed | block right after the EDAC registration; unbind order is irrelevant under the memdev device lock |
| `cxl_report_release_failed()` (2.1, 2.3) | changed as suggested | helper gone; one `dev_err` per failed command at five sites; `stage_release_ack()` back to two arguments |
| "a release of any member releases the group (9.13.3)" | citation removed | host policy, not a spec statement; the comment says "since the host releases a group whole" |
| `fsdev_open()` as the D14 fix (2.11) | traced, kept | FUSE's backing-device open takes an fd opened on /dev/daxX.Y through `fsdev_open()`, so a rw famfs mount gets no backing device; a read-only open still yields a dax_device FUSE writes through unchecked, the gap the changelog names |

Measured on tag squashed-r12 against dcd-dax-v2 (`git diff --stat`):

| area | + | - | net |
|---|---|---|---|
| drivers/cxl | 336 | 153 | +183 |
| drivers/dax | 31 | 4 | +27 |
| include/cxl | 2 | 0 | +2 |
| Documentation | 66 | 32 | +34 |
| tools/testing/cxl (mock) | 100 | 41 | +59 |
| **total** | **535** | **230** | **+305** |

Kernel side without the mock: +435/-189 = +246 (was +348).  Of the 369 added driver/include
lines, 89 are comment lines and 32 blank; 248 are code (was 276).  r10 -> r12 is 8 files
+95/-227 in code and comments plus the four r12 doc lines.

r13 (11 Dec): the reorder and the mock's self-enable change no line at the tip; the A97 rename
changes 6 lines in place.  Against dcd-dax-v2 the branch is 17 files +541/-236 (r12: +535/-230).

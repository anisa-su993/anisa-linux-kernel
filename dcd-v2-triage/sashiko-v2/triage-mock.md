# Sashiko v2 findings on the cxl_test mock (patches 19 and 20): triage

Code read at the posted tip (`/tmp/claude-0/s/907188311055/scratchpad/src/linux-review`,
HEAD = bc0bf0abbf5 "tools/testing/cxl: Add DC Regions to mock mem data"; patch 19 =
f95fcfb03b9 "tools/testing/cxl: Make event logs dynamic").  Line numbers are
tools/testing/cxl/test/mem.c at that tip unless another file is named.  The ndctl suite is
test/cxl-dcd.sh on branch ndctl-part-2 (/home/user/anisa-ndctl).  Prior decisions:
dcd-v2-triage/sashiko-sweep.md (rows D22-D39), sashiko-triage-r19.md (CXL #37-#42),
sashiko-triage-r21f.md (CXL #25-#41), fixes-squashed.md 8.8/8.9/10 and the r20/r21 position-20
entries.

| Patch | Finding (tool's title) | Sev | Verdict |
|---|---|---|---|
| 19 | #1 off-by-one event log capacity and extra FAIL event alter test output | Medium | DISAGREE (consequence); capacity nit = D22, already decided |
| 19 | #2 OOB log->events[] access and invalid free in mock_clear_event() | Medium | ALREADY-DECIDED (D23/D25, dropped r11; r21f CXL #25/#27) |
| 19 | #3 LIFO devres teardown causes UAF on runtime events in mock_get_event() | Medium | REAL (low: raw-ioctl-only window), same item as P20 #5 |
| 19 | #4 undrained events and ev_status on OOM in cxl_mock_event_trigger() | Low | NIT |
| 19 | #5 TOCTOU race in mock_clear_event() drops unreported nr_overflow | Low | NIT (concurrent writers only; suite is sequential) |
| 20 | #1 dc_response_out_of_order() rejects sorted shared tag groups | Medium | REAL (latent; the suite never injects a shareable group out of seq order) |
| 20 | #2 mock_add_dc_response() mutates state without rollback on error | Medium | ALREADY-DECIDED (D36) |
| 20 | #3 static UUID in pre_ext_info[] collides across mock regions | Medium | DESIGN (one non-shareable memdev under test at a time) |
| 20 | #4 missing cmd->size_in and extent_list_size checks in DC mbox handlers | Medium | ALREADY-DECIDED (D34 input half, dropped r11) |
| 20 | #5 post-probe devm_kmemdup() in log_dc_event() causes teardown UAF | Medium | REAL (low), same as P19 #3 |
| 20 | #6 TOCTOU and lock-splitting races in DC extent injection and clear | Medium | ALREADY-DECIDED (r19 CXL #38/#40; r21f CXL #30-#39) |
| 20 | #7 unused shared field and duplicate dc_inject_shared_extent | Low | ALREADY-DECIDED (D27; r19 CXL #41) |
| 20 | #8 dc_accept_extent() returns -ENOMEM for missing extents | Low | ALREADY-DECIDED (D28; r21f CXL #28) |
| 20 | #9 __dc_del_extent_store() deletes extents before tag validation | Low | NIT |
| 20 | #10 zero-length deletes erase containing extents in mock mem | Low | NIT |
| 20 | #11 format specifier mismatch for ARRAY_SIZE() in inject_prev_extents() | Low | ALREADY-DECIDED (D32), trivial to take |
| 20 | #12 unchecked u64 start + length overflow in DC extent overlap checks | Low | NIT |
| 20 | #13 cxl_mock_mem_probe() enables DCD on CXL 1.1 cxl_rcd devices | Low | DESIGN |
| 20 | #14 broken error handling in mark_extent_sent() and __dc_inject_extent_store() | Low | ALREADY-DECIDED (r19 CXL #38) |
| 20 | #15 dc_lose_extent_store() mutates state before fallible log_dc_event() | Low | NIT |
| 20 | #16 race in dc_lose_extent_store() can drop overflow flag before resync | Low | NIT (same race as P19 #5) |
| 20 | #17 mock_get_dc_config() omits tail and mischecks size_out | Low | NIT |

---

## Patch 19: tools/testing/cxl: Make event logs dynamic

### P19 #1 (Medium) off-by-one event log capacity and extra FAIL event alter test output

**Verdict: DISAGREE on the consequence; the capacity observation is D22 (NIT, already decided).**

Evidence.
- Capacity: `CXL_TEST_EVENT_CNT_MAX 16`, `CXL_TEST_EVENT_ARRAY_SIZE 17` (mem.c:162-164);
  `event_inc_handle()` maps 0 to 1 (:249-255); `init_event_log()` starts both handles at 1
  (:2322-2328); `mes_add_event()` overflows when `event_inc_handle(last) == current` (:273).
  Slots 1..16 minus the sentinel = 15 stored records.  The tool is right that the usable depth is
  15 (sashiko-sweep.md D22 said the same; NIT, "rename/comment").
- Insertions: the old `cxl_mock_add_event_logs()` (v7.4-rc7 mem.c:537-558) put 17 records in
  FAIL with a 15-deep static array (`nr_events + 1 > CXL_TEST_EVENT_CNT_MAX`, old :238); the new
  one (:614-648) puts 18 in (one extra mem_module at :615).  So 3 overflow, not 2, and the mix of
  delivered records shifts as the tool computes.
- What the test measures: ndctl test/cxl-events.sh:7-11 expects `num_overflow_expected=1`,
  `num_fatal_expected=2`, `num_failure_expected=16`, `num_info_expected=3`, counted as
  `grep -c "cxl_overflow"` and `grep -c "log=Failure"` etc. over the trace (:75-78).  The host
  emits one `trace_cxl_overflow()` per Get Event that carries the flag (mbox.c:1943-1944) and the
  flag is reset by the first Clear (mem.c:413-414), so one overflow line; `cxl_overflow`'s
  TP_printk prints `log=%s` (trace.h:210), so the Failure count is 15 records + 1 overflow line =
  16 before and after.  Record types and `overflow_err_count` are not checked.  The expected
  counts are unchanged; "breaking existing event tests" does not follow.
- Unverified: no recorded run of cxl-events.sh in dcd-v2-triage (build-and-tests.md logs only
  cxl-dcd.sh); the equality above is by arithmetic.  The commit is Ira's as fetched
  (fixes-squashed.md 8.8).

Draft reply.
> The depth is 15 usable slots, yes (index 0 is unused and one slot is the full/empty
> sentinel); the name overstates it by one and I can add a comment.  The event test does not
> check record types or the overflow count, though: test/cxl-events.sh counts trace lines per log
> and the single cxl_overflow line, and those are 3/16/2/1 with either the old 17 insertions or
> the new 18, since the FAIL log delivers 15 records plus the overflow line both ways.  So the
> output the test expects is preserved.

### P19 #2 (Medium) OOB log->events[] access and invalid free in mock_clear_event()

**Verdict: ALREADY-DECIDED** (sashiko-sweep.md D23/D25; applied r5, dropped r11 on Anisa's call,
fixes-squashed.md 8.8 and section 10; r21f CXL #25/#27 "dropped on her call").

Evidence.  The code is as the tool reads it: the order check stops at `handle != log->last_handle`
without requiring `nr == pl->nr_recs` (:398-410); the clear loop then passes every one of
`pl->nr_recs` handles to `mes_del_event()` (:418-419), which indexes `log->events[handle]` with a
u16 against a 17-entry array (:290-313).  Reachable only through a RAW
`CXL_MBOX_OP_CLEAR_EVENT_RECORD` (not in `cxl_disabled_raw_commands[]`, mbox.c:100-115; needs
CONFIG_CXL_MEM_RAW_COMMANDS).  The driver under test always clears what it was given.  The
standing decision is that input checks in the mock guard against the kernel under test being
wrong, which is what the mock is for.

Draft reply.
> Agreed on the mechanics; it takes a raw Clear Event Records ioctl with handles the device
> never returned.  I dropped the mock's input validation on purpose in an earlier round: the
> mock models a device the kernel talks to correctly, and the checks were only ever guarding
> against the kernel under test being wrong, which the tests themselves cover.  I'd rather keep
> it that way than grow the mock a second validation layer.

### P19 #3 (Medium) LIFO devres teardown causes UAF on runtime events in mock_get_event()

**Verdict: REAL (low priority).**  The lifetime claim is correct; the only reader that can
hit the window is a raw ioctl concurrent with an unbind.

Evidence (lifetime).
- Probe order: `cxl_mock_add_event_logs()` (:2454) runs before `devm_cxl_add_classdev()`
  (:2458), which registers `cxl_memdev_unregister` as a devres action on the same `dev`
  (memdev.c:853-861).  Probe-time records are therefore released after the memdev is gone: fine.
- Runtime records are `devm_kmemdup(dev, ...)` from `add_event_from_static()` (:573-588, via
  `event_trigger_store`) and `log_dc_event()` (:2615), i.e. devres nodes added after the
  classdev node, so `devres_release_all()` (dd.c `device_unbind_cleanup()`) frees them before
  `cxl_memdev_unregister()` runs `cxl_memdev_shutdown()` (memdev.c:845-851), which is what stops
  `cxl_memdev_ioctl()` (memdev.c:966-975, `cxlmd->cxlds` under `cxl_memdev_rwsem`).  Nothing
  NULLs `log->events[]` on the way (no `.remove`; `mdata` is the first devm allocation and is
  freed last).  `mes_del_event()` then calls `devm_kfree()` on a node that is gone: `WARN_ON` in
  `devm_kfree()`.
- Who can read in the window: the sysfs knobs are gone first (`device_remove()` removes
  `drv->dev_groups` before `drv->remove`/`device_unbind_cleanup()`, dd.c:611-620 and
  `__device_release_driver`), and no worker calls `cxl_mem_get_event_records()` for the mock
  (grep of mbox.c/extent.c: none; the mock fakes the irq synchronously inside the store,
  :2634).  That leaves a RAW `GET_EVENT_RECORD`/`CLEAR_EVENT_RECORD` ioctl (both raw-allowed,
  mbox.c:100-115) racing the unbind, with CONFIG_CXL_MEM_RAW_COMMANDS.  In the suite the records
  are drained and cleared inside the store, so `events[]` is empty by the time the store
  returns; the dangling pointer exists only for records the host failed to clear.
- Same family as D26 (extents were devm-allocated after the classdev; fixed in r5 with plain
  kzalloc/kfree and `release_dc_ext()` registered before the classdev, fixes-squashed.md 8.9).
  The event records were left on devm.

Fix sketch.  `kmemdup()`/`kfree()` in `add_event_from_static()`, `log_dc_event()`,
`mes_add_event()`'s overflow path and `mes_del_event()`; free whatever is still in
`log->events[]` from a devm action registered next to `init_event_log()` (before
`devm_cxl_add_classdev()`), exactly as `release_dc_ext()` does for the extent xarrays.  About
15 lines, position 19 (the P20 hunk in `log_dc_event()` follows).

Draft reply.
> You're right about the order: records queued from sysfs after probe are devres nodes younger
> than the memdev's, so they are freed before cxl_memdev_unregister() closes the ioctl path,
> and a raw Get Event Records racing an unbind could read them (the sysfs side can't: the
> attributes are removed before devres runs, and the mock drains synchronously).  I moved the
> extent bookkeeping off devm for the same reason in an earlier round and should have done
> the event records too.  v3 allocates them with kmemdup()/kfree() and frees what is left in
> the logs from an action registered before the classdev.

### P19 #4 (Low) undrained events and ev_status on OOM in cxl_mock_event_trigger()

**Verdict: NIT.**

Evidence.  `cxl_mock_add_event_logs()` (:590-650) chains `rc = rc ?: ...` and sets
`mes->ev_status` bits regardless; `cxl_mock_event_trigger()` (:655-666) returns on error without
draining.  Only a failed ~100-byte GFP_KERNEL allocation gets there; the leftover records are
simply delivered on the next trigger, and a status bit for an empty log makes the host read an
empty log (`record_count` 0, :327-383).  No test consequence.

Draft reply.
> That path only runs if a small GFP_KERNEL allocation fails inside the test module; the
> leftovers are delivered by the next trigger and a status bit for an empty log just reads
> zero records.  I'll leave it.

### P19 #5 (Low) TOCTOU race in mock_clear_event() drops unreported nr_overflow

**Verdict: NIT** (needs a concurrent writer; the suite is sequential).

Evidence.  `mes_add_event()` bumps `nr_overflow` under `log->lock` (:273-278);
`mock_clear_event()` zeroes it unconditionally (:413-414); the host's Get and Clear are separate
commands (mbox.c:1913-1957).  The sequence requires an `event_trigger` or `dc_lose_extent` store
on another CPU between the host's Get and Clear.  Every cxl-dcd.sh / cxl-events.sh store blocks
until the host has drained (the fake irq is synchronous, :2634), so the suite never has two
writers.  P20 #16 is the same race seen from `dc_lose_extent_store()`.

Draft reply.
> Only with two writers to the mock's sysfs at once; each store drains the log synchronously
> before it returns, and the tests are sequential.  Not something I want to model in the mock.

---

## Patch 20: tools/testing/cxl: Add DC Regions to mock mem data

### P20 #1 (Medium) dc_response_out_of_order() rejects sorted shared tag groups

**Verdict: REAL (latent).**  The mock would refuse a response the host legitimately sends for a
shareable group offered out of shared_extn_seq order.  The suite never does that, so it passes
today.

Evidence.
- Host order: `cxl_add_pending()` sorts each tag group by `shared_extn_seq` before the response
  (mbox.c:1591-1595, `list_sort(NULL, &group, extent_seq_compare)`; comparator :1392-1407), and
  `cxl_validate_extent()` requires the *sorted* group to be exactly 0..n-1
  (extent.c:318-323 "A shareable group, sorted, is exactly 0..n-1"); cxl-driver.rst:700-706
  says the same ("That order is the Shared Extent Sequence Number ... a non-shareable group
  keeps the order in which the extents arrived").  So the host deliberately accepts a shareable
  group whose records arrive 1,0 and answers 0,1.
- Mock order: `mark_extent_sent()` stamps `offer_seq` in inject order (:2643-2660);
  `dc_response_out_of_order()` finds the previous entry with the same uuid and returns
  `prev->offer_seq > ext->offer_seq` (:2033-2044); `mock_add_dc_response()` fails with -EINVAL at
  that entry after accepting entries 0..i-1 and without `dc_clear_sent()` (:2046-2077).
- Trace for inject seq=1 (offer N) then seq=0 (offer N+1), same tag, on the shareable memdev:
  host response [seq0, seq1]; at i=1 prev = seq0 with offer N+1 > N -> -EINVAL ->
  `cxl_add_pending()` `discard_chain_groups()` (mbox.c:1614-1618): the host drops the chain
  while the mock keeps seq0 in `dc_accepted_exts` and seq1 in `dc_sent_extents`.  Desync, as
  the tool says.
- Suite: every shareable inject is ascending: test_shared_extent_inject seq 0 then 1
  (cxl-dcd.sh:1442-1446), test_seq_integrity_gap 0 then 2 (:1474-1478; refused by the host
  before any response), test_shared_group_all_or_nothing 0 then 1 (:1192-1196; refused whole),
  then a single seq 0.  Not exercised; the r20 per-tag change (D35) fixed the cross-tag case
  only.

Fix sketch.  In `dc_response_out_of_order()`, compare `shared_extn_seq` instead of `offer_seq`
when the extents are on the shareable partition (the mock knows: `mdata->mds->cxlds.serial ==
MOCK_DC_SHAREABLE_SERIAL`, or `cxlds->part[].shareable`), keep `offer_seq` for non-shareable
groups, and say so in the comment above it (:2028-2032).  Alternatively refuse, at inject time,
a shareable extent whose seq is lower than one already offered under the same tag, so the mock
models a device that offers in seq order; the first is smaller and matches the host's rule.

Draft reply.
> Correct.  The host orders a shareable group by shared_extn_seq before answering and checks
> 0..n-1 on the sorted list, so a device that offered seq 1 before seq 0 gets a response in seq
> order, and the mock's per-tag offer-order check would refuse it and leave the two sides
> disagreeing.  The current tests inject shareable extents in seq order, which is why they
> pass.  In v3 the mock compares shared_extn_seq for extents on the shareable partition and
> offer order only for non-shareable groups, matching what the host does.

### P20 #2 (Medium) mock_add_dc_response() mutates state without rollback on error

**Verdict: ALREADY-DECIDED** (sashiko-sweep.md D36: NIT/robustness; r21f CXL #30-#39 "partial
commit").

Evidence.  As described: `dc_accept_extent()` commits per entry (:733-770: insert into accepted,
erase from sent, bump generation) and `mock_add_dc_response()` returns at the first failure
(:2067-2070), skipping `dc_clear_sent()`.  A mid-list failure needs the host's and the mock's
views to differ already (an unoffered extent, or overlap with an accepted one the host does not
hold), which the host's own validation prevents in the suite; the only new way to get there is
P20 #1.  `mock_dc_release()` was made validate-first in r5 (:2127-2155) because the zero-length
case needed it (D39); the Add side was left.

Draft reply.
> The Add side commits entry by entry, yes.  Today the only way to fail at entry i > 0 is for
> the host to name something the device never offered, which the host's own checks rule out,
> so I left it as is when I made Release validate first.  If the seq-order fix in v3 touches
> the function I'll make it check the whole list before accepting any of it, the same shape as
> mock_dc_release().

### P20 #3 (Medium) static UUID in pre_ext_info[] collides across mock regions

**Verdict: DESIGN** (fixture: one non-shareable memdev hosts a region at a time).

Evidence.
- `pre_ext_info[]` (:788-800) is injected on every memdev with `pdev->id != 0`
  (`cxl_mock_dc_partition_setup()`, :884-896) with the same tag; `cxl_build_tag_group()` refuses
  a tag already online host-wide (mbox.c:1473-1478, `cxl_tag_online()` extent.c:89-93) and for a
  recovered group with -EBUSY logs "recovered group repeats a tag or range the host holds;
  dropping it" without a Release DC (mbox.c:1519-1527, the r21 decision in
  sashiko-triage-r21f.md item 5).  So a second region on a second non-shareable mock memdev
  would recover the untagged pre-extent and drop the tagged one, which then stays in that
  memdev's `dc_accepted_exts` (and `new_extent_valid()` refuses to re-offer that start).  The
  mechanism the tool describes is right.
- The suite picks exactly one non-shareable memdev (`mem`) and the shareable one, breaking at
  the first pair (cxl-dcd.sh:1649-1688); every two-region test uses the same memdev
  (test_two_regions :1211, test_group_spanning_regions :1229), and the shareable memdev has no
  pre-extents.  The tag is a constant in the suite too (`pre_ext_tag`, cxl-dcd.sh:21), so a
  per-device UUID would need a matching ndctl change.

Draft reply.
> That is how the fixture is set up: one non-shareable memdev hosts a region at a time, the
> shareable one has no pre-injected extents, and the test suite claims the tagged pre-extent
> by a fixed UUID.  Two regions on two non-shareable mock memdevs would indeed make the second
> recovery hit the host-wide tag rule and the tagged pre-extent would stay with that device.
> No test does that; if one is added, the pre-injected tag gets a per-device suffix along with
> the constant in the ndctl test.

### P20 #4 (Medium) missing cmd->size_in and extent_list_size checks in DC mbox handlers

**Verdict: ALREADY-DECIDED** (sashiko-sweep.md D34 input half: applied r5, dropped r11 on
Anisa's call, fixes-squashed.md 10 and open-items.md 21; r21f CXL #30-#39 "size_in").

Evidence.  None of `mock_get_dc_config()` (:1901), `mock_get_dc_extent_list()` (:1936),
`mock_add_dc_response()` (:2046) or `mock_dc_release()` (:2127) checks `size_in`;
`cxl_mbox_cmd_ctor()` leaves `payload_in` NULL for `in_size` 0 (mbox.c).  `GET_DC_CONFIG` and
`GET_DC_EXTENT_LIST` are raw-allowed, `ADD_DC_RESPONSE`/`RELEASE_DC` only with `raw_allow_all`
(mbox.c:113-114, 334).  The `int i` vs `u32 list_size` comparison is the same raw-only class.
The driver under test always sends a complete payload.  Output bounding (D34's other half) was
applied in r5 (:1947-1952).

Draft reply.
> Same answer as for the event-log handler: these need a raw command with a short payload, and
> I took the mock's input checks back out in an earlier round because the mock stands in for a
> device the kernel talks to correctly.  The output side is bounded by size_out, which is the
> half that protects the kernel's buffer.

### P20 #5 (Medium) post-probe devm_kmemdup() in log_dc_event() causes teardown UAF

**Verdict: REAL (low), the same defect as P19 #3** (`log_dc_event()`'s `devm_kmemdup()` at
:2615 is one of the two runtime allocators).  Evidence, fix and reply as P19 #3; the fix lands in
position 19 and the `log_dc_event()` hunk follows at 20.

Draft reply.
> Same root cause as your note on patch 19; v3 takes the event records off devm in both
> places and frees what is left in the logs from an action registered before the classdev.

### P20 #6 (Medium) TOCTOU and lock-splitting races in DC extent injection and clear

**Verdict: ALREADY-DECIDED** (sashiko-triage-r19.md CXL #38 and #40: test nits, "the ndctl
tests are sequential"; r21f CXL #30-#39 "races": decline).

Evidence.  `ext_lock` is taken separately by `new_extent_valid()` (:2567), `add_fm_extent()`
(:723-731), `mark_extent_sent()` (:2648) and inside the response handler (:2052); a non-More
response frees everything in `dc_sent_extents` (`dc_clear_sent()`, :1996-2008).  The
interleaving the tool draws is possible with two concurrent writers to `dc_inject_extent`.
Every store drains synchronously (:2634) and the suite writes one knob at a time.

Draft reply.
> Yes, the knobs are not safe against each other: two injects racing can have the first
> response wipe the second offer.  They are test knobs driven one at a time by a shell script
> that waits for each store to return, and I'd rather not put a long-held lock across the fake
> interrupt to make concurrent shell writers work.  Documented limitation of the mock.

### P20 #7 (Low) unused shared field and duplicate dc_inject_shared_extent

**Verdict: ALREADY-DECIDED** (sashiko-sweep.md D27 NIT; r19 CXL #41 = D27; r21f "write-only
`shared`").

Evidence.  `extent->shared` is written at :712 and read nowhere (grep).  Sharing comes from the
partition flag the mock CDAT parser stamps by serial (tools/testing/cxl/test/cxl.c:1678-1681).
The attribute itself is used by the suite (`inject_shared_extent`, cxl-dcd.sh:154-173), so it
stays; dropping the field is a two-line cleanup.

Draft reply.
> The field is dead, agreed; what makes an inject "shared" is the partition flag the mock CDAT
> parser sets on the memdev with the shareable serial, not the attribute.  The attribute stays
> because the test suite writes it, and I'll drop the unused field.

### P20 #8 (Low) dc_accept_extent() returns -ENOMEM for missing extents

**Verdict: ALREADY-DECIDED** (sashiko-sweep.md D28 NIT; r21f CXL #28 "mock error code nit").
:741-746.  `cxl_internal_send_cmd()` returns the mock's errno straight (a negative
`mbox_send` return short-circuits before `return_code` is looked at), so the unset
`return_code` has no effect.  Trivial to make -EINVAL if the function is touched for P20 #1.

Draft reply.
> -EINVAL is the right code; I'll change it while I'm in that function.

### P20 #9 (Low) __dc_del_extent_store() deletes extents before tag validation

**Verdict: NIT** (malformed test input only).

Evidence.  `dc_delete_extent()` (:2079-2107) and, for a forced release, `dc_drop_accepted()`
(:2109-2125) run before `log_dc_event()` parses the tag (:2868, parse at :2625).  The non-forced
path touches only `dc_fm_extents`, which is empty in practice (inject moves an extent to sent
at once, :2755; D38), so nothing is lost.  The forced path can drop an accepted extent and then
fail to log the record if the UUID is malformed, leaving the host holding capacity the mock no
longer lists, until the next resync.  Only a mistyped tag in a test gets there; the suite's tags
are constants.

Draft reply.
> Only a malformed UUID in the forced-release knob reaches that; the ordinary release path
> changes nothing before the record is built.  Cheap enough to parse the tag first, I'll do that
> in v3.

### P20 #10 (Low) zero-length deletes erase containing extents in mock mem

**Verdict: NIT** (the suite's zero-length test is unaffected; a forced zero-length delete is
unused).

Evidence.  With `length == 0`, `end == start` and `start < extent_end && ext->dpa_start < end`
(:2098) is true for an FM extent strictly containing `start`; `dc_drop_accepted()`'s
`continue` test (:2117-2118) likewise passes for a containing accepted extent.
test_zero_length_release (cxl-dcd.sh:1097-1128) writes `dc_del_extent` with length 0 inside an
accepted extent: `dc_delete_extent()` walks `dc_fm_extents` only, which is empty, so the extent
survives, as the test asserts (`check_extent_cnt 1`).  `dc_force_del_extent` is written with the
full length everywhere (`force_remove_extent`, :369-377; test_forced_release :1562-1596).

Draft reply.
> True for the half-open test with length 0.  The zero-length release test only uses the
> non-forced knob, which at that point has nothing to match, so the test still means what it
> says.  I'll add an early return for a zero length to both helpers.

### P20 #11 (Low) format specifier mismatch for ARRAY_SIZE() in inject_prev_extents()

**Verdict: ALREADY-DECIDED** (sashiko-sweep.md D32 NIT).  :820-821 prints `ARRAY_SIZE()` with
`%ld`.  One character; take it in v3.

Draft reply.
> %zu, will fix.

### P20 #12 (Low) unchecked u64 start + length overflow in DC extent overlap checks

**Verdict: NIT.**

Evidence.  `new_extent_valid()` (:2554-2592) and the overlap tests use plain additions.  A
wrapping range injected on purpose is refused by the host before any response:
`cxl_validate_extent()` rejects `!length || start_dpa + length - 1 < start_dpa` (extent.c:275)
and anything not inside the endpoint decoder (extent.c:308); the group is dropped and the
non-More response clears the offer (`dc_clear_sent()`).  So the mock's unchecked sums never
reach `dc_accept_extent()` for such an extent; `dc_delete_extent()` missing a wrapped FM entry
only matters if one was added, which requires the same bad input.

Draft reply.
> A wrapping range never gets as far as the mock's accept path: the host refuses it on
> validation and the response clears the offer.  I'll leave the mock's arithmetic alone.

### P20 #13 (Low) cxl_mock_mem_probe() enables DCD on CXL 1.1 cxl_rcd devices

**Verdict: DESIGN.**

Evidence.  The mock enables DCD for all of its memdevs on purpose (:2425-2430, the comment
explains why: `cxl_walk_cel()` keeps it off until the DAX half).  The `cxl_rcd` platform devices
get ids `NR_MEM_MULTI + NR_MEM_SINGLE + i` (cxl.c:2086-2091), never 0, so the id-0 shareable
fixture (:2386-2389) is not affected.  The suite picks the first non-shareable candidate with a
matching root decoder and stops (cxl-dcd.sh:1649-1688); it has passed with the RCD present in
every recorded run.  Whether the RCD could ever be that candidate (memdev numbering is
async-probe order) is unverified; gating on `cxlds->rcd` would make the fixture deterministic
but nothing needs it today.  The real driver has no RCD gate on DCD either (no `rcd` in
mbox.c/pci.c's DCD paths); a real RCD simply would not advertise the DC commands in its CEL.

Draft reply.
> The mock turns DCD on for every memdev it creates, deliberately, since the production path
> keeps it off until the DAX half lands; the RCD mocks get a partition too but no test selects
> them (their platform ids are above the cxl_mem ones, so the id-0 fixture is unaffected).  A
> real 1.1 device would not list the DC commands in its CEL.  I can gate it on cxlds->rcd if
> people prefer the mock to be strict about that.

### P20 #14 (Low) broken error handling in mark_extent_sent() and __dc_inject_extent_store()

**Verdict: ALREADY-DECIDED** (sashiko-triage-r19.md CXL #38: test nit, "two concurrent injects
of one start"; r21f CXL #30-#39).

Evidence.  `mark_extent_sent()` is void and frees on `xa_insert()` failure (:2655-2659);
`__dc_inject_extent_store()` logs regardless (:2755-2756).  The "concurrent delete" branch is
P20 #6.  The second half (log fails after mark): `add_fm_extent()` already parsed the same tag
string (:703-708), so `log_dc_event()`'s `parse_tag()` cannot fail there; only its 100-byte
allocation can, after which the extent sits in `dc_sent_extents` until the next non-More
response clears it (:1996-2008).

Draft reply.
> Both branches need either two concurrent writers or a failed small allocation; the tag is
> already parsed by the time mark_extent_sent() runs, so that cannot fail late.  A stuck offer
> is cleared by the next response.  I'll have mark_extent_sent() return an error so the store
> fails instead of logging an event for nothing, but it won't change a test.

### P20 #15 (Low) dc_lose_extent_store() mutates state before fallible log_dc_event()

**Verdict: NIT.**  :2898-2926: the erase, generation bump and `nr_overflow++` precede
`log_dc_event()`, whose only failure is the allocation at :2615 (the tag is "").  On -ENOMEM the
mock has lost the extent and counted an overflow with no record, until the next record carries
the flag.  Test-module allocation failure only.

Draft reply.
> Only if the record allocation fails; the next record would carry the overflow flag anyway.
> Leaving it.

### P20 #16 (Low) race in dc_lose_extent_store() can drop overflow flag before resync

**Verdict: NIT** (same race as P19 #5, seen from the other side).  Sequentially the flow is
`nr_overflow++` (:2919-2920), then `log_dc_event()` -> `mes_add_event()` -> the fake irq, whose
first Get sees the flag and the record together (:364-375), and `cxl_mem_get_records_log()`
sets `resync` (mbox.c:1943-1945).  test_log_overflow and test_log_overflow_group pass that way
(cxl-dcd.sh:1513-1560).  Losing the flag needs a host drain of the DC log running on another
CPU between the two statements, i.e. a second concurrent knob write.

Draft reply.
> Needs a concurrent drain of the DC log between the two statements, which only another
> simultaneous knob write can start; the tests are sequential and the overflow tests see the
> flag with the record.  Same answer as for the event-log race.

### P20 #17 (Low) mock_get_dc_config() omits tail and mischecks size_out

**Verdict: NIT.**

Evidence.  The host does not read the tail: `cxl_get_dc_config()` sets `min_out` to the fixed
header and checks `size_out >= struct_size(dc_resp, partition, partitions_returned)` only, with
the comment "The trailing extent/tag counts (CXL r4.0 Table 8-346) are not read" (mbox.c, in
`cxl_get_dc_config()`); cxlmem.h:793 says the same.  The `size_out` check against
`partition_requested` before clamping by `start_partition_index` (:1911-1913) can only refuse a
raw command with a buffer smaller than one descriptor; the driver sends a `payload_size` buffer.
Appending a zeroed `struct cxl_mbox_get_dc_config_tail` would make the mock spec-shaped at
no cost, if wanted.

Draft reply.
> The driver never reads the tail (cxl_get_dc_config() checks only the header plus the
> returned descriptors), so the short payload changes nothing for it, and the size check can
> only refuse a raw caller with a buffer smaller than one descriptor.  I can append a zeroed
> tail so the mock matches Table 8-346; it's cosmetic.

---

## Summary: REAL items

1. **P19 #3 = P20 #5 (low): runtime event records are devres nodes younger than the memdev's.**
   `add_event_from_static()` (:573-588) and `log_dc_event()` (:2615) `devm_kmemdup()` after
   `devm_cxl_add_classdev()` (:2458), so an unbind frees them before `cxl_memdev_unregister()`
   closes the ioctl path (memdev.c:845-861, 966-975); `log->events[]` keeps the pointers and
   `mes_del_event()` would `devm_kfree()` a released node.  Reachable only by a raw
   Get/Clear Event Records ioctl racing the unbind (sysfs knobs are removed first, no worker
   reads the mock log).  Fix: `kmemdup()`/`kfree()` plus a devm action registered before the
   classdev that frees what is left in the logs, as `release_dc_ext()` does for extents (D26).
   Position 19 (+ the `log_dc_event()` hunk at 20).
2. **P20 #1 (latent): `dc_response_out_of_order()` (:2033-2044) checks offer order per tag,
   but the host answers a shareable group sorted by `shared_extn_seq` (mbox.c:1591-1595,
   extent.c:318-323, cxl-driver.rst:700-706).**  A shareable group injected seq 1 then seq 0
   is refused with -EINVAL after the first entry was accepted, and `cxl_add_pending()` drops the
   chain: mock and host disagree.  The suite always injects seq ascending
   (cxl-dcd.sh:1192-1196, 1442-1446, 1474-1478), so nothing fails today.  Fix: compare
   `shared_extn_seq` for extents on the shareable partition, `offer_seq` otherwise; fix the
   comment at :2028-2032.  Position 20.  While there: validate-first in `mock_add_dc_response()`
   (D36), -EINVAL in `dc_accept_extent()` (D28), `%zu` (D32), drop the dead `shared` field (D27),
   parse the tag before mutating in `__dc_del_extent_store()` (#9), zero-length early return
   (#10): all one-liners with no test impact.

Everything else is a repeat of a decided item (D23/D25, D27, D28, D32, D34, D36, r19 CXL
#38/#40/#41), a concurrency scenario the sequential suite cannot produce, an allocation-failure
path in a test module, or a fixture choice (one non-shareable memdev under test; DCD on for all
mock memdevs).  P19 #1's "breaks existing event tests" is refuted by what cxl-events.sh
counts (per-log trace lines and one overflow line, unchanged at 3/16/2/1).

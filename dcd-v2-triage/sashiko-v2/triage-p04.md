# Sashiko v2 findings, patch 04 "cxl/mem: Introduce DC event handlers": triage

Source: /tmp/claude-0/s/907188311055/scratchpad/lore-v2/sashiko-p04.txt (9 findings).
Code read at the posted tip, /tmp/claude-0/s/907188311055/scratchpad/src/linux-review (HEAD =
patch 20, bc0bf0abbf5; patch 04 = 8ea62c71067).  Line numbers are HEAD's.  Prior decisions:
dcd-v2-triage/{sashiko-triage-r21f.md, sashiko-triage-r19.md, sashiko-sweep.md, open-items.md}.

| # | Finding (tool's title) | Sev | Verdict |
|---|---|---|---|
| 1 | cxl/pci: data race and livelock in cxl_event_thread() on mds->dcd_supported | High | REAL (narrow window, permanent spin) |
| 2 | cxl: open DC event chains survive AER reset recovery and SBR | Medium | REAL (narrow; the devres action covers the detach, not the reset) |
| 3 | cxl: DCD records processed before cxl_clear_event_record() replay on failure | Medium | REAL (needs a failed Clear Event Records) |
| 4 | cxl: per-record device_lock lets cxl_drop_dc_chain() split an active chain | Medium | ALREADY-DECIDED (r19 CXL #3/#5, r21f CXL #2/#3; design) |
| 5 | cxl/mbox: holding log_lock across DCD handling blocks Fatal event logs | Medium | DESIGN (base-tree serialisation; Changes item 5 wording is about one drain pass) |
| 6 | cxl/mbox: cxl_send_dc_response() does not serialize More-chained payloads | Medium | ALREADY-DECIDED (A15, cover letter "Not changed in v2, still open"); nothing new |
| 7 | cxl: cxl_dcd_dsmas_missing() disables DCD while leaving DCD IRQ armed | Medium | ALREADY-DECIDED (r19 DAX #19, r21f DAX 13: v3 candidate) |
| 8 | cxl: undisclosed RAW mailbox blocking of DCD response opcodes | Low | REAL, documentation only (commit message and the rationale comment omit it; code is intentional) |
| 9 | cxl: handle_dcd_chain_event() retains staged extents after ENOMEM discard | Low | NIT (safe to apply, three lines) |

## 1. Data race and livelock in cxl_event_thread() on mds->dcd_supported (High)

Verdict: REAL.  The window is small, the consequence is a kernel thread that never returns.

Evidence:
- drivers/cxl/pci.c:536 `u32 mask = cxl_event_drain_mask(host_bridge, mds);` is computed once,
  before the loop; :541-555 `do { status = readl(...); status &= mask; if (!status) break; ...
  cxl_mem_get_event_records(mds, status); } while (status);`.
- drivers/cxl/pci.c:524 `if (cxl_dcd_supported(mds)) mask |= CXLDEV_EVENT_STATUS_DCD;`
- drivers/cxl/core/mbox.c:1986 `if (cxl_dcd_supported(mds) && (status & CXLDEV_EVENT_STATUS_DCD))
  cxl_mem_get_records_log(mds, CXL_EVENT_TYPE_DCD);` re-tests the flag.
- Writers: drivers/cxl/core/cdat.c:292 cxl_disable_dcd() from cxl_dcd_dsmas_missing() (endpoint
  port probe, long after cxl_pci armed the DCD vector), drivers/cxl/pci.c:703 from cxl_irqsetup()
  after the standard vectors were requested at :694-697.  cxlmem.h:956-964: plain bool read and
  write, no READ_ONCE/WRITE_ONCE (r19 CXL #8 called the race benign; the loop structure makes it
  not benign).
- Sequence: the thread takes mask with the DCD bit; cxl_disable_dcd() lands before :1986; the
  DCD log is not read or cleared, so the Event Status DCD bit stays set in hardware; every
  iteration reads a non-zero `status & mask` and skips the log again.  The loop has no other exit
  (cond_resched() only), so the IRQ thread spins for good and devm_free_irq() on cxl_pci unbind
  waits for it.
- Only reachable while a DCD record is pending in the device log at the moment DCD is disabled
  (endpoint port probe with a no-DSMAS CDAT, or the cxl_irqsetup() fallback at probe).  The
  mock (tools/testing/cxl/test/mem.c:664, :2474, :2638) calls cxl_mem_get_event_records()
  directly, not through this loop, so cxl_test cannot hit it.

Fix sketch (patch 04, pci.c): evaluate the drain mask inside the loop (move :536 into the
do-while before the readl), so an iteration after cxl_disable_dcd() masks the DCD bit off and
breaks; or drop the `cxl_dcd_supported(mds) &&` at mbox.c:1986 and let the caller's mask alone
decide, which also drains and clears a DCD log left behind by a late disable (its extents are
refused: no DC region resolves).  Either is one or two lines.  READ_ONCE()/WRITE_ONCE() in the
two cxlmem.h helpers for KCSAN while there.

Draft reply:
> Right, the mask is taken once at the top of cxl_event_thread() and cxl_mem_get_event_records()
> tests mds->dcd_supported again, so a cxl_disable_dcd() from the endpoint port probe (no DSMAS
> for the DC partition) between the two leaves the DCD status bit set with nobody reading that
> log, and the `while (status)` loop never exits.  It needs a DCD record pending at that exact
> moment, but once it happens the IRQ thread spins forever.  For v3 I will recompute the mask
> on every pass of the loop so a late disable masks the DCD bit off on the next iteration, and
> annotate the flag accesses.

## 2. Open DC event chains survive AER reset recovery and SBR (Medium)

Verdict: REAL, narrow.  The v2 devres action covers what its comment says, the detach; it
does not cover records that arrive between the detach and the re-attach, nor a reset that does
not detach.

Evidence:
- What the devres action covers: drivers/cxl/mem.c:186-196 registers cxl_drop_dc_chain() late in
  cxl_mem_probe(); it runs when cxl_mem detaches: unbind, and drivers/cxl/core/ras.c:319/:327
  `device_release_driver(dev)` in cxl_error_detected() before returning PCI_ERS_RESULT_NEED_RESET.
  drivers/cxl/core/mbox.c:1357-1371 cxl_drop_dc_chain() aborts whatever is open at that moment.
- What it does not cover: handle_dcd_chain_event() (mbox.c:1811 `guard(device)(&mds->cxlds.cxlmd->dev)`)
  never tests `cxlmd->dev.driver`; a record arriving after the detach is staged (:1830-1832) and
  kept (:1834-1837).  cxl_slot_reset() (drivers/cxl/pci.c:1086-1097) does pci_restore_state() and
  device_attach(); nothing on the bind side clears mds->dc_chain (the commit message says "a later
  bind must not flush it", meaning the drop happens at detach).  cxl_reset_done() (pci.c:1123-1147)
  neither detaches cxl_mem nor touches the chain.  cxl_pci's event IRQ and mailbox stay up across
  both (cxl_pci is not unbound by either path).
- Window: for pci_channel_io_normal + UE (ras.c:317-321) the device is live between
  device_release_driver() and the bus reset pcie_do_recovery() issues, so a More=1 record can be
  fetched and staged then; for the frozen case the link is down until pci_restore_state(), so I
  could not confirm a record can arrive (unverified on hardware; the code has no guard either way).
  An SBR through sysfs `reset` with a chain open is the simpler case.
- Consequence: after the reset the device has forgotten the chain; the stale extents sit in
  pending_extents with event_type set, and the next record of that type continues them (:1815
  `list_empty(...) && !chain->discard` is false).  At More=0, cxl_add_pending() (:1560-1631) lists
  every extent that validates in one Add DC Response; a stale range inside a DC region created
  after the reset is listed although the device never offered it post-reset, the device rejects
  the response, and :1618-1621 `discard_chain_groups(chain)` loses the genuine offer with it.  With
  no region yet (the usual state right after a reset, decoders wiped) every extent is refused and
  the only cost is a wrong empty response.  A plain unbind/rebind without a reset is not a bug:
  the device still knows the chain and its closing record arrives after the rebind, so continuing
  it there is right.  (r21f CXL #3 "records staged while cxl_mem is unbound" decided that part;
  this finding's reset angle is new.)

Fix sketch (patch 04, pci.c): call cxl_drop_dc_chain(mds) from cxl_slot_reset() before
device_attach() and from cxl_reset_done() (unconditionally, or next to the SBR detection; an FLR
does not touch CXL.mem state but dropping a chain that is almost never open costs nothing).
cxl_drop_dc_chain() is already exported for cxl_mem.  Since the device has just been reset, the
empty Add response it sends for an open add chain will fail; either accept the dev_dbg or give
cxl_drop_dc_chain() a "silent" variant for the reset callers.

Draft reply:
> The devres action drops the chain that is open when cxl_mem detaches, which is what AER's
> error_detected() does before the reset.  You are right that it does not cover a More=1 record
> fetched between that detach and slot_reset(), nor an SBR, which does not detach cxl_mem at all:
> both leave pre-reset extents staged in mds->dc_chain for the next chain of the same type to
> pick up, and the device no longer knows them.  For v3 I will drop the chain from
> cxl_slot_reset() before the re-attach and from cxl_reset_done(), using the same
> cxl_drop_dc_chain().

## 3. DCD records processed before cxl_clear_event_record(); replay on failure (Medium)

Verdict: REAL.  Needs Clear Event Records to fail (kvzalloc at mbox.c:1061, or the device), so
rare; the effect is a second response for an already answered chain.

Evidence:
- drivers/cxl/core/mbox.c:1934-1939: the per-record loop calls cxl_handle_dcd_event_records()
  for a DCD payload; :1947 `rc = cxl_clear_event_record(mds, type, payload);` comes after;
  :1948-1953 on failure logs and `break`s with the records still in the device log.
- drivers/cxl/pci.c:541-555: the thread re-reads the status register, the DCD bit is still set,
  cxl_mem_get_event_records() re-fetches the same records (Get Event Records does not consume).
  That re-fetch-until-clear-succeeds loop is base-tree behaviour for trace records; the series
  makes the handling side-effectful.
- Replay effects at HEAD: More=1 records are staged a second time (:1830-1832); if the batch
  held the closing record, the first pass already sent the response and onlined the groups
  (:1614-1628), and the second pass re-stages the same extents, cxl_build_tag_group() refuses the
  group (:1473-1479 cxl_tag_online() -> -EBUSY, or extent.c:531-539 CXL_EXT_DUPLICATE -> -EEXIST)
  and :1614 sends a second, empty Add DC Response for a chain the device has already closed.  For
  a release batch, the second pass resolves the extents as untracked (:1757-1760, -ENXIO) and
  sends a second Release DC naming capacity the device no longer counts as the host's, which the
  device refuses, producing the :1787 "Failed to release ... capacity stays assigned" error for
  capacity that was released fine.
- cxl_clear_event_record() (:1040-1107) only reads `get_pl` (record_count, each record's handle)
  and writes its own kvzalloc'ed payload, so reordering is safe for the payload contents.

Fix sketch (patch 04, mbox.c cxl_mem_get_records_log()): keep the trace loop where it is, issue
cxl_clear_event_record() and `break` on failure as now, then run the DCD handler loop over the
same payload only after the clear succeeded.  A batch whose clear failed is re-fetched and
handled once the clear goes through; a chain is never staged or answered twice.

Draft reply:
> Agreed.  If Clear Event Records fails the thread re-fetches the batch and, as written, stages
> the same extents again and answers an already-answered chain a second time (the device refuses
> that response, and for a release the host then logs a failure for capacity that was released).
> cxl_clear_event_record() only reads the Get payload, so for v3 I will handle the DC records of
> a batch after its clear has succeeded; a batch whose clear fails is handled when it is
> re-fetched and cleared.

## 4. Per-record device_lock lets cxl_drop_dc_chain() split an active chain (Medium)

Verdict: ALREADY-DECIDED.  r19 CXL #3/#5 ("aborted chain's tail becomes a new chain",
"unbind between two records"), r21f CXL #2 ("by design: the device no longer knows the chain;
comment above the function").  The diagram is accurate; the disposition stands.

Evidence:
- mbox.c:1811-1812: device lock then chain lock, per record; mbox.c:1910/:1957 log_lock spans the
  batch but cxl_mem unbind does not take it.  mbox.c:1364-1371 cxl_drop_dc_chain() under the
  chain lock only; :1306-1315 clear_pending_extents() sets `discard = false`, so :1815 opens a new
  chain for the tail.
- Tail effects at HEAD: Add tail -> cxl_add_pending() with no region (cxl_mem unbound tears the
  endpoint down) refuses every extent, empty response (a second response for the chain).  Release
  tail -> every extent resolves -ENXIO (:1757-1760) -> acknowledged as untracked; the device may
  refuse the Release DC (unbind already returned the host's groups) and :1787 logs an error.
  Neither leaves the host holding capacity; the device sees two responses to one chain.
- Commit message of patch 04 and cxl-driver.rst:735-741 state the drop on detach as the
  behaviour.  A real fix is the "skip until More=0" state distinct from `discard` noted in r19,
  surviving the rebind; not for v2.

Draft reply:
> That split is the documented behaviour when the memdev driver goes away mid-chain: the drop
> on detach refuses what was staged, and the tail is handled on its own, with nothing to accept
> (no endpoint, no region) for an add and nothing owned for a release, so the host never ends up
> holding capacity from it; the device does see two responses.  Making the tail skip to its
> closing record needs a chain state that survives the rebind; I would rather keep that for a
> follow-up than grow this patch.

## 5. Holding log_lock across DCD handling blocks Fatal event logs (Medium)

Verdict: DESIGN.  The observation is correct; the serialisation is the base tree's single event
buffer and lock, and the Changes item 5 claim is about ordering within one drain pass.

Evidence:
- mbox.c:1910 `mutex_lock(&mds->event.log_lock);` ... :1957 `mutex_unlock(...)` around the whole
  do-while, including :1937-1939 (handler: device lock :1811, region/dpa locks :1850-1851,
  mailbox responses).  cxlmem.h:252-256: `@log_lock: Serialize event_buf and log use`; pci.c:476-488
  one buffer per memdev.  Pre-series, a long Informational drain holds the same lock against a
  Fatal thread the same way.
- mbox.c:1973-1988: within one call the four standard logs are drained before the DCD log, which
  is what Changes item 5 and the comment at :1985 describe.  A Fatal interrupt on another vector
  does wait for the DCD drain in progress; the wait is bounded by one DCD batch plus its
  responses.  Nothing acts on a Fatal record beyond tracing it, so the cost is trace latency.
- No lock inversion: log_lock is taken only in cxl_mem_get_records_log(); its callers (pci.c:552,
  :799, mock) hold no memdev device lock, and cxl_mem_probe() does not drain logs.

Fix if ever wanted: a second buffer and lock for the DCD log (allocate in
cxl_mem_alloc_event_buf(), pick by type in cxl_mem_get_records_log()), so a DCD drain never holds
the standard logs' lock.  Not a correctness issue; optional for v3.

Draft reply:
> Correct: the ordering only applies within one pass of the thread, and a Fatal interrupt on
> another vector waits on log_lock for the DCD batch in progress, as it already waits for a long
> Informational drain today, because the logs share one buffer.  The wait is one batch and its
> responses, and a Fatal record is only traced.  Giving the DC log its own buffer and lock is a
> reasonable follow-up; I will reword the changelog item to say the ordering is within a pass.

## 6. cxl_send_dc_response() does not serialize More-chained payloads (Medium)

Verdict: ALREADY-DECIDED, open on the list (open-items.md B.5 / A15; cover letter "Not changed in
v2, still open on the list"; reply drafted in replies/alison-schofield.md).  The finding adds no
failure the open item does not already name (device rejecting the grouped command).

Evidence:
- mbox.c:1176-1177 `send_one_response(cxl_mbox, response, opcode, pl_index, pl_index < cnt ?
  CXL_DCD_EVENT_MORE : 0)`; each goes through cxl_internal_send_cmd() -> pci.c:160-174, mbox_mutex
  per command.  Only reached when a response outgrows one payload (dc_response_size() :1130-1145:
  about ten extents with a 256-byte payload).
- DC responses do not interleave among themselves: handle_dcd_chain_event() holds the chain lock
  (:1812) and the region read lock for add (:1850) and release (:1731); region teardown's Release
  DC runs under the region write lock; cxl_dc_chain_abort() takes the region read lock (:1348) for
  the same reason.  Unrelated commands (user ioctl, poison read) can run between two payloads;
  that is the open spec question.
- The finding's suggested fix, holding cxl_mbox->mbox_mutex across the sequence from cxl_core,
  would deadlock as written: __cxl_pci_mbox_send_cmd() takes that mutex itself (pci.c:160); it
  needs a new "locked multi-command" mailbox entry point, which is the cost the author wants the
  spec reading settled before paying.

Draft reply:
> This is the question Alison raised on v1 and the cover letter lists as still open: the DC
> responses never interleave among themselves (chain lock, and the teardown's Release DC under
> the region lock), unrelated commands can run between two payloads of one response.  Holding
> mbox_mutex from the core is not possible as is, the pci mailbox takes it per command, so it
> would mean a new multi-command entry point; I would like the reading of Table 8-352 settled on
> the list first and then do that in v3 if it is required.

## 7. cxl_dcd_dsmas_missing() disables DCD while leaving the DCD IRQ armed (Medium)

Verdict: ALREADY-DECIDED (r19 DAX #19 "valid design gap, base-tree code"; r21f DAX 13 "harmless;
v3 could disable the interrupt").

Evidence:
- cdat.c:278-295: cxl_disable_dcd() and cxl_memdev_update_perf() only; no Set Event Interrupt
  Policy (the Get/Set policy helpers are static in cxl_pci, pci.c:578-660).  pci.c:699-711 the
  cxl_irqsetup() failure path does clear `policy->dcd_settings` and tell the device.
- After the disable, pci.c:524 drops the DCD bit from the mask and a DCD-only interrupt returns
  IRQ_NONE (:556); the log is left undrained and offers unanswered (the FM times out).  No
  memory-safety effect.  Note the interaction with finding 1: the same disable is the trigger for
  the livelock, so fixing 1 matters more than this one.
- Not Alison's [1] item as far as the triage record shows (A15/A17 are the patch 04 items); the
  finding's attribution is unverified.

Draft reply:
> Known gap, in the base tree's cxl_dcd_dsmas_missing(): it turns DCD off in software and the
> device keeps its DCD interrupt policy, so those interrupts are ignored and the log is left to
> the device.  Clearing the policy needs the Get/Set Event Interrupt Policy helpers moved from
> cxl_pci into the core; I plan that as its own patch for v3 rather than inside this one.

## 8. Undisclosed RAW mailbox blocking of DCD response opcodes (Low)

Verdict: REAL, documentation only.  The code change is intentional (standing decision d) and is
disclosed in the cover letter and in the patch's Changes list below `---`; the finding is right
that the permanent commit message and the rationale comment say nothing.

Evidence:
- mbox.c:113-114 the two opcodes in cxl_disabled_raw_commands[]; the comment :74-99 lists a
  rationale for every other entry (ACTIVATE_FW, SET_PARTITION_INFO, SET_LSA, SET_SHUTDOWN_STATE,
  SCAN_MEDIA, POISON, FEATURES) and none for ADD_DC_RESPONSE / RELEASE_DC.
- `git log -1 --format=%B 8ea62c71067`: no mention of RAW above `---`; Changes item 7 below it
  and cover-letter-cxl-v2.md:232-235 have it (the posted mail, lore-v2/t.mbox:2120-2121, same).

Fix sketch (patch 04): one paragraph in the commit message ("The Add Dynamic Capacity Response
and Release Dynamic Capacity commands are refused on the RAW mailbox path: a raw release hands
back DPA under a live mapping, a raw response accepts an offer the host never tracked.") and a
matching entry in the comment above cxl_disabled_raw_commands[].

Draft reply:
> Fair: the reason is in the changelog below the fold and in the cover letter but not in the
> commit message or in the rationale comment above the array.  v3 adds both: a raw Release DC
> hands DPA back under a live mapping and a raw Add DC Response accepts an offer the host never
> tracked, the same class of host/device desynchronisation Set Partition Info is blocked for.

## 9. handle_dcd_chain_event() retains staged extents after ENOMEM discard (Low)

Verdict: NIT.  True and harmless; freeing early is safe and tiny.

Evidence:
- mbox.c:1830-1832 sets `chain->discard` on a staging failure and keeps the nodes staged so far;
  they are freed at the closing record by cxl_dc_chain_abort() -> clear_pending_extents()
  (:1839-1842, :1306-1315).  Nothing reads pending_extents while `discard` is set: the new-chain
  test :1815 checks `!chain->discard`, cxl_drop_dc_chain() :1369-1370 checks `discard` too.
- The retained memory is one small node per record of the failing chain; its effect on the later
  kvzalloc() in cxl_clear_event_record() is negligible.

Fix sketch (optional, patch 04): when setting `discard`, free the list (a `drop_extent_group()`
style loop over pending_extents) so a discarded chain holds no memory until More=0.

Draft reply:
> True, the nodes staged before the failure are only freed at the closing record; nothing looks
> at them once discard is set, so freeing them at that point is safe.  It is a few lines, I will
> fold it in.

## Summary: REAL items

1. (High) cxl_event_thread() caches the drain mask before its loop while cxl_mem_get_event_records()
   re-tests mds->dcd_supported: a cxl_disable_dcd() in between with a DCD record pending livelocks
   the IRQ thread.  Fix: recompute the mask per iteration (pci.c:536 into the loop) or drop the
   flag test at mbox.c:1986; annotate the flag accesses.
2. (Medium) A chain is dropped when cxl_mem detaches, but a More=1 record fetched between AER's
   detach and slot_reset(), or any chain open across an SBR (no detach), stays staged for the next
   post-reset chain to continue.  Fix: cxl_drop_dc_chain(mds) from cxl_slot_reset() before
   device_attach() and from cxl_reset_done().
3. (Medium) DC records are handled before Clear Event Records; if the clear fails the batch is
   re-fetched and re-handled (double staging, a second response for a closed chain).  Fix: handle
   the DC records of a batch after its clear succeeded (cxl_clear_event_record() only reads the Get
   payload).
4. (Low, doc only) The RAW-path refusal of the two DCD response opcodes is intentional but absent
   from the commit message and from the rationale comment above cxl_disabled_raw_commands[]; add
   both.

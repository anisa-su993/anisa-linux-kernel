# Audit of dcd-v2-triage/replies/jonathan-cameron.md and richard-cheng.md

Tree: /home/user/anisa-linux-kernel, series tag `squashed-r19` (base 6628e7d4c6), v1 = `origin/dcd-dax-v1`.
Every claim was checked against `git show <sha>:<path>` / `git log -1 --format=%B <sha>` at the position
named below; no report file was trusted.

Positions used (`git rev-list --reverse 6628e7d4c6..squashed-r19`):

| pos | sha | subject |
|---|---|---|
| 02 | dac7a2a2217a | cxl/port: Add dynamic capacity options to endpoint decoder mode |
| 03 | e868db4c0a59 | cxl/region: Add dynamic DAX region support |
| 04 | 093e07a14130 | cxl/mem: Introduce DC event handlers |
| 05 | d7301e5877c4 | cxl/extent: Handle DC Add Capacity events |
| 10 | 8b52b9c1395d | cxl/extent: Handle DC Release Capacity events |
| 11 | bac9655504d1 | cxl/region: Read existing extents when the dax region probes |
| 13 | ddf14dda6131 | cxl/mem: Read the extent list when the DC event log overflows |
| 14 | 8179f32bde52 | Documentation/cxl: Document DCD extent handling |
| 20 | be2a87c49e54 | tools/testing/cxl: Add DC Regions to mock mem data |
| 21 | a379d0e69c47 | cxl + dax: Surface dax_resources on DCD Add Capacity events |
| 22 | 0560a7f2a20e | cxl + dax: Release dax_resources on DCD Release Capacity events |
| 29 | 8c79bdcbdbf9 | cxl/mem: Enable dynamic capacity support |
| 30 (tip) | 991ec730908f | .github: add ndctl-test-runner |

NOTE on the position map given in the task: v1 01..14 do NOT map one-to-one onto v2 01..14. v1-05 is the
dropped watchdog ("cxl/mem: Add 20 second timeout for stalled DC event chains"), so v1-06..13 are v2-05..12,
and v2-13 (overflow re-read) is new. Richard's "patch 06" (v1 Add Capacity) is therefore v2 position 05 and
his "patch 11" (v1 Release Capacity) is v2 position 10; Jonathan's patch 02/03/04 are v2 02/03/04. v1
positions used for v1-behaviour checks: v1-04 a99f73a285c9, v1-11 c06037b04fce.

Numbering convention of every "patch NN" in the two drafts (none of my verdicts depended on the
number; each section was located in v2 by SUBJECT):
- jonathan-cameron.md: section headers "[PATCH v1 02/14]", "03/14", "04/14", "05/14" and the snip-notes'
  "patch 02/03/04" are v1 mail numbers; 02-04 are the same positions in v2, 05 is the dropped watchdog
  (no v2 position). No draft text in this file names a patch by v2 number.
- richard-cheng.md: "[PATCH v1 06/14]", "[PATCH v1 11/14]" and L3 "patches 06 and 11" are v1 mail
  numbers = v2 positions 05 (Add) and 10 (Release). The body never says "patch NN"; it says "the first
  patch of the DAX half" (= v2 position 21) and "at the end of this series" (= v2 positions 15-20).
- matrix-items.md / matrix-verdicts.md use the v1 numbering (P05 = watchdog, P06 = Add, P11 = Release,
  P12 = Read existing extents), and their per-patch shas are from the fetched branches, not squashed-r19
  (see section 4).

## 1. Summary

| file | claims checked | VERIFIED | INACCURATE | NOT-FOUND | N/A |
|---|---|---|---|---|---|
| dcd-v2-triage/replies/jonathan-cameron.md | 23 | 17 | 2 | 0 | 4 |
| dcd-v2-triage/replies/richard-cheng.md | 22 | 18 | 2 | 0 | 2 |

INACCURATE:
- JC-02 (jonathan-cameron.md L35-36, J2): snip-note calls it "the cxlds comment"; the v2 comment says "@mds is NULL".
- JC-08 (jonathan-cameron.md L112-113, J7): "panics when a forced release names capacity the host holds" — the CXL half panics on ANY Forced Capacity Release record, unconditionally.
- RC-13 (richard-cheng.md L112-114, R2): "finds a memdev's groups ... by (its dax region and that region's endpoint decoder)" — the lookup matches `group->cxlr_dax->cxlmd`, the memdev, not the decoder.
- RC-15 (richard-cheng.md L123-126, R2): the unbind in cxlr_dax_unregister() is not under cxl_rwsem.region for write; the write lock, the invalidation and the per-group Release DC are in cxl_dax_region_release_groups().

## 2. Claims

### dcd-v2-triage/replies/jonathan-cameron.md

| id | lines | item | claim | verdict | evidence |
|---|---|---|---|---|---|
| JC-01 | 5-6 | – | all four mails already have on-list replies (4 Dec, 21 Nov), lore msgs 47/51/53 | N/A | about the mailing list, not the tree; no lore copies in the repo (dcd-v2-triage/ has none). |
| JC-02 | 35-36 | J2 | "done in v2 (the cxlds comment in cxled_dcd_enabled())" | INACCURATE | pos 02 drivers/cxl/core/core.h:30 `/* Type-2 devices have no memdev state, so @mds is NULL for them */` directly above `static inline bool cxled_dcd_enabled(...)`. Same at tip. The comment is about @mds; "cxlds" appears nowhere in it (v1 wording "nothing else leaves @cxlds NULL here" is gone). Function name correct. |
| JC-03 | 26, 185 | J1 | "shareable spelling everywhere" | VERIFIED | pos 02 drivers/cxl/core/port.c:211-216 `cxl_dc_modes[] = { "dynamic_ram", "dynamic_ram_shareable", "dynamic_ram_ro", "dynamic_ram_shareable_ro" }`; hdm.c 3x shareable, sysfs-bus-cxl 4x shareable, 0 hits for `dynamic_ram_shared`; `git grep -i sharable squashed-r19` hits only unrelated fwctl/arm files. Remaining "shared" in cxl/dax are the spec field `shared_extn_seq`, the mock's `bool shared` and ordinary prose. |
| JC-04 | 57-58 | J3 | changelog sentence "seed that claims no capacity" | VERIFIED | `git log -1 --format=%B e868db4c0a59`: "a seed that claims no capacity, as the device has not offered any yet." |
| JC-05 | 69-70 | J4 | `__free()` for the put_device() in store_targetN() | VERIFIED | pos 03 region.c:2439-2440 `struct device *dev __free(put_device) = bus_find_device_by_name(&cxl_bus_type, NULL, buf);` inside `store_targetN()`; no `out:` label; changelog item 2 says the same. |
| JC-06 | 81-82 | J5 | local variable for part[part] lookups in construct_region() | VERIFIED | pos 03 region.c:3836 `const struct cxl_dpa_partition *dpa_part;` 3841 `dpa_part = &cxlds->part[part];` used at 3843/3856/3859. |
| JC-07 | 103 | J6 | discard flag for a staging failure mid-chain | VERIFIED | pos 04 mbox.c:1300-1302 `if (chain->discard \|\| stage_pending_extent(...)) chain->discard = true;` 1309-1312 `if (chain->discard) { cxl_dc_chain_abort(mds); return -ENOMEM; }` (at the closing record). |
| JC-08 | 112-113 | J7 | "The CXL half still panics when a forced release names capacity the host holds" | INACCURATE | pos 04 mbox.c:1345-1346 and pos 14 mbox.c:1832-1833: `case DCD_FORCED_CAPACITY_RELEASE: panic("%s: DC capacity forcibly released\n", dev_name(dev));` — unconditional, before any lookup; a forced release of capacity the host does NOT hold (e.g. crash leftover) also panics. (pos 13 cxl_dc_resync() is the only place that panics conditionally, on `cxl_unlisted_group()`.) |
| JC-09 | 113-118 | J7 | DAX half: re-reads extent list, gives up every group with a member the device no longer lists, without a response | VERIFIED | pos 22 removes the panic case (`-case DCD_FORCED_CAPACITY_RELEASE: panic(...)`, `+case DCD_FORCED_CAPACITY_RELEASE: rc = handle_dcd_chain_event()`); tip mbox.c:1851-1858 forced -> `__cxl_dc_resync(mds); rc = 0;` (records never answered); tip mbox.c:2643 `while ((group = cxl_unlisted_group(mds, &listed)))` ... `cxl_flush_rm_tag_group(group, true)`. |
| JC-10 | 118-120 | J7 | still-listed members returned with a Release DC (release of one member releases the group) | VERIFIED | tip mbox.c:2650 `cnt = stage_listed_members(group, &listed, &acks);` 2655-2657 `cxl_send_dc_response(mds, CXL_MBOX_OP_RELEASE_DC, &acks)`; stage_listed_members() (1624-1653) stages only members found in the device list. |
| JC-11 | 120-122 | J7 | host panics when a group cannot be removed; DAX refuses only while a dax device is built over it | VERIFIED | tip mbox.c:2651-2653 `if (cxl_flush_rm_tag_group(group, true)) panic("%s: DC capacity forcibly released\n", ...)`; drivers/dax/bus.c:355-359 `if (r && r->use_cnt) return -EBUSY;` in dax_region_rm_resources(); use_cnt++ at bus.c:1127 when a dev_dax range is allocated. (Note: an -ENOMEM from cxl_dax_group_rm()'s kmalloc_array also panics; the P22 changelog uses the same "refuses only for capacity in use" wording.) |
| JC-12 | 122-123 | J7 | documentation says so in both series | VERIFIED | pos 14 cxl-driver.rst:812-814 "A Forced Capacity Release event means the device has already taken the capacity back. The host can neither agree to it nor refuse it, and panics."; tip cxl-driver.rst:823-834 (re-read, removed without a response, still-listed members returned, "a group that cannot be removed panics the host"); tip dax-driver.rst:145-149. |
| JC-13 | 125-128 | A19 | v2 adds a patch that re-reads the extent list once the log is drained, first dropping a chain the lost records may have belonged to | VERIFIED | pos 13 subject "cxl/mem: Read the extent list when the DC event log overflows"; mbox.c:1893-1895 `resync \|= type == CXL_EVENT_TYPE_DCD;` 1907-1909 `mutex_unlock(&mds->event.log_lock); if (resync) cxl_dc_resync(mds);` (after the drain loop); 2579-2582 `/* The lost records may be the rest of an open chain: drop it too */ ... cxl_dc_chain_abort(mds);`; changelog item 2. |
| JC-14 | 128-130 | A19 | capacity held but no longer listed is handled exactly like the forced release | VERIFIED | pos 13 mbox.c:2593-2594 `else if (cxl_unlisted_group(mds, &listed)) panic("%s: DC capacity forcibly released\n", ...)` (same panic as pos 04); tip: forced path and overflow path both call `__cxl_dc_resync()` (mbox.c:1857, 2682). |
| JC-15 | 143 | J8 | flipped `if (pl_index != max_extents) continue;` | VERIFIED | pos 04 mbox.c:1172-1173 `if (pl_index != max_extents)\n\t\t\tcontinue;` |
| JC-16 | 160 | J9 | embedded struct cxl_extent in the pending list node | VERIFIED | pos 04 include/cxl/event.h:156-159 `struct cxl_extent_list_node { struct cxl_extent extent; struct list_head list; };` mbox.c:1263 `node->extent = *to_add;` single kmalloc. v1-04 had `struct cxl_extent *extent` + kmemdup (mbox.c:1245). |
| JC-17 | 171-172 | J10 | one-line cxl_handle_dcd_event_records() call | VERIFIED | pos 04 mbox.c:1399-1400 `if (type == CXL_EVENT_TYPE_DCD)\n\t\t\t\tcxl_handle_dcd_event_records(mds, &payload->records[i]);` |
| JC-18 | 182-183 | J11 | xarray include moved to the patch that adds struct cxl_dc_tag_group | VERIFIED | pos 04 diff of cxl.h/cxlmem.h has no xarray hunk; pos 05 diff adds `+#include <linux/xarray.h>` to drivers/cxl/cxl.h and `+struct cxl_dc_tag_group {` in the same commit. (v1-04 added the include.) |
| JC-19 | 185-186 | J12/A86 | 20 s watchdog patch dropped | VERIFIED | no v2 subject matches; `git grep -i 'timeout_work\|20 s\|stalled\|watchdog' squashed-r19 -- drivers/cxl drivers/dax Documentation/driver-api/cxl tools/testing/cxl` hits only an unrelated dax/super.c comment. |
| JC-20 | 223-224 | J12 | "v2's cover letter should list the drop" | N/A | instruction to self. |
| JC-21 | 228-229 | J12 | patch dropped because FM API add/release is a single command | VERIFIED (drop) / N/A (spec reasoning) | drop as JC-19; the FM API reasoning is not checkable in the tree. |
| JC-22 | 5-6 | – | "Every item he raised is in v2 (matrix J1-J12)" | VERIFIED | J1-J11 verified above; J12 is the drop. |
| JC-23 | 110-111 | – | "Two small updates since my last reply" | N/A | framing. |

### dcd-v2-triage/replies/richard-cheng.md

| id | lines | item | claim | verdict | evidence |
|---|---|---|---|---|---|
| RC-01 | 5-7 | – | patch 06 mail already has an on-list reply (17 Nov, msg 24) | N/A | mailing list, not the tree. |
| RC-02 | 7 | – | "that reply promised a retry that v2 does not have" | VERIFIED | tip mbox.c: the only `retry` loops are `CXL_READ_EXTENT_LIST_RETRY` for Get Extent List (2585-2636); every Release DC failure is `dev_err(...)` and return (mbox.c:1539-1542, 1783-1786, 2658-2661). |
| RC-03 | 41-44 | R1 | cxl_add_pending() runs: build every tag group (nothing visible to DAX), send Add DC Response, then online each group | VERIFIED | pos 05 mbox.c:1475-1501 loop `cnt = cxl_build_tag_group(mds, &tag, &group)`; 1505 `rc = cxl_send_dc_response(mds, CXL_MBOX_OP_ADD_DC_RESPONSE, pending);` 1511-1514 `list_for_each_entry_safe(group, tmp, &chain->tag_groups, pending_online) { ... cxl_online_group(mds, group); }`; same order at tip 1564-1618. |
| RC-04 | 43-46 | R1 | ... and hands it to the dax region; a group that fails to online or that the dax region refuses goes straight back with a Release DC | VERIFIED (end state) | tip mbox.c:1520-1542: `cxl_online_tag_group()` fail -> `dev_warn(... "failed to online tag group")` -> `release:`; `cxlr_notify_extent(group, DCD_ADD_CAPACITY)` fail -> `dev_warn(dev, "Tag %pUb: dax region refused tag group (%d)\n")`, `cxl_rm_tag_group(group)`, `release:` -> `cxl_send_dc_response(mds, CXL_MBOX_OP_RELEASE_DC, &acks)`. Note: at pos 05 only the online failure exists (mbox.c:1447-1457); the dax hand-off/refusal lands in pos 21 (`cxlr_notify_extent`, dax/cxl.c `cxl_dax_group_add`). |
| RC-05 | 51-54 | R1 | DAX only sees confirmed capacity; its say is refusing a group (CXL releases it) and refusing a device-initiated release while a dax device uses the group | VERIFIED | add: RC-04; release: tip extent.c:693-702 `rc = cxlr_notify_extent(group, DCD_RELEASE_CAPACITY); if (rc) return rc;` with dax/cxl.c:65 `dax_region_rm_resources()` -> bus.c:358-359 `if (r && r->use_cnt) return -EBUSY;`. (DAX also refuses a forced removal, which panics; covered in the Jonathan reply.) |
| RC-06 | 61-63 | R1 | no retry; failed Release DC logged at error level with the group's tag, group left there | VERIFIED | tip mbox.c:1539-1542 `dev_err(dev, "Tag %pUb: failed to release (%d); capacity stays assigned to the host\n", &tag, rc);` (also 2658-2661 in __cxl_dc_resync). |
| RC-07 | 64-66 | R1 | FM's next release of the range is acknowledged as untracked because the host holds nothing there | VERIFIED | tip mbox.c:1748-1755 `/* Untracked first ... */ if (cxl_resolve_extent(mds, &pos->extent, &group) != -ENXIO) continue; list_move_tail(&pos->list, &acks);` -> sent in the Release DC. |
| RC-08 | 66 | R1 | a forced release needs no answer at all | VERIFIED | tip mbox.c:1851-1858 forced chain -> `__cxl_dc_resync(mds); rc = 0;` no response for the records; cxl-driver.rst:742-743. |
| RC-09 | 67-68 | R1 | existing-extent scan at the next dax region bind reads it back | VERIFIED | tip drivers/dax/cxl.c:150 `rc = cxl_region_add_existing_extents(cxlr_dax);` in cxl_dax_region_probe(); pos 11 subject "Read existing extents when the dax region probes". |
| RC-10 | 69-71 | R1 | mailbox layer already serialises and times out | VERIFIED | drivers/cxl/pci.c:138/160 `mutex_lock(&cxl_mbox->mbox_mutex)`, pci.c:58 `cxl_pci_mbox_wait_for_doorbell()` (pre-existing). |
| RC-11 | 72 | R1 | cxl-driver.rst now says all of this | VERIFIED | tip cxl-driver.rst:737-745 "The host does not retry a Release Dynamic Capacity command that fails. The failure is logged at error level ... The fabric manager's next release of the range is acknowledged because the host holds nothing there, the same path that cleans up after a host crash; a forced release of it needs no answer at all. Or the host reclaims it when the region's dax_region driver next binds and reads the device's extent list". |
| RC-12 | 80-85 | A93 | notify hook is first patch of DAX half; cxl sysfs (dynamic_ram_1, extent/tag group attrs, create_dynamic_ram*_region) and cxl_test mock now end this series, DCD enabled for the mock memdevs only | VERIFIED | pos 21 "cxl + dax: Surface dax_resources on DCD Add Capacity events" (= v1-15, adds `cxl_dax_region_notify`); pos 15-18 the four sysfs commits, 19-20 the mock (v1 had them at 22-25, 27-28); pos 20 tools/testing/cxl/test/mem.c `+\tmds->dcd_supported = true;` with comment "cxl_walk_cel() forces DCD off until the dax plumbing lands ... enable it for them here"; pos 29 removes it and sets `mds->dcd_supported = IS_ENABLED(CONFIG_CXL_REGION) && bitmap_full(dcd_cmds, ...)`. |
| RC-13 | 109-114 | R2 | release lookup no longer goes through cxlr->cxlr_dax; online groups on one host-wide list from online until cxl_rm_tag_group() | VERIFIED | pos 10 extent.c:493-495 `guard(mutex)(&cxl_dc_group_lock); list_for_each_entry(group, &cxl_dc_groups, node)`; `register_tag_group()` is the first step of cxl_online_tag_group() (627), `unregister_tag_group()` in cxl_rm_tag_group() (573) and the online unwind (674). v1-11 extent.c: `cxlr_dax = cxlr->cxlr_dax; if (!cxlr_dax) return -ENXIO;` after `cxl_dpa_to_region()`; v1 region_dax.c:113 `cxlr_dax->cxlr->cxlr_dax = NULL;`. |
| RC-14 | 112-114 | R2 | cxl_resolve_extent() finds a memdev's groups "by what the group itself records (its dax region and that region's endpoint decoder)" | INACCURATE | pos 10 extent.c:495 and tip extent.c:613: `if (group->cxlr_dax->cxlmd != cxlmd) continue;` — the match is on the memdev the dax region recorded at allocation (region_dax.c `cxlr_dax->cxlmd = cxled_to_memdev(cxlr_dax->cxled)`), not on the endpoint decoder; the decoder is not consulted in the lookup. |
| RC-15 | 123-126 | R2 | "cxlr_dax_unregister() unbinds the dax driver, invalidates the region's cached lines and returns every group with its own Release DC under the write lock" | INACCURATE | pos 10 region_dax.c:113-120 `cxlr_dax_unregister()`: `cxlr_dax_unpublish()` (write lock only to clear the pointer), `device_release_driver(&cxlr_dax->dev)` (NOT under the lock), `cxl_dax_region_release_groups(cxlr_dax)`, `device_unregister()`. The write lock, invalidation and per-group release are in extent.c:594-617 `cxl_dax_region_release_groups()`: `guard(rwsem_read)(&cxl_memdev_rwsem); guard(rwsem_write)(&cxl_rwsem.region); ... cxl_region_invalidate_memregion(cxlr_dax->cxlr); do { if (mds) cxl_send_group_release(mds, group); cxl_rm_tag_group(group); } while (...)`. At tip the same function also runs from the dax driver's devres during the unbind (dax/cxl.c:104-107, 142). |
| RC-16 | 126-127 | R2 | cxl_rm_pending() resolves and releases under the read lock | VERIFIED | pos 10 mbox.c:1658-1659 `/* Excludes a region teardown, which releases its groups under the write lock */ guard(rwsem_read)(&cxl_rwsem.region);`; extent.c:480 `lockdep_assert_held(&cxl_rwsem.region)`. |
| RC-17 | 127-130 | R2 | release during teardown runs before it (finds the group, released only if no dax device uses it) or after it (finds nothing) | VERIFIED (end state) | lock exclusion as RC-15/16; "only if no dax device uses it": tip extent.c:693-702 + bus.c:358-359 (-EBUSY). At pos 10 (CXL half) the only hold is a failed cache invalidation (extent.c:531-533). |
| RC-18 | 131-132 | R2 | -ENXIO now means exactly "the host owns nothing in this range" | VERIFIED | pos 10 extent.c:463-467 kernel-doc "-ENXIO when the extent overlaps nothing the host owns ... -EINVAL when it is malformed (zero length or wrapped), or overlaps owned capacity without matching"; code 498-508. |
| RC-19 | 134-137 | R2 | DAX refuses with -EBUSY while a dax device maps the group; group held, record left for the device to retry | VERIFIED | tip bus.c:345-346/358-359 -EBUSY; extent.c:693-702 returns rc without cxl_rm_tag_group(); mbox.c:1773-1777 `rc = cxl_queue_group_release(group, &acks); if (rc < 0) { dev_dbg(dev, "DC release of tag %pUb deferred: %d\n", ...); continue; }` — the record is left out of the Release DC; cxl-driver.rst:802-804. |
| RC-20 | 107 | R2 | "it is addressed in v2 as follows" | N/A | framing. |
| RC-21 | 25 | R1 | "Following up with what v2 does" | N/A | framing. |
| RC-22 | 69-70 | R1 | "A retry from the event thread would only ever help a transient mailbox failure" | N/A | opinion/reasoning. |

## 3. Proposed corrections

### jonathan-cameron.md L35-36 (J2, snip-note)
old:
```
[J2: already answered on list (Anisa, 4 Dec, lore msg 47.txt, patch 02) and done
in v2 (the cxlds comment in cxled_dcd_enabled(); matrix-verdicts.md J2 VERIFIED).  Nothing to add here;
```
new:
```
[J2: already answered on list (Anisa, 4 Dec, lore msg 47.txt, patch 02) and done
in v2 (core.h comment above cxled_dcd_enabled() now reads "Type-2 devices have no
memdev state, so @mds is NULL for them"; matrix-verdicts.md J2 VERIFIED).  Nothing to add here;
```

### jonathan-cameron.md L112-113 (J7)
old:
```
1. Forced Capacity Release.  The CXL half still panics when a forced
   release names capacity the host holds, as discussed.  The DAX half
```
new:
```
1. Forced Capacity Release.  The CXL half still panics on a Forced
   Capacity Release record, as discussed (and on an extent it holds that
   the device no longer lists after a log overflow).  The DAX half
```

### richard-cheng.md L111-114 (R2)
old:
```
untracked.  Online tag groups sit on one host-wide list from the moment
they are onlined until cxl_rm_tag_group() removes them, and
cxl_resolve_extent() finds a memdev's groups there by what the group
itself records (its dax region and that region's endpoint decoder).
```
new:
```
untracked.  Online tag groups sit on one host-wide list from the moment
they are onlined until cxl_rm_tag_group() removes them, and
cxl_resolve_extent() finds a memdev's groups there by what the group
itself records: its dax region, and the memdev that region took a
reference on when it was created.
```

### richard-cheng.md L123-127 (R2)
old:
```
Teardown and device-initiated release are then serialized on
cxl_rwsem.region: cxlr_dax_unregister() unbinds the dax driver,
invalidates the region's cached lines and returns every group with its
own Release DC under the write lock, while cxl_rm_pending() resolves and
releases under the read lock.  A release record that arrives during a
```
new:
```
Teardown and device-initiated release are then serialized on
cxl_rwsem.region: the teardown unbinds the dax driver, then
cxl_dax_region_release_groups() takes the write lock, invalidates the
region's cached lines and returns every group with its own Release DC,
while cxl_rm_pending() resolves and releases under the read lock.  A
release record that arrives during a
```

## 4. matrix-verdicts.md lines I disagree with (or that need a numbering fix)

- L61 "J11 <linux/xarray.h> include moved to the patch adding struct cxl_dc_tag_group: VERIFIED (added in P06 41afc9c4c0)". The behaviour is right, but on squashed-r19 that patch is position 05 (d7301e5877c4, "cxl/extent: Handle DC Add Capacity events"); 41afc9c4c0 is not in squashed-r19 (it is the older dcd-cxl-v2 commit). All the per-patch header shas in matrix-verdicts.md (42655f8f32, 50958a965e, d66ca320bc, 41afc9c4c0, c494394485, 464764309c) are from the fetched branches, not from squashed-r19, and the "P06..P12" numbers are the v1/fetched numbering (watchdog still counted), i.e. v2 positions 05..11. The file should say which numbering it uses.
- L55 "J7/A18 forced release -> panic(): VERIFIED ... Mention in reply to Jonathan." Agree with the verdict; the draft reply's wording ("names capacity the host holds") is what is wrong, see JC-08.
- L175-177 (S14/R2/A61; line numbers as of the file state at the end of this audit): agree on substance. The draft reply overstates the lookup key (decoder instead of memdev, RC-14) and attributes the write-locked release to cxlr_dax_unregister() (RC-15); the matrix line itself is correct ("teardown releases under the write lock").
- No other disagreement: J1-J6, J8-J10, J12, R1 lines match the code as read.

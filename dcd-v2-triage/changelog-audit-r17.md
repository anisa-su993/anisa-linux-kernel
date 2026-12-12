# Changelog audit, r17 (12 Dec): do the Changes sections match the code?

Anisa asked that every commit's changelog "accurately reflect changes from v1-v2 ... make sure
there are no changes documented that don't actually exist".  Four read-only audit agents compared
every numbered "Changes:" item of the 30 squashed-r16 commits against the code, each with a
verdict and evidence, listed substantive v1 -> v2 code changes no item covers, and read the body
above "Changes:" for sentences the code contradicts.  Reports with the evidence:
`/tmp/claude-0/s/801040892204/scratchpad/audit/{A,B,C,D}/report.md` (A: 1-6, B: 7-13, C: 14-20,
D: 21-30).

Baselines.  Positions 1-12 and 14 were compared with the posted v1 patches (lore mbox); 13 is new;
15-30 were never posted, so they were compared with the pre-review tag dcd-dax-v2-fetched first
and then with the dcd-dax-v1 branch (the whole series as it stood when v1 was posted), which is
what their Changes sections describe.

## Verdicts

| Commits | Items | VERIFIED | Not a change / needs the dcd-dax-v1 check | NOT-FOUND | INACCURATE |
|---|---|---|---|---|---|
| 1-6 | 25 | 25 | 0 | 0 | 0 |
| 7-13 | 24 | 24 | 0 | 0 | 0 |
| 14-20 | 25 | 25 (5 of them against dcd-dax-v1, see below) | 0 | 0 | 0 |
| 21-30 | 12 | 12 (4 of them against dcd-dax-v1, see below) | 0 | 0 | 0 |

No item describes a change that does not exist.  The items that read "already so" against the
fetched tag were in the fetched messages already: they describe changes made between dcd-dax-v1
and the fetched state.  Checked against dcd-dax-v1, 16/1, 16/2, 17/1, 17/2 and 20/1 are real
changes (the untagged device and its uuid file, the decoder recorded per extent, the size summed
under RCU, no dc_lose_extent), and so are 21/1, 21/2, 26/1 and 28/1 (v1 notified the dax layer
before the Add response and left a refused group out of the response; cxlr_notify_extent() took
the region and the hook was cleared from remove(); dax_walk_group() skipped the dax_region's
direct children; the docs still had the untagged device).  Every position 15-30 has a same-subject
commit in dcd-dax-v1, and none of those has a Changes section of its own.

## Corrections folded into r17 (squash-fixes3.sh)

Message wording, where the audit found the item or body imprecise:

- P02: new item 2, cxl_dc_mode_parse() is static (an undocumented linkage change).
- P03 item 2: also covers the store_targetN() cleanup (__free(put_device), early returns) left
  behind when the DCD check moved to cxl_region_attach().
- P04 item 4: "registered last in cxl_mem_probe()" -> "registered in cxl_mem_probe() after the
  steps that fail while the port topology is still coming up" (the enable_suspend action follows
  it).  New item 6: cxl_send_dc_response() sends no Release DC for an empty list (CXL r4.0 Table
  8-352), which v1 did; present since the pre-review state but never written down.
- P05 body: the lookups match on the group's dax region; the decoder (and now the memdev) are what
  the dax region records.  Item 1: a response that fails, or a chain open at unbind, discards its
  built groups (v1 left onlined groups online).  Item 4: -ENOMEM is returned when the payload
  allocation fails and the fallback refused the extents, instead of the fallback's success.  Item
  16: the release of a group that fails to online is staged before the online, since a failed
  online frees the group.  Item 10 and two body paragraphs rewritten for the memdev reference
  (S9, see fixes-squashed.md 14).
- P06 item 1: v1's cxl_validate_group() was a group-wide gate; it did not look the region up.
- P10 item 1: cxl_rm_pending() holds cxl_rwsem.region alone, no longer the DPA lock (consequence
  of the single-list lookup, unstated).  Item 3: only cxl_queue_group_release() and
  cxl_flush_rm_tag_group() are renamed here; the other two were renamed in P05.
- P11 body: "the decoder the cxl_dax_region recorded" (a missing word); plus the memdev items.
- P14 item 5: v1 had no lock names, so "function and file names are gone".  Item 6: groups are
  validated one at a time and onlined in turn once the whole chain's response has gone out (the
  online also waits for the response).
- P16 item 3: "like the struct field and the trace event" (no other Documentation file spells
  shared_extn_seq at that point).
- P22 item 1: "panics when a group cannot be removed, as the dax layer refuses for capacity in
  use" (-ENOMEM in cxl_dax_group_rm() also panics, so "only" was too strong).  New item 4: the
  forced flag of cxl_flush_rm_tag_group() (undocumented).
- P25 body: __dev_dax_resize() gains only @dax_resource; @parent came with P23.
- P26 body: a uuid write on a non-DC device fails at open with EACCES, not -EOPNOTSUPP.
- P27 body: the region's `mode` attribute (dynamic_ram_ro, dynamic_ram_shareable_ro) says the
  capacity is read-only; there is no region `read_only` attribute.
- P20 body: the delete format's optional :<more>[:<seq>] fields.

Code and documentation, where a document contradicted the code:

- P14 cxl-driver.rst: the recovery paragraph said a forced release of leaked capacity "needs no
  answer at all" while, at that point of the series, a Forced Capacity Release panics the host
  (the same section says so).  The clause is dropped in P14 and returns in P22, where forced
  releases go through the resync path and are indeed not answered.  The tip text is unchanged.
- P18 sysfs-bus-cxl: the create_dynamic_ram*_region entry said v7.4 and "November 2026"; every
  other new entry says v7.5 and "November, 2026".  New Changes item 2.  New item 1 records the
  one dcd-dax-v1 -> v2 change of the commit no item mentioned: the files are spelled
  create_dynamic_ram_shareable_region / _shareable_ro_region, like the mode selectors (the
  series-wide "sharable" -> "shareable" respelling is text-only everywhere else).
- P26 sysfs-bus-dax: the uuid entry promised -EOPNOTSUPP for a write on a non-sparse device; the
  attribute is 0444 there since P26, so the write fails at open with EACCES (dax-driver.rst was
  fixed in r12, the ABI entry was not).  New Changes item 2.

## Noted, left as is

- P05 item 3: nr_extents is counted here and first read later in the series (sysfs size).
- P05 item 6 describes the device lock taken in P04's diff; the item says "since the previous
  patch".
- P14 item 7: the device-initiated-release clause of the invalidation policy was already in v1;
  the teardown and bind clauses are new.
- P29 has no Changes section; its body describes the dropped `mds->dcd_supported = true` (the
  mock's CEL now enables DCD), which is the only difference from the pre-review state.
- P20 body gives the inject format in full; position 19's "matches the existing event test's
  expected output" was not re-run here (the ndctl suite covers it).

## dcd-dax-v1 -> v2 changes no item covered

Only two: P18's file names (added, see above) and P22's forced flag (added as item 4).  Everything
else in positions 15-30 is covered by the commit's own items or by an item of P05, P13, P14 or P17;
the series-wide "sharable" -> "shareable" respelling is text-only outside P18.

## Changes sections in never-posted commits

Positions 15-30 were not in the posted v1; their Changes sections describe changes since the
dcd-dax-v1 branch.  Whether to keep them when these patches are first posted (as "Changes since
the RFC" or dropped) is Anisa's call; nothing in r17 adds or removes a section except P18's new
one, which can go with the others.

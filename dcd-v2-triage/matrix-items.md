# Feedback matrix: [PATCH v1 00/14] DCD CXL Series (lore 20261104230445.66625-1)
Reviewers: S=sashiko bot, R=Richard Cheng, J=Jonathan Cameron, A=Alison Schofield.
Anisa replied on-list to patches 01-04 only (msgs 46-54) plus Richard/p06 (msg 24) and Jonathan/p05 (msg 29).

## P01 cxl/core: Return endpoint decoder information from region search
A1 changelog: drop "subsequent DCD code" -> "Return the endpoint decoder so that DC extent processing can use it." [Anisa: reworded]

## P02 cxl/port: Add dynamic capacity options to endpoint decoder mode
J1 shared vs shareable bikeshed [Anisa: all renamed to shareable]
J2/A2 comment "@cxlds NULL" wrong -> "Type-2 devices have no memdev state, so @mds is NULL for them" [Anisa: reworded]
A3 cxl_dc_mode_parse() static in port.c, drop from core.h [Anisa: done]
A(cover) cxl_dpa_set_part() returns -EINVAL not -ENXIO as cover claims

## P03 cxl/region: Add dynamic DAX region support
S1 [Med] cxled_dcd_enabled() check belongs in cxl_region_attach() not store_targetN() [Anisa: moved; construct_region() check kept]
J3 changelog "no capacity as the device has not offered any yet" [Anisa: reworded]
J4 __free() for put_device in store_targetN [Anisa: dropped out: label]
J5 local var for cxlds->part[part] in construct_region() [Anisa: added dpa_part]
A4 changelog: "Indicate 0 byte available..." fold; drop "manual creation follows" [Anisa: reworded]
A5 sync msg "Interleaving DC not supported" [Anisa: synced]
A6 kernel-doc param order devm_cxl_add_region [Anisa: fixed]
A7 refuse interleave ways!=1 in construct_region() not devm_cxl_add_dax_region() [Anisa: moved]

## P04 cxl/mem: Introduce DC event handlers
S2 [Med] staging failure mid-chain: tail of chain processed as new chain [Anisa: discard flag]
S3 [Med] non-chain record inside open chain not aborted [Anisa: false positive per Table 8-229; no change]
J6 flag to keep dropping until closing record [Anisa: discard flag]
J7 forced release -> panic() [Anisa: panic("%s: DC capacity forcibly released")]
J8 flip `if (pl_index == max_extents)` -> continue [Anisa: flipped]
J9 __free()/no_free_ptr in stage_pending_extent [Anisa: embed struct cxl_extent in list node; single kmalloc]
J10 "go long" on cxl_handle_dcd_event_records() call [Anisa: done]
J11 <linux/xarray.h> include misplaced in cxl.h [Anisa: moved to patch adding cxl_dc_tag_group]
A8 changelog "This commit/Subsequent commits" -> "Until the host tracks accepted extents, refuse all..." [Anisa: reworded]
A9 drop `(struct cxl_mbox_cmd)` cast [Anisa: deleted]
A10 comment "May have to use more bit" -> "A list larger than the mailbox payload is split across responses chained with the More flag" [Anisa: done]
A11 kzalloc-fail fallback must report failure [Anisa: `return rc ?: -ENOMEM`]
A12 cnt==0 Release DC must be refused [Anisa: checked once at top]
A13 helper counts list itself, drop cnt arg [Anisa: list_count_nodes]
A14 list_for_each_entry_safe -> list_for_each_entry [Anisa: done]
A15 other mailbox cmds between More-chained payloads (Table 8-352 "no unrelated records") [Anisa: interpretation; will verify w/ John] OPEN
A16 drop "nothing more to do" comment [Anisa: dropped]
A17 abort on other-type record leaves a tail too [Anisa: discard flag]
A18 forced release should drop tracking [Anisa: panic()]
A19 overflow: spec 9.13.3 requires Get DC Extent List [Anisa: NEW PATCH: drain log, Get Extent List, re-sync; mismatch => forced release/panic if in use]
A20 unbind leaves open add chain w/o response [Anisa: refuse open chain on memdev detach; adds empty response, releases nacked]
A21 cxl_mbox_dc_response comment also Release DC [Anisa: added]
A22 spec ref 8.2.10.2.1 Table 8-221 -> 8.2.10.2.1.6 Table 8-229 [Anisa: fixed]
A23 who drains DCD log once cxl_dcd_dsmas_missing() disables DCD [Anisa: leave; no irq storm; no change]

## P05 cxl/mem: Add 20 second timeout (DROPPED)
S4 [Low] system_wq deprecated
J12 don't paper over; spec hole -> ask spec folk
A24 not reviewing, expected to be dropped
[Anisa: FMAPI add/release is one command; drop patch] -> verify dropped & no residue

## P06 cxl/extent: Handle DC Add Capacity events
S5 [High] onlined groups not unrolled if cxl_send_dc_response fails/refuses
S6 [High] nr_extents non-atomic; deferred dc_extent_release races; unwind double-decrement; xa_erase deferred
S7 [High] intra-group duplicate/overlap not checked; group may span 2 regions (cxlr_dax mismatch)
S8 [High] device_lock(&cxlmd->dev) missing around cxl_dpa_to_region()
S9 [High] UAF/NULL of dc_extent->cxled / mds in memdev_release_group() vs concurrent unbind
R1 CXL/DAX boundary: don't make DAX resources available before Add Response completes [Anisa: reorder: validate+build, send response, then online; on online fail send Release DC]
A25 changelog: avoid previous/this/subsequent commit refs
A26 changelog: "DC_ADD_RESPONSE" -> Add Dynamic Capacity Response
A27 cxl_ prefix for online_tag_group/rm_tag_group/discard_tag_group/memdev_release_group/is_dc_extent/struct dc_extent
A28 deferred dc_extent_release (=S6)
A29 length 0 / wrap check in cxl_validate_extent here, not P08
A30 dup/overlap inside one group (=S7)
A31 cxlr_add_extent vs cxl_add_extent naming -> tag_group_insert_extent()
A32 tag group spanning two regions (=S7)
A33 dc_tag_group_teardown comment "Release flush" belongs in P11; avoid 'flush'
A34 cxl_region_invalidate_memregion() return ignored in teardown
A35 nr_extents seeding -> tag_group_get()/put() helpers
A36 seq_num = -1 on u16 odd; pass group_cnt
A37 =S5/R1 re-offer dropped as duplicate / tag committed
A38 cxlr->cxlr_dax set at alloc lets Add online on unbound dax_region; gate here not P12
A39 comment "extent scan" ahead of code (P12)
A40 kernel-doc struct layout: members first, then description (dc_extent, cxl_dc_tag_group)

## P07 cxl/mem: Drop misaligned DCD extent groups
A41 Reviewed-by: Alison Schofield (with s/alloc_dax_region with/alloc_dax_region()/)

## P08 cxl/extent: Validate DC extent partition
A42 changelog "follows in the next commit" reword
A43 `struct device *dev = cxlds->dev;`
A44 length==0 (start 0) should be rejected explicitly as invalid length
A45 partition lookup needed? cxlds->part[cxled->part] after decoder containment gives same part

## P09 cxl/mem: Enforce tag-group semantics
A46 changelog "The previous commits" reword
A47 Table 8-230: shared_extn_seq "shall be 0", not reserved
A48 func names in changelog w/ parens or describe rules
A49 "Tag uniqueness checks land in a subsequent commit" reword
A50 reverse fir tree in cxl_check_group_partition
A51 partition looked up up to 3x per extent; logged twice
A52 cxl_check_group_partition should also catch 2-region case
A53 shareable branch in cxl_realize_group unnecessary (seq_num++ suffices)

## P10 cxl/extent: Enforce cross-region tag uniqueness
S10 [High] same-chain tag group can span multiple regions in cxlr_add_extent() (=S7)
A54 changelog reword "live on the host via cxl_tag_already_committed()"
A55 @grp -> @group
A56 already_committed misnomer; list holds assembling groups; cxl_tag_register() already refuses dup -> needed?
A57 unregister tag at teardown rather than at free (deferred release)
A58 spec cite for host-wide tag uniqueness or say not 'per spec'

## P11 cxl/extent: Handle DC Release Capacity events
S11 [High] missing end<start check in cxl_resolve_extent()
S12 [High] start in gap/other decoder with end overlapping owned extent -> -ENXIO -> acked
S13 [High] deferred xa_erase + unpinned group pointer -> UAF on cxl_dc_tag_group
S14 [High] -ENXIO during teardown window (cxlr_dax NULL) acks release before DAX teardown/cache inval; double Release DC
R2 distinguish "no owned capacity" from "teardown in progress"; CXL owns capacity until returned [no reply yet]
A59 changelog mention extents held when cache inval fails / -EBUSY
A60 =S11 length 0 / wrap
A61 =S14/R2 acked during teardown
A62 RCU comment inaccurate (group kfree'd not RCU)
A63 lookup misses extent whose group is in another region (2-region)
A64 cache invalidation policy: host w/o support holds every release forever; teardown releases anyway. Policy?
A65 rename: memdev_release_group->cxl_send_group_release; cxl_release_group->cxl_queue_group_release; cxl_release_tag_group->cxl_flush_rm_tag_group; rm_tag_group->cxl_rm_tag_group
A66 owned groups get their own Release DC so a bad untracked entry only fails its own cmd?

## P12 cxl/region: Read existing extents on region creation
S15 [High] per-extent DPA filter splits tag groups
S16 [High] cxl_release_recovered() releases already-onlined DPA on dup/overlap/tag-committed
S17 [High] race vs concurrent detach: decoder reuse, dpa_res realloc, memdev teardown, cache inval
S18 [Med] end<start check before range_contains in cxl_read_extent_list
A67 subject/para: scan is at dax_region probe (also on every dax_cxl bind) -> v2 subject "when the dax region probes"
A68 detach mid-scan: decoder attached to another region resolves there
A69 =S17
A70 =S16 recovery should drop not release
A71 %u for u32 in dev_dbg
A72 stray space before ';'
A73 =S15 + partial-overlap extent neither recovered nor released; failed partial release only dev_dbg
A74 LIST_HEAD(existing) -> LIST_HEAD(recovered)
A75 overflow re-read planned? (=A19)
A76 cxled null check simplification in cxl_dax_region_alloc
A77 failed scan fail whole probe?
A78 probe failure give recovered extents back?

## P13 cxl/mem: Trace Dynamic capacity Event Record
A79 'DC capacity' -> 'dynamic capacity changes'
A80 DER -> DCER
A81 "Region Configuration Updated" -> "Region configuration updated"
A82 drop hostid field (FM-only)
A83 flags byte missing (More bit)
A84 field naming consistency: sh_extent_seq / shared_extent_sequence / shared_extn_seq

## P14 Documentation/cxl: Document DCD extent handling
A85 doc says whole pending list validated first; actually per tag group
A86 20s watchdog text must go (patch dropped)
A87 drop static helper names/file paths; describe rules; keep user-visible names
A88 no 'Recovery' section exists
A89 "Release Dynamic Capacity Response" -> "Release Dynamic Capacity" (4803h)
A90 state cache-invalidation policy for both paths
A91 s/re-claimed/reclaimed

## Cover letter
A92 blurb: what DCD is, what kernel can't do today, what this half adds
A93 testing thread: move cxl_test mock DC parts into this series / kunit; offers help  OPEN decision
A94 s/dynamic ram/dynamic_ram
A95 -ENXIO vs -EINVAL from cxl_dpa_set_part()
A96 describe directory layout
A97 shared_extent_seq vs shared_extn_seq attribute name mismatch
A98 author gmail vs samsung signoff mismatch
A99 sharable -> shareable everywhere

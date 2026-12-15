# Reply-draft audit, r19 (12 Dec): do the drafted answers match the code?

HANDOFF.md to-do 2, after A44 was found marked VERIFIED while the code did not match.  Four
read-only audit agents checked every unquoted answer in replies/*.md that states what v2 does
(or what v1 did) against the tree at the position it names, on tag squashed-r19 (v1 claims against
origin/dcd-dax-v1), with one verdict per claim and a proposed correction derived from the code
for every INACCURATE one.  Reports with the evidence, one entry per claim:
logs/audit-replies-r19/{alison-1,alison-2,jonathan-richard,sashiko}.md (alison-1: lines 1-680 of
the draft, alison-2: the rest).  The Sashiko draft and the S8/S9 wording, last checked at r17, were
part of it.

Numbering.  v1 patch 05 (the 20 s watchdog) was dropped, so v1 06..13 are v2 positions 05..12,
v2 13 (the log-overflow re-read) is new and v1 14 = v2 14.  The agents located every mail section
by subject.  matrix-verdicts.md and fixes-squashed.md head their CXL-half sections with the v1
numbers and the fetched SHAs (by design, see README.md); the drafts said "patch NN" with v1
numbers in a few places where the v2 location was meant; those now name the patch by subject.

## Verdicts

| Draft | Claims | VERIFIED | INACCURATE | NOT-FOUND | N/A (no checkable claim) |
|---|---|---|---|---|---|
| alison-schofield.md, lines 1-680 | 46 | 37 | 5 | 0 | 4 |
| alison-schofield.md, rest | 65 | 52 | 8 | 0 | 5 |
| jonathan-cameron.md | 23 | 17 | 2 | 0 | 4 |
| richard-cheng.md | 22 | 18 | 2 | 0 | 2 |
| sashiko.md | 45 | 37 | 3 | 0 | 5 |
| total | 201 | 161 | 20 | 0 | 20 |

No answer claimed a change that does not exist.  The 20 inaccurate ones overstated, misquoted or
misplaced a change that does; all are corrected in the drafts from the code (checked again by
the coordinating session before folding in).  The S8/S9 answers match the r19 tip exactly (locks,
functions, the cxlmd->cxlds checks, the pinned decoder and memdev).

## Corrections folded into the drafts

alison-schofield.md:
- A28: "erases the members from the xarrays" -> the group's one xarray (the per-region xarray is
  gone; online groups sit on a host-wide list).
- A34: the scan patch named by subject; the gate is the dax region's probe returning -ENXIO
  (cxl_region_add_existing_extents()), not "cxl_dax_region_probe() refuses".
- A39: the "registered on first use" comment is gone with the untagged device, not "moved".
- A43: cxl_validate_extent() reads `struct device *dev = mds->cxlds.dev;` once (no cxlds local).
- A47: the changelog says a non-shareable extent "carries 0" (Table 8-230), not "shall be 0".
- A59: the P10 changelog states the cache-invalidation hold only; the in-use check is deferred to
  the DAX half (P22, -EBUSY), the draft had claimed both.
- A64: the scan patch by subject; a forced release or post-overflow missing capacity panics in the
  CXL half, the "reported and given up regardless" behaviour is the DAX half's.
- A73: a failed release of recovered extents is dev_err, not dev_warn.
- A87: PMD_SIZE also remains in code font in cxl-driver.rst.
- A95: mode_store() also returns -ENXIO when DCD is disabled on the memdev (as Alison said).
- Closing paragraph: "patch 6" and "patch 07" (v1 numbers) replaced by the patch subjects.
- A93: the mock's two pre-existing extents (64M at 128M and at 256M of a 512M partition) are not
  both "inside the first half".
- A44 (r19 itself): rewritten from the new code, see fixes-squashed.md 14.

jonathan-cameron.md:
- J2: the core.h comment is about @mds being NULL for Type-2 devices, cxlds is gone.
- J7: the CXL half panics on any Forced Capacity Release record (and on an extent the device no
  longer lists after a log overflow), not only "when it names capacity the host holds".

richard-cheng.md (R2):
- cxl_resolve_extent() matches groups by the memdev the dax region recorded, not by the decoder.
- the unbind is not under cxl_rwsem.region; cxl_dax_region_release_groups() takes the write lock,
  invalidates and sends the per-group Release DC after it.

sashiko.md:
- S6: dc_extent_release() still exists (kfree only); what v2 removed is the accounting it did.
- S11: cxl_resolve_extent() refuses `end < start` only; a zero length at DPA 0 does not wrap, see
  the decision below.
- S18: an extent outside the decoder's range is built if it shares a tag with one inside it
  (extract_tag_group()), the rest are dropped unread; "not built" was wrong.

matrix-verdicts.md lines corrected: A29, A44 (r19), A39, A41 (Reviewed-by was dropped in r16, the
PMD_SIZE comment is gone), A47, A59, A73, S11 (qualified), S18.

## For Anisa

- open-items.md B.22: `cxl_resolve_extent()` (P10) catches a malformed release record only through
  `dpa_range.end < dpa_range.start`; a zero length at DPA 0 has end = ULLONG_MAX, is -EINVAL while the
  memdev holds any extent (it straddles everything) and acknowledged as untracked otherwise.  r19 put
  the explicit `!length ||` check in `cxl_validate_extent()` only (12 Dec, P05 only).  A one-line
  change would close it in P10 too; the S11 draft carries a `[decide]` note.
- Caveats the Sashiko audit noted on VERIFIED answers (no text change): S3's "no fix" is true for
  the region-config/unknown/non-DC records, but from the DAX half a forced release is chain-handled
  and drops an open chain; S9: dc_extent_visible() reads cxlmd->cxlds without cxl_memdev_rwsem, under
  the event path's memdev device lock or the scan's rwsem; S16: a device listing two overlapping
  groups in one scan gets the second released over the first's DPA (firmware-bug case, matches the
  draft's note).

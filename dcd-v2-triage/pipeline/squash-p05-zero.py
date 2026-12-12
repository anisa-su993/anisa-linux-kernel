# r19 (A44, Alison Schofield): cxl_validate_extent() refuses a zero or wrapping
# length in its own right, before the region lookup, with a message that says
# so.  Until r18 such an extent fell through to the decoder containment check
# ("not fully in ED") by way of its `end < start` clause, and one at DPA 0 only
# because range_contains() fails on an end of ULLONG_MAX.  P05 only: the
# release path's cxl_resolve_extent() (P10) keeps its own -EINVAL branches.
p = 'drivers/cxl/core/extent.c'
s = open(p).read()

old = '''	u64 start_dpa = le64_to_cpu(extent->start_dpa);
	struct cxl_memdev *cxlmd = mds->cxlds.cxlmd;
	struct cxl_endpoint_decoder *cxled;
	struct cxl_region *cxlr;
	struct range ext_range = (struct range) {
		.start = start_dpa,
		.end = start_dpa + le64_to_cpu(extent->length) - 1,
	};
	struct range ed_range;

	cxlr = cxl_dpa_to_region(cxlmd, start_dpa, &cxled);
'''
new = '''	u64 start_dpa = le64_to_cpu(extent->start_dpa);
	u64 length = le64_to_cpu(extent->length);
	struct cxl_memdev *cxlmd = mds->cxlds.cxlmd;
	struct cxl_endpoint_decoder *cxled;
	struct cxl_region *cxlr;
	struct range ext_range = (struct range) {
		.start = start_dpa,
		.end = start_dpa + length - 1,
	};
	struct range ed_range;

	if (!length || start_dpa + length - 1 < start_dpa) {
		dev_err_ratelimited(mds->cxlds.dev,
				    "DC extent DPA %#llx length %#llx (%pU): invalid length (firmware bug)\\n",
				    start_dpa, length, extent->uuid);
		return -EINVAL;
	}

	cxlr = cxl_dpa_to_region(cxlmd, start_dpa, &cxled);
'''
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)

old = '''	/* A zero-length or wrapped extent would pass range_contains() */
	if (ext_range.end < ext_range.start ||
	    !range_contains(&ed_range, &ext_range)) {
'''
new = '''	if (!range_contains(&ed_range, &ext_range)) {
'''
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
open(p, 'w').write(s)
print("p05-zero ok")

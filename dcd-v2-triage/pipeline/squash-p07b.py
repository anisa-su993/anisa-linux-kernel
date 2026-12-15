# P07: (16) judge the alignment on the host physical address the dax region
# maps, not on the DPA; and do it in cxl_validate_extent(), which already
# holds the decoder, instead of in a gate of its own that looked the region
# up again.  The case restores mbox.c to its parent before this runs.  The
# block sits between the decoder range and the containment check, where no
# later commit of the series inserts anything.  r19: the containment check
# lost its zero-length clause and comment (squash-p05-zero.py), so the block
# is anchored on the `if` itself and judges the length local P05 now reads.
p = 'drivers/cxl/core/extent.c'
s = open(p).read()

old = '''#include <linux/device.h>
#include <cxl.h>
'''
new = '''#include <linux/device.h>
#include <linux/pgtable.h>
#include <cxl.h>
'''
assert s.count(old) == 1
s = s.replace(old, new)

old = '''		.end = start_dpa + length - 1,
	};
	struct range ed_range;

	if (!length || start_dpa + length - 1 < start_dpa) {
'''
new = '''		.end = start_dpa + length - 1,
	};
	u64 hpa;
	struct range ed_range;

	if (!length || start_dpa + length - 1 < start_dpa) {
'''
assert s.count(old) == 1
s = s.replace(old, new)

old = '''	ed_range = (struct range) {
		.start = cxled->dpa_res->start,
		.end = cxled->dpa_res->end,
	};
	if (!range_contains(&ed_range, &ext_range)) {
'''
new = '''	ed_range = (struct range) {
		.start = cxled->dpa_res->start,
		.end = cxled->dpa_res->end,
	};
	/*
	 * The dax region maps extents at PMD granularity in HPA.  A DC region
	 * is 1-way interleaved, so the DPA offset maps linearly.
	 */
	hpa = cxled->cxld.hpa_range.start + (start_dpa - cxled->dpa_res->start);
	if (!IS_ALIGNED(hpa, PMD_SIZE) ||
	    !IS_ALIGNED(length, PMD_SIZE)) {
		dev_warn_ratelimited(&cxled->cxld.dev,
				     "DC extent DPA %pra (%pU): HPA %#llx or length not %#llx-aligned\\n",
				     &ext_range, extent->uuid, hpa, (u64)PMD_SIZE);
		return -EINVAL;
	}
	if (!range_contains(&ed_range, &ext_range)) {
'''
assert s.count(old) == 1
s = s.replace(old, new)
open(p, 'w').write(s)
print("p07b ok")

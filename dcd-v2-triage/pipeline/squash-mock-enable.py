# r13 (A93): the mock enables DCD for itself, ahead of the commit that enables
# it for every device once the dax plumbing is in place.
p = 'tools/testing/cxl/test/mem.c'
s = open(p).read()
old = """	if (cxl_dcd_supported(mds))
		cxl_configure_dcd(mds, &range_info);
"""
new = """	/*
	 * cxl_walk_cel() forces DCD off until the dax plumbing lands; the
	 * mock devices are the one place the extent handling can be
	 * exercised before then, so enable it for them here.
	 */
	mds->dcd_supported = true;
	if (cxl_dcd_supported(mds))
		cxl_configure_dcd(mds, &range_info);
"""
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
open(p, 'w').write(s)
print("mock enable added")

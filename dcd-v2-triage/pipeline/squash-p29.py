# r13 (A93): the enable commit drops the mock's forced flag; every device
# that implements the commands is enabled from here on.
p = 'tools/testing/cxl/test/mem.c'
s = open(p).read()
old = """	/*
	 * cxl_walk_cel() forces DCD off until the dax plumbing lands; the
	 * mock devices are the one place the extent handling can be
	 * exercised before then, so enable it for them here.
	 */
	mds->dcd_supported = true;
	if (cxl_dcd_supported(mds))
"""
new = """	if (cxl_dcd_supported(mds))
"""
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
assert 'dcd_supported = true' not in s
open(p, 'w').write(s)
print("mock enable removed")

# r21h: CONFIG_CXL_REGION=n stub for cxl_region_invalidate_memregion() (Sashiko r21f CXL #13).
# Usage: python3 squash-p10-stub.py <tree>
import sys
p = sys.argv[1] + '/drivers/cxl/core/core.h'
s = open(p).read()
old = '''#else
static inline u64 cxl_dpa_to_hpa(struct cxl_region *cxlr,
'''
new = '''#else
static inline int cxl_region_invalidate_memregion(struct cxl_region *cxlr)
{
	return 0;
}

static inline u64 cxl_dpa_to_hpa(struct cxl_region *cxlr,
'''
assert s.count(old) == 1, s.count(old)
open(p, 'w').write(s.replace(old, new))

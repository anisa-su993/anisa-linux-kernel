# r21l (Sashiko r21f CXL #12): register_tag_group() is the late check; its
# caller already warns with the errno, so the warning lives only in
# cxl_build_tag_group().  argv[1]: tree (default .)
import sys
d = sys.argv[1] if len(sys.argv) > 1 else '.'
p = d + '/drivers/cxl/core/extent.c'
s = open(p).read()
old = '''	if (tag_online(&group->uuid)) {
		dev_warn_ratelimited(&group->cxlr_dax->dev,
				     "Tag %pUb already online on this host; refusing the group\\n",
				     &group->uuid);
		return -EBUSY;
	}
'''
new = '''	if (tag_online(&group->uuid))
		return -EBUSY;
'''
assert s.count(old) == 1, s.count(old)
open(p, 'w').write(s.replace(old, new))

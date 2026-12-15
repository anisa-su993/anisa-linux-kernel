# r21f (Anisa, 15 Dec): a group that spans two regions is refused with a warning
# naming both, instead of a silent -EINVAL.
p = 'drivers/cxl/core/extent.c'
s = open(p).read()
old = """	if (*group && (!uuid_equal(&(*group)->uuid, &dc_extent->uuid) ||
		       (*group)->cxlr_dax != cxlr_dax)) {
		kfree(dc_extent);
		return -EINVAL;
	}
"""
new = """	if (*group && !uuid_equal(&(*group)->uuid, &dc_extent->uuid)) {
		kfree(dc_extent);
		return -EINVAL;
	}
	if (*group && (*group)->cxlr_dax != cxlr_dax) {
		dev_warn_ratelimited(&cxlr_dax->dev,
				     "Tag %pUb spans %s and %s; refusing the group\\n",
				     &dc_extent->uuid,
				     dev_name(&(*group)->cxlr_dax->dev),
				     dev_name(&cxlr_dax->dev));
		kfree(dc_extent);
		return -EINVAL;
	}
"""
assert s.count(old) == 1
open(p, 'w').write(s.replace(old, new))

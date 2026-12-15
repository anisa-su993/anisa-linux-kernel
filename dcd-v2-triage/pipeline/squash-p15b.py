# P15 cherry-pick conflicts in cxl_online_group() with the P06 amendment;
# rewrite the whole function to P15's shape with the error-level report.
import re
p = 'drivers/cxl/core/mbox.c'
s = open(p).read()
assert s.count('<<<<<<<') == 1 and s.count('>>>>>>>') == 1, "unexpected conflict count"
start = s.index('static void cxl_online_group(struct cxl_memdev_state *mds,')
assert start < s.index('<<<<<<<')
end = s.index('\n}\n', s.index('>>>>>>>')) + len('\n}\n')
new = '''static void cxl_online_group(struct cxl_memdev_state *mds,
			     struct cxl_dc_tag_group *group)
{
	struct device *dev = mds->cxlds.dev;
	LIST_HEAD(acks);
	uuid_t tag;
	int cnt, rc;

	/* Stage the release first: a failed online frees @group */
	uuid_copy(&tag, &group->uuid);
	cnt = stage_group_release(group, &acks);

	rc = cxl_online_tag_group(group);
	if (rc) {
		dev_warn(dev, "Tag %pUb: failed to online tag group (%d)\\n",
			 &tag, rc);
		goto release;
	}

	rc = cxlr_notify_extent(group, DCD_ADD_CAPACITY);
	if (rc) {
		dev_warn(dev, "Tag %pUb: dax region refused tag group (%d)\\n",
			 &tag, rc);
		cxl_rm_tag_group(group);
		goto release;
	}
	goto out;

release:
	rc = cnt < 0 ? cnt :
	     cxl_send_dc_response(mds, CXL_MBOX_OP_RELEASE_DC, &acks);
	if (rc)
		dev_err(dev,
			"Tag %pUb: failed to release (%d); capacity stays assigned to the host\\n",
			&tag, rc);
out:
	drop_extent_group(&acks);
}
'''
s = s[:start] + new + s[end:]
assert '<<<<<<<' not in s and '>>>>>>>' not in s and '=======' not in s
open(p, 'w').write(s)
print("p15b ok")

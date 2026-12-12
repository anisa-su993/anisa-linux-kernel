# P06: a Release DC that fails, after a group could not be onlined or at
# region teardown, is reported at error level (Richard Cheng's retry
# question).  The host does not retry; the device goes on counting that
# capacity as the host's.  One line per failed command: a per-extent list
# would be cut by the ratelimit exactly when it is long.
p = 'drivers/cxl/core/mbox.c'
s = open(p).read()

old = '''	struct cxl_memdev_state *mds = cxled_to_mds(group->cxlr_dax->cxled);
	LIST_HEAD(acks);
	int cnt;

	cnt = stage_group_release(group, &acks);
	if (cnt < 0 ||
	    cxl_send_dc_response(mds, CXL_MBOX_OP_RELEASE_DC, &acks))
		dev_dbg(mds->cxlds.dev, "Failed to release tag %pUb\\n",
			&group->uuid);
	drop_extent_group(&acks);
'''
new = '''	struct cxl_memdev_state *mds = cxled_to_mds(group->cxlr_dax->cxled);
	LIST_HEAD(acks);
	int cnt, rc;

	cnt = stage_group_release(group, &acks);
	rc = cnt < 0 ? cnt :
	     cxl_send_dc_response(mds, CXL_MBOX_OP_RELEASE_DC, &acks);
	if (rc)
		dev_err(mds->cxlds.dev,
			"Tag %pUb: failed to release (%d); capacity stays assigned to the host\\n",
			&group->uuid, rc);
	drop_extent_group(&acks);
'''
assert s.count(old) == 1
s = s.replace(old, new)

old = '''		dev_warn(dev, "Tag %pUb: failed to online tag group (%d)\\n",
			 &tag, rc);
		if (cnt < 0 ||
		    cxl_send_dc_response(mds, CXL_MBOX_OP_RELEASE_DC, &acks))
			dev_dbg(dev, "Tag %pUb: failed to release\\n", &tag);
	}
	drop_extent_group(&acks);
'''
new = '''		dev_warn(dev, "Tag %pUb: failed to online tag group (%d)\\n",
			 &tag, rc);
		rc = cnt < 0 ? cnt :
		     cxl_send_dc_response(mds, CXL_MBOX_OP_RELEASE_DC, &acks);
		if (rc)
			dev_err(dev,
				"Tag %pUb: failed to release (%d); capacity stays assigned to the host\\n",
				&tag, rc);
	}
	drop_extent_group(&acks);
'''
assert s.count(old) == 1
s = s.replace(old, new)
open(p, 'w').write(s)
print("p06b ok")

# P12: a failed release of recovered extents is reported like any other
# failed Release DC, at error level.
p = 'drivers/cxl/core/mbox.c'
s = open(p).read()
old = '''	if (cxl_send_dc_response(mds, CXL_MBOX_OP_RELEASE_DC, group))
		dev_warn(mds->cxlds.dev,
			 "Tag %pUb: failed to release recovered extents\\n", tag);
}
'''
new = '''	int rc = cxl_send_dc_response(mds, CXL_MBOX_OP_RELEASE_DC, group);

	if (rc)
		dev_err(mds->cxlds.dev,
			"Tag %pUb: failed to release recovered extents (%d); capacity stays assigned to the host\\n",
			tag, rc);
}
'''
assert s.count(old) == 1
s = s.replace(old, new)
open(p, 'w').write(s)
print("p12c ok")

# r21: recovery-scan commit (position 11).  Sashiko #20 (rest): a recovered
# group that repeats a tag or a range the host holds is dropped, not released
# back: a Release DC for it would name capacity the host is using.
def edit(p, old, new):
    s = open(p).read()
    assert s.count(old) == 1, (p, s.count(old), old[:60])
    open(p, "w").write(s.replace(old, new))

p = "drivers/cxl/core/mbox.c"
edit(p, """	tag_group = mds->dc_chain.group;
	mds->dc_chain.group = NULL;
	if (tag_group)
		cxl_rm_tag_group(tag_group);
	/* A fresh group is simply left out of the Add response */
	if (existing)
		cxl_release_recovered(mds, tag, group);
	return rc;
}
""", """	tag_group = mds->dc_chain.group;
	mds->dc_chain.group = NULL;
	if (tag_group)
		cxl_rm_tag_group(tag_group);
	/* A fresh group is simply left out of the Add response */
	if (!existing)
		return rc;
	/* A Release DC for what the host holds would free capacity in use */
	if (rc == -EEXIST || rc == -EBUSY)
		dev_err(dev,
			"Tag %pUb: recovered group repeats a tag or range the host holds; dropping it\\n",
			tag);
	else
		cxl_release_recovered(mds, tag, group);
	return rc;
}
""")

p = "drivers/cxl/core/extent.c"
edit(p, """	case CXL_EXT_OVERLAP:
		return -ENXIO;
	case CXL_EXT_NEW:
""", """	case CXL_EXT_OVERLAP:
		return -EEXIST;
	case CXL_EXT_NEW:
""")
print("applied")

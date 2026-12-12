# P04: (14) register the chain-drop devres action after the steps that fail
# while the port topology is still coming up; (15) drain the DC event log
# after the four standard logs.
p = 'drivers/cxl/mem.c'
s = open(p).read()
block = '''	/* A DC event chain still open when the driver detaches goes with it */
	if (mds) {
		rc = devm_add_action_or_reset(dev, cxl_drop_dc_chain, mds);
		if (rc)
			return rc;
	}

'''
assert s.count(block) == 1
s = s.replace(block, '')
anchor = '''	/*
	 * The kernel may be operating out of CXL memory on this device,
'''
assert s.count(anchor) == 1
s = s.replace(anchor, '''	/*
	 * An open DC event chain goes with the driver.  Registered this late
	 * so that a probe that fails and is retried does not drop a chain.
	 */
	if (mds) {
		rc = devm_add_action_or_reset(dev, cxl_drop_dc_chain, mds);
		if (rc)
			return rc;
	}

''' + anchor)
open(p, 'w').write(s)

p = 'drivers/cxl/core/mbox.c'
s = open(p).read()
old = '''	dev_dbg(mds->cxlds.dev, "Reading event logs: %x\\n", status);

	if (cxl_dcd_supported(mds) && (status & CXLDEV_EVENT_STATUS_DCD))
		cxl_mem_get_records_log(mds, CXL_EVENT_TYPE_DCD);
	if (status & CXLDEV_EVENT_STATUS_FATAL)
		cxl_mem_get_records_log(mds, CXL_EVENT_TYPE_FATAL);
	if (status & CXLDEV_EVENT_STATUS_FAIL)
		cxl_mem_get_records_log(mds, CXL_EVENT_TYPE_FAIL);
	if (status & CXLDEV_EVENT_STATUS_WARN)
		cxl_mem_get_records_log(mds, CXL_EVENT_TYPE_WARN);
	if (status & CXLDEV_EVENT_STATUS_INFO)
		cxl_mem_get_records_log(mds, CXL_EVENT_TYPE_INFO);
}
'''
new = '''	dev_dbg(mds->cxlds.dev, "Reading event logs: %x\\n", status);

	if (status & CXLDEV_EVENT_STATUS_FATAL)
		cxl_mem_get_records_log(mds, CXL_EVENT_TYPE_FATAL);
	if (status & CXLDEV_EVENT_STATUS_FAIL)
		cxl_mem_get_records_log(mds, CXL_EVENT_TYPE_FAIL);
	if (status & CXLDEV_EVENT_STATUS_WARN)
		cxl_mem_get_records_log(mds, CXL_EVENT_TYPE_WARN);
	if (status & CXLDEV_EVENT_STATUS_INFO)
		cxl_mem_get_records_log(mds, CXL_EVENT_TYPE_INFO);
	/* Last: the extents of a DC record take work, a fatal record cannot wait */
	if (cxl_dcd_supported(mds) && (status & CXLDEV_EVENT_STATUS_DCD))
		cxl_mem_get_records_log(mds, CXL_EVENT_TYPE_DCD);
}
'''
assert s.count(old) == 1
s = s.replace(old, new)
open(p, 'w').write(s)
print("p04 ok")

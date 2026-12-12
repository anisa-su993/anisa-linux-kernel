# Sysfs commit: (D15) re-evaluate the dynamic_ram_1 group when
# cxl_event_config() disables DCD after the memdev registered.
p = 'drivers/cxl/pci.c'
s = open(p).read()
old = '''	int rc, pmu_count;
	unsigned int i;
	bool irq_avail;
	u16 dvsec;
'''
new = '''	bool irq_avail, dcd_supported;
	int rc, pmu_count;
	unsigned int i;
	u16 dvsec;
'''
assert s.count(old) == 1
s = s.replace(old, new)
old = '''	rc = cxl_event_config(host_bridge, mds, irq_avail);
	if (rc)
		return rc;

'''
new = '''	dcd_supported = cxl_dcd_supported(mds);
	rc = cxl_event_config(host_bridge, mds, irq_avail);
	if (rc)
		return rc;

	/* cxl_event_config() may have disabled DCD; dynamic_ram_1 is keyed on it */
	if (dcd_supported && !cxl_dcd_supported(mds))
		cxl_memdev_update_perf(cxlmd);

'''
assert s.count(old) == 1
s = s.replace(old, new)
open(p, 'w').write(s)
print("p22 ok")

# Sysfs commit: (D16) shareable/read_only are hidden until the partition's
# DSMAS entry has been applied, like qos_class; the flags-only CDAT path
# refreshes the groups too.
def edit(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:50])
        s = s.replace(old, new)
    open(path, 'w').write(s)

edit('include/cxl/cxl.h', [
(''' * @read_only: Is the partition read-only (from its CDAT DSMAS entry)
''',
''' * @read_only: Is the partition read-only (from its CDAT DSMAS entry)
 * @dsmas_applied: @shareable and @read_only have been read from CDAT
'''),
('''	bool shareable;
	bool read_only;
};
''',
'''	bool shareable;
	bool read_only;
	bool dsmas_applied;
};
'''),
])

edit('drivers/cxl/core/cdat.c', [
('''				part->shareable = dent->shareable;
				part->read_only = dent->read_only;
				dc_matched = true;
''',
'''				part->shareable = dent->shareable;
				part->read_only = dent->read_only;
				part->dsmas_applied = true;
				dc_matched = true;
'''),
('''		cxl_memdev_apply_dsmas(cxlds, dsmas_xa, CXL_DSMAS_APPLY_FLAGS);
		return;
''',
'''		cxl_memdev_apply_dsmas(cxlds, dsmas_xa, CXL_DSMAS_APPLY_FLAGS);
		/* The DC partition's flags are known now; show them */
		cxl_memdev_update_perf(cxlmd);
		return;
'''),
])

edit('drivers/cxl/core/memdev.c', [
('''	    part->perf.qos_class == CXL_QOS_CLASS_INVALID)
		return 0;

	return a->mode;
}
''',
'''	    part->perf.qos_class == CXL_QOS_CLASS_INVALID)
		return 0;

	if ((a == &dev_attr_dynamic_ram_1_shareable.attr ||
	     a == &dev_attr_dynamic_ram_1_read_only.attr) &&
	    !part->dsmas_applied)
		return 0;

	return a->mode;
}
'''),
])

edit('Documentation/ABI/testing/sysfs-bus-cxl', [
('''		(RO) 1 if the device reports the partition as shareable,
		respectively read-only, in its CDAT DSMAS flags, 0 otherwise.
''',
'''		(RO) 1 if the device reports the partition as shareable,
		respectively read-only, in its CDAT DSMAS flags, 0 otherwise.
		Present once the device's CDAT has been read, which happens
		when its endpoint port probes; absent until then.
'''),
])
print("p22b ok")

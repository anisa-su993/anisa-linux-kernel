# Mock commit 2: the mock CDAT parser stands in for cxl_memdev_apply_dsmas(),
# so it must mark the DC partition's DSMAS flags as applied (D16 keys the
# shareable/read_only attributes on that).
p = 'tools/testing/cxl/test/cxl.c'
s = open(p).read()
old = '''		if (cxlds->part[i].mode == CXL_PARTMODE_DYNAMIC_RAM &&
		    cxlds->serial == MOCK_DC_SHAREABLE_SERIAL)
			cxlds->part[i].shareable = true;
	}

	cxl_memdev_update_perf(cxlmd);
'''
new = '''		if (cxlds->part[i].mode != CXL_PARTMODE_DYNAMIC_RAM)
			continue;
		if (cxlds->serial == MOCK_DC_SHAREABLE_SERIAL)
			cxlds->part[i].shareable = true;
		/* Stands in for cxl_memdev_apply_dsmas(): the flags are known */
		cxlds->part[i].dsmas_applied = true;
	}

	cxl_memdev_update_perf(cxlmd);
'''
assert s.count(old) == 1
s = s.replace(old, new)
open(p, 'w').write(s)
print("mock2c ok")

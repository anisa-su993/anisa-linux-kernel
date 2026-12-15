# r21l (Sashiko r21f CXL #29, #34): file-local data gets static; the mock
# disables DCD when cxl_configure_dcd() fails, as cxl_pci does.
# argv[1]: tree (default .)
import sys
d = sys.argv[1] if len(sys.argv) > 1 else '.'
p = d + '/tools/testing/cxl/test/mem.c'
s = open(p).read()
for old, new in [
 ('/* Pretend to have some previous accepted extents */\nstruct pre_ext_info {',
  '/* Pretend to have some previous accepted extents */\nstatic struct pre_ext_info {'),
 ('\nstruct cxl_test_dcd dcd_event_rec_template = {',
  '\nstatic struct cxl_test_dcd dcd_event_rec_template = {'),
 ('''	if (cxl_dcd_supported(mds))
		cxl_configure_dcd(mds, &range_info);
''',
  '''	if (cxl_dcd_supported(mds)) {
		rc = cxl_configure_dcd(mds, &range_info);
		if (rc)
			cxl_disable_dcd(mds);
	}
'''),
]:
    assert s.count(old) == 1, (old[:50], s.count(old))
    s = s.replace(old, new)
open(p, 'w').write(s)

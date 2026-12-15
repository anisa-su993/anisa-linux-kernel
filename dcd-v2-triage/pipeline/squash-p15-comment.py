# r21l (Sashiko r21f CXL #24): say what the memdev lock serializes the
# dynamic_ram_1 refresh with.  argv[1]: tree (default .)
import sys
d = sys.argv[1] if len(sys.argv) > 1 else '.'
p = d + '/drivers/cxl/pci.c'
s = open(p).read()
old = '''	 * it.  The memdev lock serializes the refresh with the endpoint probe's.
'''
new = '''	 * it.  The memdev lock serializes the refresh with the one the endpoint
	 * port probe makes under cxl_mem_probe(), which holds it.
'''
assert s.count(old) == 1, s.count(old)
open(p, 'w').write(s.replace(old, new))

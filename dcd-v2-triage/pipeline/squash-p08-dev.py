# r19: P08 introduces the `dev` local to cxl_validate_extent() (A43); the length
# check P05 added (squash-p05-zero.py) uses it too from here on.
p = 'drivers/cxl/core/extent.c'
s = open(p).read()
old = '''	if (!length || start_dpa + length - 1 < start_dpa) {
		dev_err_ratelimited(mds->cxlds.dev,
'''
new = '''	if (!length || start_dpa + length - 1 < start_dpa) {
		dev_err_ratelimited(dev,
'''
assert s.count(old) == 1, s.count(old)
open(p, 'w').write(s.replace(old, new))
print("p08-dev ok")

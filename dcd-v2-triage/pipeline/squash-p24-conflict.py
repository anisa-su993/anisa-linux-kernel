# Resolve the cxl.h conflict at "Expose tag group uuid and size in sysfs":
# both sides add a member after nr_extents; keep size (theirs) then devs (ours).
import re
p = 'drivers/cxl/cxl.h'
s = open(p).read()
pat = re.compile(r'<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n', re.S)
blocks = pat.findall(s)
assert len(blocks) == 2, len(blocks)
assert 'devs' in blocks[0][0] and 'size' in blocks[0][1]
assert 'devs' in blocks[1][0] and 'size' in blocks[1][1]
s = pat.sub(lambda m: m.group(2) + m.group(1), s)
assert '<<<<' not in s and '>>>>' not in s
open(p, 'w').write(s)
print("p24 conflict resolved")

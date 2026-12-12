# Resolve the cxl-driver.rst conflict at "Document DC-backed DAX regions"
# (r11): P26 extends the sentence before the Alignment bullet and P14 (r11)
# rewrote the bullet itself.  Keep both.
import re
p = 'Documentation/driver-api/cxl/linux/cxl-driver.rst'
s = open(p).read()
pat = re.compile(r'<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n', re.S)
blocks = pat.findall(s)
assert len(blocks) == 1, len(blocks)
ours, theirs = blocks[0]
o, t = ours.splitlines(True), theirs.splitlines(True)
assert t[0].startswith('  in which the extents arrived.  The DAX layer') and t[1].startswith('  0..n-1 order')
assert o[1].startswith('* `Alignment`: the host physical address')
s = pat.sub(lambda m: ''.join(t[:2] + o[1:]), s)
assert '<<<<' not in s and '>>>>' not in s
open(p, 'w').write(s)
print("p26 conflict resolved")

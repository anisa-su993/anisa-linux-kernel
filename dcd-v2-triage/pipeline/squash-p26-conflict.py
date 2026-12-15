# Resolve the cxl-driver.rst conflict at "Document DC-backed DAX regions"
# (r11): P26 extends the sentence before the Alignment bullet and P14 (r11)
# rewrote the bullet itself.  Keep both.
import re
p = 'Documentation/driver-api/cxl/linux/cxl-driver.rst'
s = open(p).read()
pat = re.compile(r'<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n', re.S)
blocks = pat.findall(s)
assert len(blocks) == 2, len(blocks)
ours, theirs = blocks[0]
o, t = ours.splitlines(True), theirs.splitlines(True)
assert t[0].startswith('  in which the extents arrived.  The DAX layer') and t[1].startswith('  0..n-1 order')
assert o[1].startswith('* `Alignment`: the host physical address')
# r20: P14 says a record for part of a held extent names the whole of it (CXL #26);
# P26 adds the DAX layer's say to the same bullet.  Keep both.
ours2, theirs2 = blocks[1]
assert ours2.startswith("* An extent whose range lies within an extent the host holds releases")
assert theirs2.startswith("* An extent that names an extent the host holds releases that extent's")
# r21: the DAX layer is asked first and the invalidation is once per region (D3, #15).
bullet2 = """* An extent whose range lies within an extent the host holds releases
  that extent's group (the host cannot split an extent, so a record for
  part of one names the whole of it): the DAX layer is asked to let the
  capacity go, the region's cached lines are invalidated, once for all
  of the chain's groups in that region, and the group's devices are
  removed.  If the DAX layer refuses because the capacity is still in
  use, or the invalidation fails, the group is left out of the
  response, so the host keeps the capacity and the device may retry.
"""
first = [True]
def sub(m):
    if first[0]:
        first[0] = False
        return ''.join(t[:2] + o[1:])
    return bullet2
s = pat.sub(sub, s)
assert '<<<<' not in s and '>>>>' not in s
open(p, 'w').write(s)
print("p26 conflict resolved")

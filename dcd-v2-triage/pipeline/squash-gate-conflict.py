# Resolve the mbox.c conflicts that follow the alignment gate's move into
# cxl_validate_extent() (P07, r11): later commits add code next to, or inside,
# the cxl_validate_group() block that no longer exists.  Take their side, minus
# the gate block and the pgtable include the gate needed.
import re, sys
p = 'drivers/cxl/core/mbox.c'
s = open(p).read()
pat = re.compile(r'<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n', re.S)
gate = re.compile(r'\t\tif \(cxl_validate_group\(mds, &tag, &group\)\) \{\n.*?\n\t\t\}\n\n', re.S)
# the old DPA-based helper, from its comment body (the opening "/*" is shared
# context) through the "/*" that opens the next comment
# the gate function itself, from its comment body through the "/*" that opens
# the next comment (P15 changes that next comment, so git joins the two)
validate = re.compile(r' \* Validate a tag @group before building it\..*?static int cxl_validate_group\(.*?\n\}\n\n/\*\n', re.S)
partial = '--partial' in sys.argv	# leave blocks this script does not know
aligned = re.compile(r' \* Extents need to be aligned.*?static bool cxl_extent_dcd_aligned\(const struct cxl_extent \*extent\)\n\{.*?\n\}\n\n/\*\n', re.S)
n = 0
def resolve(m):
    global n
    ours, theirs = m.group(1), m.group(2)
    n += 1
    if 'static int cxl_validate_group' in theirs:
        out, k = validate.subn('', theirs)
        assert k == 1, theirs
        return out
    if 'cxl_extent_dcd_aligned' in theirs:
        out, k = aligned.subn('', theirs)
        assert k == 1 and ours.strip() == '', theirs
        return out
    if 'cxl_validate_group' in theirs:
        out, k = gate.subn('', theirs)
        assert k == 1, theirs
        return out
    if ours.strip() == '':
        return theirs.replace('#include <linux/pgtable.h>\n', '')
    if partial:
        n -= 1
        return m.group(0)
    raise SystemExit(f"unexpected conflict block:\n{ours}=======\n{theirs}")
s = pat.sub(resolve, s)
assert n >= 1
if not partial:
    assert '<<<<' not in s and '>>>>' not in s and '\n=======\n' not in s
assert 'cxl_validate_group' not in s and 'cxl_extent_dcd_aligned' not in s
assert 'PMD_SIZE' not in s and 'pgtable.h' not in s
open(p, 'w').write(s)
print(f"gate conflict resolved ({n} blocks)")

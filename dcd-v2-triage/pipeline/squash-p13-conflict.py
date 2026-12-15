# r21: resolve the overflow commit's (position 13) conflicts: it adds
# cxl_unlisted_group() next to cxl_flush_rm_tag_group(), gone since r21's
# position 10.  Take the commit's side without the flush helper.
import re
pat = re.compile(r'<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n', re.S)

def resolve(p, drops):
    s = open(p).read()
    blocks = pat.findall(s)
    assert len(blocks) == len(drops), (p, len(blocks))
    outs = []
    for (ours, theirs), drop in zip(blocks, drops):
        assert ours == '', (p, ours[:60])
        assert theirs.count(drop) == 1, (p, drop[:60])
        outs.append(theirs.replace(drop, ''))
    s = pat.sub(lambda m: outs.pop(0), s)
    assert '<<<<' not in s and '>>>>' not in s and '=======' not in s
    assert 'cxl_flush_rm_tag_group' not in s
    open(p, 'w').write(s)

resolve('drivers/cxl/core/core.h', [
    'int cxl_flush_rm_tag_group(struct cxl_dc_tag_group *group);\n',
    'static inline int cxl_flush_rm_tag_group(struct cxl_dc_tag_group *group)\n{\n\treturn -ENXIO;\n}\n\n',
])
s = open('drivers/cxl/core/extent.c').read()
m = re.search(r'/\*\*\n \* cxl_flush_rm_tag_group\(\).*?\n}\n\n', s, re.S)
assert m, "flush helper not in the conflict block"
resolve('drivers/cxl/core/extent.c', [m.group(0)])
print("p13 conflicts resolved")

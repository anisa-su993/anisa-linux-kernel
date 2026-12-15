# The dax region pins its memdev and uses the memdev's driver state only under
# cxl_memdev_rwsem.  Applies to a kernel tree given as argv[1].
import sys, pathlib
root = pathlib.Path(sys.argv[1])

def edit(rel, old, new, count=1):
    p = root / rel
    s = p.read_text()
    assert s.count(old) == count, (rel, s.count(old), old[:70])
    p.write_text(s.replace(old, new))

edit("drivers/cxl/core/extent.c",
"""		if (cxled_to_mds(group->cxlr_dax->cxled) != mds)
""",
"""		if (group->cxlr_dax->cxlmd != mds->cxlds.cxlmd)
""")
print("applied")

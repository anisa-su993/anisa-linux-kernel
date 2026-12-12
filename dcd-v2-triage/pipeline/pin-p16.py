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
"""	struct cxl_endpoint_decoder *cxled = dc_extent->group->cxlr_dax->cxled;
	struct cxl_dev_state *cxlds = cxled_to_memdev(cxled)->cxlds;
""",
"""	struct cxl_dax_region *cxlr_dax = dc_extent->group->cxlr_dax;
	struct cxl_endpoint_decoder *cxled = cxlr_dax->cxled;
	struct cxl_dev_state *cxlds = cxlr_dax->cxlmd->cxlds;
""")
print("applied")

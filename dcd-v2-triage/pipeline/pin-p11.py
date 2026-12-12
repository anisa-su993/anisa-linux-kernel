# The dax region pins its memdev and uses the memdev's driver state only under
# cxl_memdev_rwsem.  Applies to a kernel tree given as argv[1].
import sys, pathlib
root = pathlib.Path(sys.argv[1])

def edit(rel, old, new, count=1):
    p = root / rel
    s = p.read_text()
    assert s.count(old) == count, (rel, s.count(old), old[:70])
    p.write_text(s.replace(old, new))

edit("drivers/cxl/core/mbox.c",
"""	struct cxl_endpoint_decoder *cxled = cxlr_dax->cxled;
	struct cxl_memdev_state *mds = cxled_to_mds(cxled);
	struct range dpa_range;
	LIST_HEAD(recovered);
	LIST_HEAD(outside);
	int rc;

	/*
	 * Building a group goes through mds->dc_chain.group, shared with the
""",
"""	struct cxl_endpoint_decoder *cxled = cxlr_dax->cxled;
	struct cxl_memdev *cxlmd = cxlr_dax->cxlmd;
	struct cxl_memdev_state *mds = NULL;
	struct range dpa_range;
	LIST_HEAD(recovered);
	LIST_HEAD(outside);
	int rc;

	/*
	 * An admin's detach clears the decoder's region without waiting for
	 * this probe, and the memdev's removal waits only for an attached
	 * decoder, so the memdev can go away mid-scan.  Its driver state goes
	 * with it: hold cxl_memdev_rwsem across the read.
	 */
	guard(rwsem_read)(&cxl_memdev_rwsem);
	if (cxlmd->cxlds)
		mds = to_cxl_memdev_state(cxlmd->cxlds);
	if (!mds)
		return -ENXIO;

	/*
	 * Building a group goes through mds->dc_chain.group, shared with the
""")

edit("drivers/cxl/core/region_dax.c",
""" * before it waits for this probe.  The scan uses the decoder recorded at
 * allocation instead; cxlr_dax holds a reference on it.
""",
""" * before it waits for this probe.  The scan uses the decoder and memdev
 * recorded at allocation instead; cxlr_dax holds references on both.
""")

print("applied")

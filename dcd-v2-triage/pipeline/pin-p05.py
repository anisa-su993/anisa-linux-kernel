# The dax region pins its memdev and uses the memdev's driver state only under
# cxl_memdev_rwsem.  Applies to a kernel tree given as argv[1].
import sys, pathlib
root = pathlib.Path(sys.argv[1])

def edit(rel, old, new, count=1):
    p = root / rel
    s = p.read_text()
    assert s.count(old) == count, (rel, s.count(old), old[:70])
    p.write_text(s.replace(old, new))

edit("drivers/cxl/cxl.h",
"""	/* The region's single endpoint decoder: DC regions are not interleaved */
	struct cxl_endpoint_decoder *cxled;
""",
"""	/*
	 * The region's single endpoint decoder (DC regions are not
	 * interleaved) and its memdev, both held: the teardown that returns
	 * the groups runs after the detach that started it dropped the lock.
	 * The memdev's driver state is used under cxl_memdev_rwsem only.
	 */
	struct cxl_endpoint_decoder *cxled;
	struct cxl_memdev *cxlmd;
""")

edit("drivers/cxl/core/region_dax.c",
"""	if (cxlr_dax->cxled)
		put_device(&cxlr_dax->cxled->cxld.dev);
""",
"""	if (cxlr_dax->cxled) {
		put_device(&cxlr_dax->cxlmd->dev);
		put_device(&cxlr_dax->cxled->cxld.dev);
	}
""")
edit("drivers/cxl/core/region_dax.c",
"""	/*
	 * DC regions are not interleaved.  The decoder may detach from the
	 * region while its groups are still held, so hold a reference.
	 */
	if (cxlr->mode == CXL_PARTMODE_DYNAMIC_RAM) {
		cxlr_dax->cxled = p->targets[0];
		get_device(&cxlr_dax->cxled->cxld.dev);
	}
""",
"""	/*
	 * DC regions are not interleaved.  The decoder may detach from the
	 * region while its groups are still held, and the teardown that
	 * returns them to the device runs after that detach dropped the
	 * lock, so hold the decoder and the memdev it belongs to, as a pmem
	 * region holds the memdevs it maps.  A reference keeps the memdev,
	 * not its driver state: that is read under cxl_memdev_rwsem.
	 */
	if (cxlr->mode == CXL_PARTMODE_DYNAMIC_RAM) {
		cxlr_dax->cxled = p->targets[0];
		get_device(&cxlr_dax->cxled->cxld.dev);
		cxlr_dax->cxlmd = cxled_to_memdev(cxlr_dax->cxled);
		get_device(&cxlr_dax->cxlmd->dev);
	}
""")
edit("drivers/cxl/core/memdev.c",
"static DECLARE_RWSEM(cxl_memdev_rwsem);\n",
"DECLARE_RWSEM(cxl_memdev_rwsem);\n")
edit("drivers/cxl/core/core.h",
"""void cxl_send_group_release(struct cxl_dc_tag_group *group);
""",
"""/*
 * Serializes cxlmd->cxlds against cxl_memdev_shutdown().  Hold for read to
 * use a memdev's driver state from outside its driver and the event path.
 */
extern struct rw_semaphore cxl_memdev_rwsem;
void cxl_send_group_release(struct cxl_memdev_state *mds,
			    struct cxl_dc_tag_group *group);
""")

edit("drivers/cxl/core/mbox.c",
"""/* Give @group's capacity back to the device with a Release DC */
void cxl_send_group_release(struct cxl_dc_tag_group *group)
{
	struct cxl_memdev_state *mds = cxled_to_mds(group->cxlr_dax->cxled);
	LIST_HEAD(acks);
""",
"""/* Give @group's capacity back to the device with a Release DC */
void cxl_send_group_release(struct cxl_memdev_state *mds,
			    struct cxl_dc_tag_group *group)
{
	LIST_HEAD(acks);
""")
edit("drivers/cxl/core/extent.c",
"""/*
 * Region teardown: the host gives every group of @cxlr_dax back to the
 * device, which may then reassign the range, so the region's cached lines
 * are invalidated first.  Teardown cannot be refused: a failed invalidation
 * is reported by cxl_region_invalidate_memregion() and the release goes on.
 */
void cxl_dax_region_release_groups(struct cxl_dax_region *cxlr_dax)
{
	struct cxl_dc_tag_group *group;

	guard(rwsem_write)(&cxl_rwsem.region);
	group = cxlr_dax_first_group(cxlr_dax);
	if (!group)
		return;
	cxl_region_invalidate_memregion(cxlr_dax->cxlr);
	do {
		cxl_send_group_release(group);
		cxl_rm_tag_group(group);
	} while ((group = cxlr_dax_first_group(cxlr_dax)));
}
""",
"""/*
 * Give every group of @cxlr_dax back with a Release DC, then remove it.  The
 * region's cached lines are invalidated first, as the device may reassign
 * the range; a failed invalidation is reported and the release goes on.
 *
 * The memdev may be deleted by now, as the detach that started this teardown
 * dropped cxl_rwsem.region before releasing the region driver.  The reference
 * in cxlr_dax keeps struct cxl_memdev; cxl_memdev_rwsem keeps cxlmd->cxlds,
 * which cxl_memdev_shutdown() clears on deletion.  A deleted device gets no
 * Release DC.
 */
void cxl_dax_region_release_groups(struct cxl_dax_region *cxlr_dax)
{
	struct cxl_memdev *cxlmd = cxlr_dax->cxlmd;
	struct cxl_memdev_state *mds = NULL;
	struct cxl_dc_tag_group *group;

	/* Lock order: cxl_memdev_rwsem, then cxl_rwsem.region; the scan does the same */
	guard(rwsem_read)(&cxl_memdev_rwsem);
	guard(rwsem_write)(&cxl_rwsem.region);
	group = cxlr_dax_first_group(cxlr_dax);
	if (!group)
		return;
	if (cxlmd->cxlds)
		mds = to_cxl_memdev_state(cxlmd->cxlds);
	if (!mds)
		dev_dbg(&cxlr_dax->dev, "%s gone; dropping its groups unreleased\\n",
			dev_name(&cxlmd->dev));
	cxl_region_invalidate_memregion(cxlr_dax->cxlr);
	do {
		if (mds)
			cxl_send_group_release(mds, group);
		cxl_rm_tag_group(group);
	} while ((group = cxlr_dax_first_group(cxlr_dax)));
}
""")
print("applied")

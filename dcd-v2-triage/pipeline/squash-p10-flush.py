# r21: release commit (position 10).  Sashiko #15/#17: the groups a chain
# names are resolved before any is torn down, and a region's cached lines are
# invalidated once for all of the chain's groups there.  cxl_queue_group_release()
# and cxl_flush_rm_tag_group() go away; nothing is torn down while the chain's
# records are walked, so a record can no longer find a sibling's group gone.
def edit(p, old, new):
    s = open(p).read()
    assert s.count(old) == 1, (p, s.count(old), old[:60])
    open(p, "w").write(s.replace(old, new))

p = "drivers/cxl/core/mbox.c"
s = open(p).read()
start_marker = """/*
 * Tear @group down and queue every member on @acks.  Members are queued
 * before cxl_rm_tag_group() frees them; on failure nothing is queued and the
 * group stays intact for the device to retry.  Returns the number queued.
 */
static int cxl_queue_group_release(struct cxl_dc_tag_group *group,
"""
assert s.count(start_marker) == 1
i = s.index(start_marker)
j = s.index("static int cxl_rm_pending(struct cxl_memdev_state *mds)\n", i)
k = s.index("\n}\n", j) + 3
old = s[i:k]
assert old.count("static int count_release_acks(") == 1
assert "cxl_queue_group_release(group, &acks)" in old
new = """/*
 * Upper bound on the entries a Release DC for @pending carries: every
 * untracked extent, and every member of each group an extent names.  A
 * group named twice counts twice; the mailbox payload caps the size.
 */
static int count_release_acks(struct cxl_memdev_state *mds,
			      struct list_head *pending)
{
	struct cxl_extent_list_node *pos;
	int cnt = 0;

	list_for_each_entry(pos, pending, list) {
		struct cxl_dc_tag_group *group;
		struct cxl_dc_extent *dc_extent;
		unsigned long idx;
		int rc;

		rc = cxl_resolve_extent(mds, &pos->extent, &group);
		if (rc == -ENXIO) {
			cnt++;
		} else if (!rc) {
			xa_for_each(&group->dc_extents, idx, dc_extent)
				cnt++;
		}
	}

	return cnt;
}

/* Whether a group before @groups[i] lies in the same region as it */
static bool region_invalidated(struct cxl_dc_tag_group **groups,
			       unsigned int i)
{
	struct cxl_region *cxlr = groups[i]->cxlr_dax->cxlr;

	while (i--)
		if (groups[i] && groups[i]->cxlr_dax->cxlr == cxlr)
			return true;
	return false;
}

/*
 * Invalidate the cached lines of each region that a group in @groups lies
 * in, once per region, before the capacity goes back to the device, which
 * may reassign it.  The groups of a region that cannot be invalidated are
 * cleared from @groups and stay intact for the device to retry.
 */
static void invalidate_group_regions(struct device *dev,
				     struct cxl_dc_tag_group **groups,
				     unsigned int n)
{
	for (unsigned int i = 0; i < n; i++) {
		struct cxl_region *cxlr;
		int rc;

		if (!groups[i] || region_invalidated(groups, i))
			continue;
		cxlr = groups[i]->cxlr_dax->cxlr;
		rc = cxl_region_invalidate_memregion(cxlr);
		if (!rc)
			continue;
		for (unsigned int j = i; j < n; j++) {
			if (!groups[j] || groups[j]->cxlr_dax->cxlr != cxlr)
				continue;
			dev_dbg(dev, "DC release of tag %pUb deferred: %d\\n",
				&groups[j]->uuid, rc);
			groups[j] = NULL;
		}
	}
}

/*
 * Process a staged Release chain.
 *
 * A tag group is one logical allocation: naming any extent of a group
 * releases the whole group, and members the chain did not name go back as
 * an unsolicited release (CXL r4.0 9.13.3).  Each extent is decided on its
 * own, so a group that refuses teardown, or an extent that overlaps owned
 * capacity without naming an owned extent, is held for the device to retry
 * while the rest proceed.  Extents the host is not tracking at all (nothing
 * owned in range) hold no capacity here and are acknowledged as named.
 *
 * The groups the chain names are resolved before any is torn down, so a
 * region's cached lines are invalidated once for all of its groups here.
 * Everything released is acknowledged in one Release DC (More-chained when
 * it outgrows the mailbox payload), allocated before the first teardown:
 * the groups are gone by then, so only the device can still refuse it.
 */
static int cxl_rm_pending(struct cxl_memdev_state *mds)
{
	struct list_head *pending = &mds->dc_chain.pending_extents;
	struct cxl_mailbox *cxl_mbox = &mds->cxlds.cxl_mbox;
	struct device *dev = mds->cxlds.dev;
	struct cxl_extent_list_node *pos, *tmp;
	unsigned int i, ngroups = 0;
	LIST_HEAD(acks);
	u32 max_extents;
	size_t pl_size;
	int rc;

	/* Excludes a region teardown, which releases its groups under the write lock */
	guard(rwsem_read)(&cxl_rwsem.region);

	/* Allocated before any teardown: a torn-down group cannot be put back */
	pl_size = dc_response_size(cxl_mbox, count_release_acks(mds, pending),
				   &max_extents);
	struct cxl_mbox_dc_response *response __free(kvfree) =
						kvzalloc(pl_size, GFP_KERNEL);
	if (!response)
		return -ENOMEM;

	/* The distinct groups the chain names: at most one per record */
	struct cxl_dc_tag_group **groups __free(kfree) =
		kcalloc(list_count_nodes(pending), sizeof(*groups), GFP_KERNEL);
	if (!groups)
		return -ENOMEM;

	list_for_each_entry_safe(pos, tmp, pending, list) {
		struct cxl_dc_tag_group *group;
		struct range r;

		rc = cxl_resolve_extent(mds, &pos->extent, &group);
		if (rc == -ENXIO) {	/* nothing owned in range */
			list_move_tail(&pos->list, &acks);
			continue;
		}
		if (rc) {
			r.start = le64_to_cpu(pos->extent.start_dpa);
			r.end = r.start + le64_to_cpu(pos->extent.length) - 1;
			dev_warn_ratelimited(dev,
					     "DC release %pra (%pUb) names no owned extent; holding for retry\\n",
					     &r, pos->extent.uuid);
			continue;
		}
		for (i = 0; i < ngroups; i++)
			if (groups[i] == group)
				break;
		if (i == ngroups)
			groups[ngroups++] = group;
	}

	invalidate_group_regions(dev, groups, ngroups);

	/* Members are queued before cxl_rm_tag_group() frees them */
	for (i = 0; i < ngroups; i++) {
		if (!groups[i])
			continue;
		rc = stage_group_release(groups[i], &acks);
		if (rc < 0) {
			dev_dbg(dev, "DC release of tag %pUb deferred: %d\\n",
				&groups[i]->uuid, rc);
			continue;
		}
		cxl_rm_tag_group(groups[i]);
	}

	rc = send_dc_response(cxl_mbox, CXL_MBOX_OP_RELEASE_DC, &acks, response,
			      max_extents);
	if (rc)
		dev_err(dev,
			"Failed to release %zu extents (%d); capacity stays assigned to the host\\n",
			list_count_nodes(&acks), rc);

	/* The caller frees @pending; hand the acknowledged entries back */
	list_splice(&acks, pending);
	return rc;
}
"""
s = s[:i] + new + s[k:]
assert "cxl_queue_group_release" not in s and "cxl_flush_rm_tag_group" not in s
open(p, "w").write(s)

p = "drivers/cxl/core/core.h"
edit(p, "int cxl_flush_rm_tag_group(struct cxl_dc_tag_group *group);\n", "")
edit(p, """static inline int cxl_flush_rm_tag_group(struct cxl_dc_tag_group *group)
{
	return -ENXIO;
}

""", "")

p = "drivers/cxl/core/extent.c"
s = open(p).read()
start = """/**
 * cxl_flush_rm_tag_group() - tear a tag group down for a device release
"""
assert s.count(start) == 1
i = s.index(start)
k = s.index("\n}\n", i) + 3
old = s[i:k]
assert "cxl_region_invalidate_memregion(group->cxlr_dax->cxlr)" in old
assert s[k] == "\n", repr(s[k:k+20])
s = s[:i] + s[k + 1:]
assert "cxl_flush_rm_tag_group" not in s
open(p, "w").write(s)
print("applied")

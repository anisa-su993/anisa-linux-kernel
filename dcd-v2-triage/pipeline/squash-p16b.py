# P16: (13b, 17) a Forced Capacity Release and a log-overflow resync share one
# path: read the extent list, give up every group with a member the device
# no longer lists, return the members it still lists, panic only for capacity
# in use.
import re

def rep(s, old, new, count=1):
    assert s.count(old) == count, (s.count(old), old[:70])
    return s.replace(old, new)

def replace_func(s, header, new):
    """Replace the function whose definition starts with @header (up to and
    including the opening brace line) through its closing '}' line."""
    i = s.find(header)
    assert i >= 0, header
    assert s.count(header) == 1, header
    j = s.find('\n}\n', i)
    assert j > i
    return s[:i] + new + s[j + 3:]

# ----------------------------------------------------------------- mbox.c
p = 'drivers/cxl/core/mbox.c'
s = open(p).read()

# stage_listed_members() before cxl_queue_group_release()
s = rep(s, '''/*
 * Tear @group down and queue every member on @acks.  Members are queued
 * before cxl_rm_tag_group() frees them; on failure nothing is queued and the
 * group stays intact for the device to retry.  Returns the number queued.
 */
static int cxl_queue_group_release(struct cxl_dc_tag_group *group,
				   struct list_head *acks)
{
''', '''/* Stage the members of @group that the device still lists, for a Release DC */
static int stage_listed_members(struct cxl_dc_tag_group *group,
				struct list_head *listed,
				struct list_head *acks)
{
	struct cxl_extent_list_node *pos;
	struct cxl_dc_extent *dc_extent;
	LIST_HEAD(members);
	unsigned long idx;
	int cnt = 0, rc;

	xa_for_each(&group->dc_extents, idx, dc_extent) {
		struct range *r = &dc_extent->dpa_range;

		list_for_each_entry(pos, listed, list)
			if (le64_to_cpu(pos->extent.start_dpa) == r->start &&
			    le64_to_cpu(pos->extent.length) == range_len(r))
				break;
		if (list_entry_is_head(pos, listed, list))
			continue;
		rc = stage_release_ack(&members, r);
		if (rc) {
			drop_extent_group(&members);
			return rc;
		}
		cnt++;
	}

	list_splice_tail(&members, acks);
	return cnt;
}

/*
 * Tear @group down and queue every member on @acks.  Members are queued
 * before cxl_rm_tag_group() frees them; on failure nothing is queued and the
 * group stays intact for the device to retry.  Returns the number queued.
 */
static int cxl_queue_group_release(struct cxl_dc_tag_group *group,
				   struct list_head *acks)
{
''')

# cxl_rm_pending(): a forced chain no longer comes here
s = rep(s, '''static int cxl_rm_pending(struct cxl_memdev_state *mds)
{
	bool forced = mds->dc_chain.event_type == DCD_FORCED_CAPACITY_RELEASE;
	struct list_head *pending = &mds->dc_chain.pending_extents;
''', '''static void __cxl_dc_resync(struct cxl_memdev_state *mds);

static int cxl_rm_pending(struct cxl_memdev_state *mds)
{
	struct list_head *pending = &mds->dc_chain.pending_extents;
''')
s = rep(s, '''		rc = cxl_queue_group_release(group, &acks);
		if (rc < 0) {
			/* The device has already taken back what is in use */
			if (forced && rc == -EBUSY)
				panic("%s: DC capacity forcibly released\\n",
				      dev_name(dev));
			dev_dbg(dev, "DC release of tag %pUb deferred: %d\\n",
				&group->uuid, rc);
			continue;
		}
''', '''		rc = cxl_queue_group_release(group, &acks);
		if (rc < 0) {
			dev_dbg(dev, "DC release of tag %pUb deferred: %d\\n",
				&group->uuid, rc);
			continue;
		}
''')

# handle_dcd_chain_event(): a forced chain is a resync
s = rep(s, '''		/* Fresh add events: extents are not yet accepted (not existing). */
		rc = cxl_add_pending(mds, &chain->pending_extents, false);
	} else {
		rc = cxl_rm_pending(mds);
	}
	clear_pending_extents(mds);
	return rc;
}
''', '''		/* Fresh add events: extents are not yet accepted (not existing). */
		rc = cxl_add_pending(mds, &chain->pending_extents, false);
	} else if (event->event_type == DCD_RELEASE_CAPACITY) {
		rc = cxl_rm_pending(mds);
	} else {
		/*
		 * Forced: the device has taken the capacity back and wants
		 * none of it returned.  Its extent list, not these records,
		 * says what the host lost.
		 */
		__cxl_dc_resync(mds);
		rc = 0;
	}
	clear_pending_extents(mds);
	return rc;
}
''')

# cxl_dc_resync(): split into the resync proper and the overflow entry point
new_resync = '''/*
 * Capacity the device no longer lists is gone: give up every group that lost
 * a member and return the members the device still lists, since the host
 * releases a group whole.  Capacity in use cannot be given up: panic.
 * Runs for a Forced Capacity Release chain and after a DC event log
 * overflow, under the memdev device lock and the chain lock.
 */
static void __cxl_dc_resync(struct cxl_memdev_state *mds)
{
	struct range all = { .end = U64_MAX };
	int retry = CXL_READ_EXTENT_LIST_RETRY;
	struct device *dev = mds->cxlds.dev;
	struct cxl_dc_tag_group *group;
	LIST_HEAD(listed);
	LIST_HEAD(unused);
	int rc;

	lockdep_assert_held(&mds->dc_chain.lock);
	guard(rwsem_read)(&cxl_rwsem.region);

	do {
		drop_extent_group(&listed);
		rc = cxl_read_extent_list(mds, &all, &listed, &unused);
	} while (rc == -EAGAIN && --retry);

	if (rc) {
		dev_err(dev, "DC extent list not read: %d\\n", rc);
		goto out;
	}

	while ((group = cxl_unlisted_group(mds, &listed))) {
		LIST_HEAD(acks);
		uuid_t tag;
		int cnt;

		/* Stage first: the flush frees @group */
		uuid_copy(&tag, &group->uuid);
		cnt = stage_listed_members(group, &listed, &acks);
		if (cxl_flush_rm_tag_group(group, true))
			panic("%s: DC capacity forcibly released\\n",
			      dev_name(dev));
		rc = cnt < 0 ? cnt : 0;
		if (!rc && !list_empty(&acks))
			rc = cxl_send_dc_response(mds, CXL_MBOX_OP_RELEASE_DC,
						  &acks);
		if (rc)
			dev_err(dev,
				"Tag %pUb: failed to release (%d); capacity stays assigned to the host\\n",
				&tag, rc);
		drop_extent_group(&acks);
	}
out:
	drop_extent_group(&listed);
}

/*
 * Records were lost to a DC event log overflow (CXL r4.0 9.13.3).  A lost
 * add is still pending on the device and a lost release is still listed, so
 * only a forced removal changes what the host may use.  An open chain may
 * have lost its remaining records: drop it.
 */
static void cxl_dc_resync(struct cxl_memdev_state *mds)
{
	guard(device)(&mds->cxlds.cxlmd->dev);
	guard(mutex)(&mds->dc_chain.lock);

	if (!list_empty(&mds->dc_chain.pending_extents) ||
	    mds->dc_chain.discard)
		cxl_dc_chain_abort(mds);
	__cxl_dc_resync(mds);
}
'''
s = replace_func(s, '''/*
 * Records were lost to a DC event log overflow (CXL r4.0 9.13.3).  A lost
 * add is still pending on the device and a lost release is still listed, so
 * only a forced removal changes what the host may use: capacity the host
 * holds that the device no longer lists.
 */
static void cxl_dc_resync(struct cxl_memdev_state *mds)
{
''', new_resync)
s = rep(s, '\trc = cxl_flush_rm_tag_group(group);\n', '\trc = cxl_flush_rm_tag_group(group, false);\n')
assert 'cxl_flush_rm_tag_group(group)' not in s
open(p, 'w').write(s)

# ----------------------------------------------------------------- core.h
p = 'drivers/cxl/core/core.h'
s = open(p).read()
s = rep(s, 'int cxl_flush_rm_tag_group(struct cxl_dc_tag_group *group);\n',
           'int cxl_flush_rm_tag_group(struct cxl_dc_tag_group *group, bool forced);\n')
s = rep(s, 'static inline int cxl_flush_rm_tag_group(struct cxl_dc_tag_group *group)\n',
           'static inline int cxl_flush_rm_tag_group(struct cxl_dc_tag_group *group,\n'
           '					 bool forced)\n')
open(p, 'w').write(s)

# ----------------------------------------------------------------- extent.c
p = 'drivers/cxl/core/extent.c'
s = open(p).read()
s = rep(s, '''/**
 * cxl_flush_rm_tag_group() - tear a tag group down for a device release
 * @group: the group to release
 *
 * The caller acknowledges the group to the device as a whole; the group is
 * dropped without a Release DC of its own.
 *
 * Return: 0 when the group is gone, negative when the caller must leave it
 * intact and let the device retry.
 */
int cxl_flush_rm_tag_group(struct cxl_dc_tag_group *group)
{
	int rc;

	/*
	 * Invalidate CPU caches for the region before releasing the capacity
	 * back to the device so it cannot reassign the range while stale
	 * cached data lingers.  On failure do not release: leave the tag
	 * group intact and let the device retry.
	 */
	rc = cxl_region_invalidate_memregion(group->cxlr_dax->cxlr);
	if (rc)
		return rc;
''', '''/**
 * cxl_flush_rm_tag_group() - tear a tag group down for a device release
 * @group: the group to release
 * @forced: the device has already taken the capacity back
 *
 * The caller answers the device for the group as a whole; the group is
 * dropped without a Release DC of its own.  A cooperative release also
 * fails when the region's cached lines cannot be invalidated, and the
 * device may retry it; a forced one cannot wait for that and only reports
 * it.
 *
 * Return: 0 when the group is gone, negative when the DAX layer kept it
 * (-EBUSY while a member is claimed) or, unforced, the invalidation failed.
 */
int cxl_flush_rm_tag_group(struct cxl_dc_tag_group *group, bool forced)
{
	int rc;

	/*
	 * Invalidate CPU caches for the region before releasing the capacity
	 * back to the device so it cannot reassign the range while stale
	 * cached data lingers.
	 */
	rc = cxl_region_invalidate_memregion(group->cxlr_dax->cxlr);
	if (rc) {
		if (!forced)
			return rc;
		dev_err(&group->cxlr_dax->dev,
			"Tag %pUb: cache invalidation failed (%d); the device took the capacity back regardless\\n",
			&group->uuid, rc);
	}
''')
open(p, 'w').write(s)

# ----------------------------------------------------------------- dax/cxl.c
p = 'drivers/dax/cxl.c'
s = open(p).read()
s = rep(s, '''	case DCD_RELEASE_CAPACITY:
		return cxl_dax_group_rm(dax_region, group);
	case DCD_FORCED_CAPACITY_RELEASE:
	default:
''', '''	case DCD_RELEASE_CAPACITY:
		return cxl_dax_group_rm(dax_region, group);
	default:
''')
open(p, 'w').write(s)

# ----------------------------------------------------------------- cxl-driver.rst
p = 'Documentation/driver-api/cxl/linux/cxl-driver.rst'
s = open(p).read()
s = rep(s, '''A Forced Capacity Release event means the device has already taken the
capacity back, and the host can neither agree to it nor refuse it.  It
is handled like a release: capacity that is not in use is given up and
acknowledged.  The host panics if the capacity is in use.

A forced release can also go unreported, when the Dynamic Capacity Event
Log overflows.  After an overflow the host reads the device's extent
list again (Section 9.13.3) and treats an extent it holds that is no
longer listed as forcibly released.
''', '''A Forced Capacity Release event means the device has already taken the
capacity back, and the host can neither agree to it nor refuse it.  The
records only tell the host that its view of the device is stale, so the
host does not act on them: it reads the device's extent list (Section
9.13.3), and every extent it holds that the device no longer lists is
gone.  The group of such an extent is removed from the host without a
response; the members of that group the device still lists are returned
with a Release Dynamic Capacity command, since a release of any member
releases the group.  The region's cached lines are invalidated as for
any release, but a failure there cannot keep capacity the device no
longer offers.  The DAX layer refuses to give up only capacity in use;
a group that cannot be removed panics the host.

A forced release can also go unreported, when the Dynamic Capacity Event
Log overflows.  After an overflow the host drops a chain the lost
records may have belonged to, then reads the extent list and proceeds
as above.
''')
open(p, 'w').write(s)
print("p16b ok")

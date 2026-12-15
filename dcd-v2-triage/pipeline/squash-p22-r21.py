# r21: DAX release commit (position 22), replacing squash-p16b.py and the
# mbox.c part of squash-p16-resync.py.  mbox.c and extent.c come in as HEAD
# has them (the fetched commit's hunks target cxl_flush_rm_tag_group() and
# cxl_queue_group_release(), gone since r21's position 10), so everything the
# commit adds to mbox.c is added here, in the r21 shape:
# - cxl_rm_pending() asks the dax layer for each group first (sweep D3), then
#   invalidates once per region (#15), then removes the groups;
# - a Forced Capacity Release chain and a log-overflow resync read the extent
#   list, give up every group with a member the device no longer lists and
#   return the members it still lists; capacity in use panics (DAX #3, #5).
# Sweep D8: dax_region_rm_resource() has no caller and is not added.
def rep(s, old, new, count=1):
    assert s.count(old) == count, (s.count(old), old[:70])
    return s.replace(old, new)

def replace_func(s, header, new):
    i = s.find(header)
    assert i >= 0 and s.count(header) == 1, header
    j = s.find('\n}\n', i)
    assert j > i
    return s[:i] + new + s[j + 3:]

# ----------------------------------------------------------------- mbox.c
p = 'drivers/cxl/core/mbox.c'
s = open(p).read()
assert 'cxl_flush_rm_tag_group' not in s and 'cxl_queue_group_release' not in s

s = rep(s, '''/*
 * Upper bound on the entries a Release DC for @pending carries: every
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
 * Upper bound on the entries a Release DC for @pending carries: every
''')

s = rep(s, '''/*
 * Process a staged Release chain.
 *
 * A tag group is one logical allocation: naming any extent of a group
''', '''static void __cxl_dc_resync(struct cxl_memdev_state *mds);

/*
 * Process a staged Release chain.
 *
 * A tag group is one logical allocation: naming any extent of a group
''')
s = rep(s, ''' * The groups the chain names are resolved before any is torn down, so a
 * region's cached lines are invalidated once for all of its groups here.
''', ''' * The groups the chain names are resolved before any is torn down: the dax
 * layer is asked to let each go, then a region's cached lines are
 * invalidated once for all of its groups here.
''')
s = rep(s, '''	invalidate_group_regions(dev, groups, ngroups);
''', '''	/* Capacity in use cannot be released; wait for device to retry */
	for (i = 0; i < ngroups; i++) {
		rc = cxlr_notify_extent(groups[i], DCD_RELEASE_CAPACITY);
		if (!rc)
			continue;
		dev_dbg(dev, "DC release of tag %pUb deferred: %d\\n",
			&groups[i]->uuid, rc);
		groups[i] = NULL;
	}

	invalidate_group_regions(dev, groups, ngroups);
''')

# handle_dcd_chain_event(): a forced chain is a resync, also when dropped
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
s = rep(s, '''		dev_warn_ratelimited(dev, "DC %s record inside an open %s chain; dropping the chain\\n",
				     cxl_dcd_evt_type_str(event->event_type),
				     cxl_dcd_evt_type_str(chain->event_type));
		cxl_dc_chain_abort(mds);
		chain->event_type = event->event_type;
	}
''', '''		dev_warn_ratelimited(dev, "DC %s record inside an open %s chain; dropping the chain\\n",
				     cxl_dcd_evt_type_str(event->event_type),
				     cxl_dcd_evt_type_str(chain->event_type));
		cxl_dc_chain_abort(mds);
		/* The device has taken the capacity a forced chain named */
		if (chain->event_type == DCD_FORCED_CAPACITY_RELEASE)
			__cxl_dc_resync(mds);
		chain->event_type = event->event_type;
	}
''')
s = rep(s, '''	if (chain->discard) {
		cxl_dc_chain_abort(mds);
		return -ENOMEM;
	}
''', '''	if (chain->discard) {
		cxl_dc_chain_abort(mds);
		/* The device has taken the capacity a forced chain named */
		if (event->event_type == DCD_FORCED_CAPACITY_RELEASE)
			__cxl_dc_resync(mds);
		return -ENOMEM;
	}
''')

# cxl_handle_dcd_event_records(): a forced record is chained like the others
s = rep(s, '''	case DCD_ADD_CAPACITY:
	case DCD_RELEASE_CAPACITY:
		rc = handle_dcd_chain_event(mds, event);
		break;
	case DCD_FORCED_CAPACITY_RELEASE:
		panic("%s: DC capacity forcibly released\\n", dev_name(dev));
	case DCD_REGION_CONFIGURATION_UPDATED:
''', '''	case DCD_ADD_CAPACITY:
	case DCD_RELEASE_CAPACITY:
	case DCD_FORCED_CAPACITY_RELEASE:
		rc = handle_dcd_chain_event(mds, event);
		break;
	case DCD_REGION_CONFIGURATION_UPDATED:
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

		/* Stage first: the removal frees @group */
		uuid_copy(&tag, &group->uuid);
		cnt = stage_listed_members(group, &listed, &acks);
		/* The dax layer refuses only capacity in use, which is gone */
		if (cxlr_notify_extent(group, DCD_RELEASE_CAPACITY))
			panic("%s: DC capacity forcibly released\\n",
			      dev_name(dev));
		rc = cxl_region_invalidate_memregion(group->cxlr_dax->cxlr);
		if (rc)
			dev_err(dev,
				"Tag %pUb: cache invalidation failed (%d); the device took the capacity back regardless\\n",
				&tag, rc);
		cxl_rm_tag_group(group);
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
open(p, 'w').write(s)

# ----------------------------------------------------------------- dax/bus.c, dax-private.h (D8)
p = 'drivers/dax/bus.c'
s = open(p).read()
s = rep(s, '''int dax_region_rm_resource(struct dax_region *dax_region,
			   struct device *dev)
{
	guard(rwsem_write)(&dax_region_rwsem);
	return __dax_region_rm_resource(dax_region, dev);
}
EXPORT_SYMBOL_GPL(dax_region_rm_resource);

''', '')
open(p, 'w').write(s)

p = 'drivers/dax/dax-private.h'
s = open(p).read()
assert 'dax_region_rm_resource' not in s, "dax-private.h was not taken from HEAD"
s = rep(s, '''/*
 * Similar to run_dax(), dax_region_add_resources() is exported but is not
 * intended to be a generic operation outside the dax subsystem.  It is only
 * generic between the dax layer and the dax drivers.
 */
int dax_region_add_resources(struct dax_region *dax_region,
			     const struct dax_resource_spec *specs,
			     unsigned int n, const uuid_t *tag);
''', '''/*
 * Similar to run_dax(), dax_region_{add,rm}_resources() are exported but are
 * not intended to be generic operations outside the dax subsystem.  They are
 * only generic between the dax layer and the dax drivers.
 */
int dax_region_add_resources(struct dax_region *dax_region,
			     const struct dax_resource_spec *specs,
			     unsigned int n, const uuid_t *tag);
int dax_region_rm_resources(struct dax_region *dax_region,
			    struct device * const *devs, unsigned int n);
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
releases the group.  The DAX layer refuses to give up only capacity in
use; a group that cannot be removed panics the host.  The region's
cached lines are invalidated as for any release, but a failure there
cannot keep capacity the device no longer offers.

A forced release can also go unreported, when the Dynamic Capacity Event
Log overflows.  After an overflow the host drops a chain the lost
records may have belonged to, then reads the extent list and proceeds
as above.  If the list cannot be read (ten attempts are made while it
keeps changing under the reader) the failure is logged and nothing is
released; the next overflow or forced release reads it again.
''')
open(p, 'w').write(s)
print("p22 r21 ok")

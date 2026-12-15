#!/usr/bin/env python3
# P20: a failed tagged claim must also drop the mapping devices registered for
# the ranges it rolls back, as dev_dax_shrink() does (Sashiko sweep).
p='drivers/dax/bus.c'; s=open(p).read()
old="""rollback:
	/*
	 * Partial failure: trim every range we added in this attempt.
	 * trim_dev_dax_range pops the most-recently-appended range from
	 * dev_dax->ranges[] and decrements its dax_resource->use_cnt, so
	 * looping until we have undone @i additions restores both
	 * dev_dax->ranges[] and the matched dax_resources' use_cnt.
	 */
	while (i-- > 0)
		trim_dev_dax_range(dev_dax);
out:
"""
new="""rollback:
	/*
	 * Partial failure: trim every range we added in this attempt.
	 * trim_dev_dax_range pops the most-recently-appended range from
	 * dev_dax->ranges[] and decrements its dax_resource->use_cnt, so
	 * looping until we have undone @i additions restores both
	 * dev_dax->ranges[] and the matched dax_resources' use_cnt.  The
	 * device is registered, so each range also got a mapping device
	 * that must go first, as in dev_dax_shrink().
	 */
	while (i-- > 0) {
		struct dax_mapping *mapping =
			dev_dax->ranges[dev_dax->nr_range - 1].mapping;

		if (mapping)
			devm_release_action(dax_region->dev,
					    unregister_dax_mapping,
					    &mapping->dev);
		trim_dev_dax_range(dev_dax);
	}
out:
"""
assert s.count(old)==1, s.count(old); open(p,'w').write(s.replace(old,new))

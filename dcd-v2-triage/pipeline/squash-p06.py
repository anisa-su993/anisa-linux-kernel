p='drivers/cxl/core/extent.c'
s=open(p).read()
old=s[s.index('/*\n * Stage 2: classify @ext_range'):s.index('/*\n * Stage 3: allocate and populate')]
new='''/* Classify @ext_range against the extents @group holds */
static enum cxl_extent_class
tag_group_classify_extent(struct cxl_dc_tag_group *group,
			  const struct range *ext_range)
{
	struct cxl_dc_extent *entry;
	unsigned long i;

	xa_for_each(&group->dc_extents, i, entry) {
		if (range_contains(&entry->dpa_range, ext_range))
			return CXL_EXT_DUPLICATE;
		if (range_overlaps(&entry->dpa_range, ext_range))
			return CXL_EXT_OVERLAP;
	}
	return CXL_EXT_NEW;
}

/*
 * Classify @ext_range against everything the host holds on this cxlr_dax:
 * the group under construction, the chain's earlier groups awaiting the Add
 * response, and the online groups.  The device refuses a response naming a
 * range it already added (CXL r4.0 8.2.10.9.9.3).
 */
static enum cxl_extent_class
cxlr_dax_classify_extent(struct cxl_memdev_state *mds,
			 struct cxl_dax_region *cxlr_dax,
			 const struct range *ext_range)
{
	struct cxl_dc_event_chain *chain = &mds->dc_chain;
	enum cxl_extent_class class;
	struct cxl_dc_tag_group *group;

	if (chain->group) {
		class = tag_group_classify_extent(chain->group, ext_range);
		if (class != CXL_EXT_NEW)
			return class;
	}

	list_for_each_entry(group, &chain->tag_groups, pending_online) {
		if (group->cxlr_dax != cxlr_dax)
			continue;
		class = tag_group_classify_extent(group, ext_range);
		if (class != CXL_EXT_NEW)
			return class;
	}

	guard(mutex)(&cxl_dc_group_lock);
	list_for_each_entry(group, &cxl_dc_groups, node) {
		if (group->cxlr_dax != cxlr_dax)
			continue;
		class = tag_group_classify_extent(group, ext_range);
		if (class != CXL_EXT_NEW)
			return class;
	}
	return CXL_EXT_NEW;
}

'''
s=s.replace(old,new)
old2='''	switch (cxlr_dax_classify_extent(cxlr_dax, &ext_range)) {'''
assert s.count(old2)==1
s=s.replace(old2,'''	switch (cxlr_dax_classify_extent(mds, cxlr_dax, &ext_range)) {''')
open(p,'w').write(s)

p='drivers/cxl/core/extent.c'
s=open(p).read()
old=''' * range it already added (CXL r4.0 8.2.10.9.9.3).
 */
static enum cxl_extent_class
cxlr_dax_classify_extent(struct cxl_memdev_state *mds,
			 struct cxl_dax_region *cxlr_dax,
			 const struct range *ext_range)
{
	struct cxl_dc_event_chain *chain = &mds->dc_chain;
	enum cxl_extent_class class;
	struct cxl_dc_tag_group *group;

	if (chain->group) {'''
assert s.count(old)==1
s=s.replace(old,''' * range it already added (CXL r4.0 8.2.10.9.9.3).
 */
static enum cxl_extent_class
cxlr_dax_classify_extent(struct cxl_memdev_state *mds,
			 struct cxl_dax_region *cxlr_dax,
			 const struct range *ext_range)
{
	struct cxl_dc_event_chain *chain = &mds->dc_chain;
	enum cxl_extent_class class;
	struct cxl_dc_tag_group *group;

	lockdep_assert_held(&chain->lock);

	if (chain->group) {''')
open(p,'w').write(s)

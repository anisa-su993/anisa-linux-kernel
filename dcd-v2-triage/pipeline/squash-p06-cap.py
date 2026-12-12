# r18 (Sashiko sweep #9): the dax-side seq_num is a u16 and group_cnt an int narrowed
# at the cxl_add_extent() call; refuse a group too long to number instead of wrapping.
p = "drivers/cxl/core/mbox.c"
s = open(p).read()
old = """	lockdep_assert_held(&cxl_rwsem.region);
	lockdep_assert_held(&cxl_rwsem.dpa);

	/* Each extent gets a dense dax-side seq_num, 0..n-1 */
	list_for_each_entry(pos, group, list) {
		rc = cxl_add_extent(mds, &pos->extent, group_cnt);
"""
new = """	lockdep_assert_held(&cxl_rwsem.region);
	lockdep_assert_held(&cxl_rwsem.dpa);

	/* seq_num is a u16: a longer group cannot be numbered */
	if (list_count_nodes(group) > U16_MAX + 1) {
		dev_err(dev, "Tag %pUb: more than %d extents; dropping group\\n",
			tag, U16_MAX + 1);
		rc = -E2BIG;
		goto err_discard;
	}

	/* Each extent gets a dense dax-side seq_num, 0..n-1 */
	list_for_each_entry(pos, group, list) {
		rc = cxl_add_extent(mds, &pos->extent, group_cnt);
"""
assert s.count(old) == 1, s.count(old)
open(p, "w").write(s.replace(old, new))

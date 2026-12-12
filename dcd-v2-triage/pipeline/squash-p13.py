# P13: (13a) the lost records may be the rest of an open chain: drop it
# before the extent list is read.
p = 'drivers/cxl/core/mbox.c'
s = open(p).read()
old = '''	guard(device)(&mds->cxlds.cxlmd->dev);
	guard(mutex)(&mds->dc_chain.lock);
	guard(rwsem_read)(&cxl_rwsem.region);

	do {
		drop_extent_group(&listed);
		rc = cxl_read_extent_list(mds, &all, &listed, &unused);
'''
new = '''	guard(device)(&mds->cxlds.cxlmd->dev);
	guard(mutex)(&mds->dc_chain.lock);

	/* The lost records may be the rest of an open chain: drop it too */
	if (!list_empty(&mds->dc_chain.pending_extents) ||
	    mds->dc_chain.discard)
		cxl_dc_chain_abort(mds);

	guard(rwsem_read)(&cxl_rwsem.region);

	do {
		drop_extent_group(&listed);
		rc = cxl_read_extent_list(mds, &all, &listed, &unused);
'''
assert s.count(old) == 1
s = s.replace(old, new)
open(p, 'w').write(s)
print("p13 ok")

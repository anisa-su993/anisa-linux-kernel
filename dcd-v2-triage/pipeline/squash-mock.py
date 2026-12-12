p='tools/testing/cxl/test/mem.c'
s=open(p).read()
old='''static int dc_accept_extent(struct device *dev, u64 start, u64 length)
{
	struct cxl_mockmem_data *mdata = dev_get_drvdata(dev);
	struct cxl_extent_data *ext;

	lockdep_assert_held(&mdata->ext_lock);

	dev_dbg(dev, "Host accepting extent %#llx\\n", start);
	/* Only an offered extent may be accepted (CXL r4.0 8.2.10.9.9.3) */
	ext = xa_load(&mdata->dc_sent_extents, start);
	if (!ext || ext->length != length) {
		dev_err(dev, "Extent %#llx-%#llx not found\\n",
			start, start + length);
		return -ENOMEM;
	}
	mdata->dc_ext_generation++;
'''
new='''static int dc_accept_extent(struct device *dev, u64 start, u64 length)
{
	struct cxl_mockmem_data *mdata = dev_get_drvdata(dev);
	struct cxl_extent_data *ext, *acc;
	unsigned long index;

	lockdep_assert_held(&mdata->ext_lock);

	dev_dbg(dev, "Host accepting extent %#llx\\n", start);
	/* Only an offered extent may be accepted (CXL r4.0 8.2.10.9.9.3) */
	ext = xa_load(&mdata->dc_sent_extents, start);
	if (!ext || ext->length != length) {
		dev_err(dev, "Extent %#llx-%#llx not found\\n",
			start, start + length);
		return -ENOMEM;
	}
	/* Invalid Physical Address: a range already added (CXL r4.0 8.2.10.9.9.3) */
	xa_for_each(&mdata->dc_accepted_exts, index, acc) {
		if (start < acc->dpa_start + acc->length &&
		    acc->dpa_start < start + length) {
			dev_err(dev, "Extent %#llx-%#llx overlaps accepted extent %#llx-%#llx\\n",
				start, start + length, acc->dpa_start,
				acc->dpa_start + acc->length);
			return -EINVAL;
		}
	}
	mdata->dc_ext_generation++;
'''
assert s.count(old)==1, "dc_accept_extent text differs"
s=s.replace(old,new)
open(p,'w').write(s)

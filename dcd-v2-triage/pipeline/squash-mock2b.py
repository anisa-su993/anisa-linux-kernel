# mock2 (after squash-mock.py): (21) plain allocations freed when an extent
# leaves the mock (D26/D30), extent list bounded by the output payload (D34), Release DC failing
# as Invalid Physical Address (D39), accepted list updated only after a
# successful insert; a forced delete also removes the extent from the
# accepted list (item 17's test).
p = 'tools/testing/cxl/test/mem.c'
s = open(p).read()
def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:70])
    s = s.replace(old, new)

# --- D26/D30: kzalloc/kfree instead of devres -------------------------------
rep('''static int __devm_add_extent(struct device *dev, struct xarray *array,
			     u64 start, u64 length, const char *tag,
			     u16 shared_extn_seq, bool shared)
{
	struct cxl_extent_data *extent;
	int rc;

	extent = devm_kzalloc(dev, sizeof(*extent), GFP_KERNEL);
	if (!extent)
		return -ENOMEM;
''', '''static int __add_extent(struct device *dev, struct xarray *array,
			u64 start, u64 length, const char *tag,
			u16 shared_extn_seq, bool shared)
{
	struct cxl_extent_data *extent;
	int rc;

	extent = kzalloc_obj(*extent);
	if (!extent)
		return -ENOMEM;
''')
rep('''	rc = parse_tag(tag, &extent->uuid);
	if (rc) {
		dev_err(dev, "Failed to parse tag '%s'\\n", tag);
		devm_kfree(dev, extent);
		return rc;
	}
	extent->shared_extn_seq = shared_extn_seq;
	extent->shared = shared;

	if (xa_insert(array, start, extent, GFP_KERNEL)) {
		devm_kfree(dev, extent);
''', '''	rc = parse_tag(tag, &extent->uuid);
	if (rc) {
		dev_err(dev, "Failed to parse tag '%s'\\n", tag);
		kfree(extent);
		return rc;
	}
	extent->shared_extn_seq = shared_extn_seq;
	extent->shared = shared;

	if (xa_insert(array, start, extent, GFP_KERNEL)) {
		kfree(extent);
''')
rep('''static int devm_add_fm_extent(struct device *dev, u64 start, u64 length,
			      const char *tag, u16 shared_extn_seq, bool shared)
{
	struct cxl_mockmem_data *mdata = dev_get_drvdata(dev);

	guard(mutex)(&mdata->ext_lock);
	return __devm_add_extent(dev, &mdata->dc_fm_extents, start, length,
				 tag, shared_extn_seq, shared);
}
''', '''static int add_fm_extent(struct device *dev, u64 start, u64 length,
			 const char *tag, u16 shared_extn_seq, bool shared)
{
	struct cxl_mockmem_data *mdata = dev_get_drvdata(dev);

	guard(mutex)(&mdata->ext_lock);
	return __add_extent(dev, &mdata->dc_fm_extents, start, length, tag,
			    shared_extn_seq, shared);
}
''')
rep('''static int devm_add_sent_extent(struct device *dev, u64 start, u64 length,
				const char *tag, u16 shared_extn_seq, bool shared)
{
	struct cxl_mockmem_data *mdata = dev_get_drvdata(dev);

	lockdep_assert_held(&mdata->ext_lock);
	return __devm_add_extent(dev, &mdata->dc_sent_extents, start, length,
				 tag, shared_extn_seq, shared);
}
''', '''static int add_sent_extent(struct device *dev, u64 start, u64 length,
			   const char *tag, u16 shared_extn_seq, bool shared)
{
	struct cxl_mockmem_data *mdata = dev_get_drvdata(dev);

	lockdep_assert_held(&mdata->ext_lock);
	return __add_extent(dev, &mdata->dc_sent_extents, start, length, tag,
			    shared_extn_seq, shared);
}
''')
rep('''		rc = devm_add_sent_extent(dev, ext_dpa, ext_len,
					  pre_ext_info[i].tag, 0, false);
''', '''		rc = add_sent_extent(dev, ext_dpa, ext_len, pre_ext_info[i].tag,
				     0, false);
''')
rep('''	rc = devm_add_fm_extent(dev, start, length, uuid_str, shared_extn_seq,
				shared);
''', '''	rc = add_fm_extent(dev, start, length, uuid_str, shared_extn_seq,
			   shared);
''')
rep('''	if (xa_insert(&mdata->dc_sent_extents, ext->dpa_start, ext, GFP_KERNEL)) {
		dev_err(dev, "Failed to mark extent %#llx sent\\n", ext->dpa_start);
		devm_kfree(dev, ext);
	}
''', '''	if (xa_insert(&mdata->dc_sent_extents, ext->dpa_start, ext, GFP_KERNEL)) {
		dev_err(dev, "Failed to mark extent %#llx sent\\n", ext->dpa_start);
		kfree(ext);
	}
''')
rep('''		dev_dbg(dev, "Host rejected extent %#llx\\n", ext->dpa_start);
		xa_erase(&mdata->dc_sent_extents, ext->dpa_start);
''', '''		dev_dbg(dev, "Host rejected extent %#llx\\n", ext->dpa_start);
		kfree(xa_erase(&mdata->dc_sent_extents, ext->dpa_start));
''')
rep('''		if (start < extent_end && ext->dpa_start < end)
			xa_erase(&mdata->dc_fm_extents, ext->dpa_start);
	}

	/*
	 * If the extent was accepted let it be for the host to drop
	 * later.
	 */
}
''', '''		if (start < extent_end && ext->dpa_start < end)
			kfree(xa_erase(&mdata->dc_fm_extents, ext->dpa_start));
	}

	/*
	 * If the extent was accepted let it be for the host to drop
	 * later.
	 */
}

/* A forced release takes the capacity back whether the host holds it or not */
static void dc_drop_accepted(struct device *dev, u64 start, u64 length)
{
	struct cxl_mockmem_data *mdata = dev_get_drvdata(dev);
	struct cxl_extent_data *ext;
	unsigned long index;

	guard(mutex)(&mdata->ext_lock);
	xa_for_each(&mdata->dc_accepted_exts, index, ext) {
		if (start >= ext->dpa_start + ext->length ||
		    ext->dpa_start >= start + length)
			continue;
		dev_dbg(dev, "Forcing release of accepted extent %#llx\\n",
			ext->dpa_start);
		kfree(xa_erase(&mdata->dc_accepted_exts, ext->dpa_start));
		mdata->dc_ext_generation++;
	}
}
''')
rep('''	scoped_guard(mutex, &mdata->ext_lock) {
		if (!xa_erase(&mdata->dc_accepted_exts, start))
			return -ENOENT;
		mdata->dc_ext_generation++;
	}
''', '''	scoped_guard(mutex, &mdata->ext_lock) {
		struct cxl_extent_data *ext;

		ext = xa_erase(&mdata->dc_accepted_exts, start);
		if (!ext)
			return -ENOENT;
		kfree(ext);
		mdata->dc_ext_generation++;
	}
''')
rep('''static void release_dc_ext(void *md)
{
	struct cxl_mockmem_data *mdata = md;

	xa_destroy(&mdata->dc_fm_extents);
	xa_destroy(&mdata->dc_sent_extents);
	xa_destroy(&mdata->dc_accepted_exts);
}
''', '''static void free_extents(struct xarray *array)
{
	struct cxl_extent_data *ext;
	unsigned long index;

	xa_for_each(array, index, ext)
		kfree(ext);
	xa_destroy(array);
}

static void release_dc_ext(void *md)
{
	struct cxl_mockmem_data *mdata = md;

	free_extents(&mdata->dc_fm_extents);
	free_extents(&mdata->dc_sent_extents);
	free_extents(&mdata->dc_accepted_exts);
}
''')
# --- accepted list updated only once the insert succeeded -----------------
rep('''	struct cxl_extent_data *ext, *acc;
	unsigned long index;

	lockdep_assert_held(&mdata->ext_lock);

	dev_dbg(dev, "Host accepting extent %#llx\\n", start);
''', '''	struct cxl_extent_data *ext, *acc;
	unsigned long index;
	int rc;

	lockdep_assert_held(&mdata->ext_lock);

	dev_dbg(dev, "Host accepting extent %#llx\\n", start);
''')
rep('''	mdata->dc_ext_generation++;
	xa_erase(&mdata->dc_sent_extents, start);
	return xa_insert(&mdata->dc_accepted_exts, start, ext, GFP_KERNEL);
}
''', '''	rc = xa_insert(&mdata->dc_accepted_exts, start, ext, GFP_KERNEL);
	if (rc)
		return rc;
	xa_erase(&mdata->dc_sent_extents, start);
	mdata->dc_ext_generation++;
	return 0;
}
''')
# --- D39 + D34: Release DC fails as a whole on an extent the host does not hold
rep('''static int release_accepted_extent(struct device *dev, u64 start, u64 length)
{
	struct cxl_mockmem_data *mdata = dev_get_drvdata(dev);
	struct cxl_extent_data *ext;

	guard(mutex)(&mdata->ext_lock);
	ext = xa_load(&mdata->dc_accepted_exts, start);
	if (!ext || ext->length != length) {
		dev_err(dev, "Extent %#llx not in accepted state\\n", start);
		return -EINVAL;
	}
	xa_erase(&mdata->dc_accepted_exts, start);
	mdata->dc_ext_generation++;

	return 0;
}

static int mock_dc_release(struct device *dev,
			   struct cxl_mbox_cmd *cmd)
{
	struct cxl_mbox_dc_response *req = cmd->payload_in;
	u32 list_size = le32_to_cpu(req->extent_list_size);

	for (int i = 0; i < list_size; i++) {
		u64 start = le64_to_cpu(req->extent_list[i].dpa_start);
		u64 length = le64_to_cpu(req->extent_list[i].length);

		dev_dbg(dev, "Extent %#llx released by host\\n", start);
		release_accepted_extent(dev, start, length);
	}

	return 0;
}
''', '''static int mock_dc_release(struct device *dev,
			   struct cxl_mbox_cmd *cmd)
{
	struct cxl_mbox_dc_response *req = cmd->payload_in;
	u32 list_size = le32_to_cpu(req->extent_list_size);
	struct cxl_mockmem_data *mdata = dev_get_drvdata(dev);

	guard(mutex)(&mdata->ext_lock);
	/* Invalid Physical Address fails the command as a whole: check first */
	for (int i = 0; i < list_size; i++) {
		u64 start = le64_to_cpu(req->extent_list[i].dpa_start);
		u64 length = le64_to_cpu(req->extent_list[i].length);
		struct cxl_extent_data *ext;

		ext = xa_load(&mdata->dc_accepted_exts, start);
		if (!ext || ext->length != length) {
			dev_err(dev, "Extent %#llx not in accepted state\\n",
				start);
			return -EINVAL;
		}
	}
	for (int i = 0; i < list_size; i++) {
		u64 start = le64_to_cpu(req->extent_list[i].dpa_start);

		dev_dbg(dev, "Extent %#llx released by host\\n", start);
		kfree(xa_erase(&mdata->dc_accepted_exts, start));
	}
	if (list_size)
		mdata->dc_ext_generation++;

	return 0;
}
''')
# --- D34: the extent list is bounded by the output payload ---------------
rep('''	ext_count = le32_to_cpu(get->extent_cnt);
	start_idx = le32_to_cpu(get->start_extent_index);

	memset(resp, 0, sizeof(*resp));
''', '''	if (cmd->size_out < sizeof(*resp))
		return -EINVAL;

	ext_count = le32_to_cpu(get->extent_cnt);
	start_idx = le32_to_cpu(get->start_extent_index);
	/* No more than the output payload holds */
	ext_count = min_t(u32, ext_count,
			  (cmd->size_out - sizeof(*resp)) / sizeof(resp->extent[0]));

	memset(resp, 0, sizeof(*resp));
''')
rep('''	resp->generation_num = cpu_to_le32(mdata->dc_ext_generation);

	dev_dbg(dev, "Returning %d extents of %d total\\n",
''', '''	resp->generation_num = cpu_to_le32(mdata->dc_ext_generation);
	cmd->size_out = struct_size(resp, extent, total_ret);

	dev_dbg(dev, "Returning %d extents of %d total\\n",
''')
# --- forced delete removes the extent from the accepted list ------------
rep('''	dc_delete_extent(dev, start, length);

	if (type == DCD_FORCED_CAPACITY_RELEASE)
		dev_dbg(dev, "Forcing delete of extent %#llx len:%#llx\\n",
			start, length);
''', '''	dc_delete_extent(dev, start, length);

	if (type == DCD_FORCED_CAPACITY_RELEASE) {
		dev_dbg(dev, "Forcing delete of extent %#llx len:%#llx\\n",
			start, length);
		dc_drop_accepted(dev, start, length);
	}
''')
assert 'devm_add_fm_extent' not in s and 'devm_add_sent_extent' not in s
assert '__devm_add_extent' not in s and 'release_accepted_extent' not in s
open(p, 'w').write(s)
print("mock2b ok")

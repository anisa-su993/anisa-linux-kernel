# r20: mock commit (position 20).  CXL #39: the inject comment matches the
# parser; D35: the offer-order check is made within a tag, as the host answers a
# chain one tag group at a time; D37: a More-chained response clears the offered
# extents only at its last part.
def edit(p, old, new):
    s = open(p).read()
    assert s.count(old) == 1, (p, s.count(old), old[:60])
    open(p, "w").write(s.replace(old, new))

p = "tools/testing/cxl/test/mem.c"
edit(p, """/*
 * Format <start>:<length>:<tag>:<more_flag>
 *
 * start and length must be a multiple of the configured partition block size.
 * Tag can be any string up to 16 bytes.
 *
 * Extents must be exclusive of other extents
 *
 * If the more flag is specified it is expected that an additional extent will
 * be specified without the more flag to complete the test transaction with the
 * host.
 */
""", """/*
 * Format <start>:<length>:<tag>:<more_flag>[:<shared_extn_seq>]
 *
 * start and length must be a multiple of the configured partition block size.
 * tag is "", "0" (both the null UUID) or a UUID string.
 *
 * Extents must be exclusive of other extents
 *
 * With the more flag set the add record is one of a chain; a further
 * record without the flag closes the chain.
 */
""")
edit(p, """static int mock_add_dc_response(struct device *dev,
				struct cxl_mbox_cmd *cmd)
{
	struct cxl_mbox_dc_response *req = cmd->payload_in;
	u32 list_size = le32_to_cpu(req->extent_list_size);
	struct cxl_mockmem_data *mdata = dev_get_drvdata(dev);
	u32 last_offer_seq = 0;
	bool first = true;

	guard(mutex)(&mdata->ext_lock);
	for (int i = 0; i < list_size; i++) {
		u64 start = le64_to_cpu(req->extent_list[i].dpa_start);
		u64 length = le64_to_cpu(req->extent_list[i].length);
		struct cxl_extent_data *ext;
		int rc;

		/*
		 * CXL r4.0 8.2.10.9.9.3: the host must list extents in the
		 * order the device offered them (Add Capacity events); reject
		 * an out-of-order response as Invalid Input.
		 */
		ext = xa_load(&mdata->dc_sent_extents, start);
		if (!ext)
			ext = xa_load(&mdata->dc_accepted_exts, start);
		if (ext) {
			if (!first && ext->offer_seq < last_offer_seq) {
				dev_err(dev, "Add-DC-Response out of order at extent %#llx\\n",
					start);
				return -EINVAL;
			}
			last_offer_seq = ext->offer_seq;
			first = false;
		}

		rc = dc_accept_extent(dev, start, length);
		if (rc)
			return rc;
	}

	dc_clear_sent(dev);
	return 0;
}
""", """/*
 * Offered or accepted extent named by entry @i of a response, if any.  The
 * entries before the one being checked have been accepted already.
 */
static struct cxl_extent_data *dc_response_extent(struct cxl_mockmem_data *mdata,
						  struct cxl_mbox_dc_response *req,
						  int i)
{
	u64 start = le64_to_cpu(req->extent_list[i].dpa_start);
	struct cxl_extent_data *ext;

	ext = xa_load(&mdata->dc_accepted_exts, start);
	if (!ext)
		ext = xa_load(&mdata->dc_sent_extents, start);
	return ext;
}

/*
 * CXL r4.0 8.2.10.9.9.3: the host lists extents in the order the device
 * offered them (Add Capacity events).  The host answers a chain one tag
 * group at a time, so the order is checked among the entries of one tag.
 */
static bool dc_response_out_of_order(struct cxl_mockmem_data *mdata,
				     struct cxl_mbox_dc_response *req, int i,
				     struct cxl_extent_data *ext)
{
	while (i-- > 0) {
		struct cxl_extent_data *prev = dc_response_extent(mdata, req, i);

		if (prev && uuid_equal(&prev->uuid, &ext->uuid))
			return prev->offer_seq > ext->offer_seq;
	}
	return false;
}

static int mock_add_dc_response(struct device *dev,
				struct cxl_mbox_cmd *cmd)
{
	struct cxl_mbox_dc_response *req = cmd->payload_in;
	u32 list_size = le32_to_cpu(req->extent_list_size);
	struct cxl_mockmem_data *mdata = dev_get_drvdata(dev);

	guard(mutex)(&mdata->ext_lock);
	for (int i = 0; i < list_size; i++) {
		u64 start = le64_to_cpu(req->extent_list[i].dpa_start);
		u64 length = le64_to_cpu(req->extent_list[i].length);
		struct cxl_extent_data *ext;
		int rc;

		/* An out-of-order response is refused as Invalid Input */
		ext = dc_response_extent(mdata, req, i);
		if (ext && dc_response_out_of_order(mdata, req, i, ext)) {
			dev_err(dev, "Add-DC-Response out of order at extent %#llx\\n",
				start);
			return -EINVAL;
		}

		rc = dc_accept_extent(dev, start, length);
		if (rc)
			return rc;
	}

	/* A More-chained response names the rest of the offer in its next part */
	if (!(req->flags & CXL_DCD_EVENT_MORE))
		dc_clear_sent(dev);
	return 0;
}
""")
print("applied")

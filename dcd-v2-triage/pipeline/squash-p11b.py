# P11 (A66, Alison Schofield; Anisa's decision 10 Dec): the Release DC for a
# chain is allocated before any group is torn down, and a command the device
# refuses is reported at error level.  cxl_send_dc_response() is split so
# the chain can hand in its buffer.
p = 'drivers/cxl/core/mbox.c'
s = open(p).read()

def replace_fn(s, start_marker, new):
    """Replace the function starting at start_marker up to its closing '\\n}\\n'."""
    assert s.count(start_marker) == 1, start_marker
    start = s.index(start_marker)
    end = s.index('\n}\n', start) + len('\n}\n')
    return s[:start] + new + s[end:]

def edit(s, old, new):
    assert s.count(old) == 1, old[:60]
    return s.replace(old, new)

# 1. Split cxl_send_dc_response(): sizing, sending from a given buffer, and
#    the allocating wrapper every other caller keeps using.
s = replace_fn(s, 'static int cxl_send_dc_response(struct cxl_memdev_state *mds, int opcode,',
'''/*
 * Size a response for @cnt extents: capped by the mailbox payload, and room
 * for at least one so that a buffer sized ahead of time can always chain.
 */
static size_t dc_response_size(struct cxl_mailbox *cxl_mbox, int cnt,
			       u32 *max_extents)
{
	size_t pl_size;

	cnt = max(cnt, 1);
	pl_size = struct_size_t(struct cxl_mbox_dc_response, extent_list, cnt);
	if (pl_size > cxl_mbox->payload_size) {
		cnt = (cxl_mbox->payload_size -
		       sizeof(struct cxl_mbox_dc_response)) /
		      sizeof(struct updated_extent_list);
		pl_size = struct_size_t(struct cxl_mbox_dc_response,
					extent_list, cnt);
	}
	*max_extents = cnt;
	return pl_size;
}

/* Send @extent_list as @opcode from @response, which holds @max_extents */
static int send_dc_response(struct cxl_mailbox *cxl_mbox, int opcode,
			    struct list_head *extent_list,
			    struct cxl_mbox_dc_response *response,
			    u32 max_extents)
{
	int cnt = list_count_nodes(extent_list);
	struct cxl_extent_list_node *pos;
	struct cxl_extent *extent;
	u32 pl_index = 0;
	int rc;

	/* An empty Release DC is invalid (CXL r4.0 Table 8-352): nothing to send */
	if (!cnt && opcode == CXL_MBOX_OP_RELEASE_DC)
		return 0;

	/* Set __counted_by to capacity before populating; reset per response. */
	response->extent_list_size = cpu_to_le32(max_extents);

	if (cnt == 0)
		return send_one_response(cxl_mbox, response, opcode, 0, 0);

	list_for_each_entry(pos, extent_list, list) {
		extent = &pos->extent;
		response->extent_list[pl_index].dpa_start = extent->start_dpa;
		response->extent_list[pl_index].length = extent->length;
		pl_index++;

		if (pl_index != max_extents)
			continue;

		rc = send_one_response(cxl_mbox, response, opcode, pl_index,
				       pl_index < cnt ? CXL_DCD_EVENT_MORE : 0);
		if (rc)
			return rc;
		cnt -= pl_index;
		if (cnt < max_extents)
			max_extents = cnt;
		pl_index = 0;
	}

	if (!pl_index)
		return 0;
	return send_one_response(cxl_mbox, response, opcode, pl_index, 0);
}

/* Allocate a response for @extent_list and send it */
static int cxl_send_dc_response(struct cxl_memdev_state *mds, int opcode,
				struct list_head *extent_list)
{
	struct cxl_mailbox *cxl_mbox = &mds->cxlds.cxl_mbox;
	int cnt = list_count_nodes(extent_list);
	u32 max_extents;
	size_t pl_size;
	int rc;

	/* An empty Release DC is invalid (CXL r4.0 Table 8-352): nothing to send */
	if (!cnt && opcode == CXL_MBOX_OP_RELEASE_DC)
		return 0;

	pl_size = dc_response_size(cxl_mbox, cnt, &max_extents);
	struct cxl_mbox_dc_response *response __free(kfree) =
						kzalloc(pl_size, GFP_KERNEL);
	if (!response) {
		struct cxl_mbox_dc_response empty = { };

		/* An empty Release DC is invalid (CXL r4.0 Table 8-352) */
		if (opcode == CXL_MBOX_OP_RELEASE_DC)
			return -ENOMEM;
		/* Refuse all extents rather than stall the device. */
		rc = send_one_response(cxl_mbox, &empty, opcode, 0, 0);
		return rc ?: -ENOMEM;
	}

	return send_dc_response(cxl_mbox, opcode, extent_list, response,
				max_extents);
}
''')

# 2. cxl_rm_pending(): size and allocate the response before the first
#    teardown; report a refused command.
s = edit(s, '''/*
 * Process a staged Release chain.
''',
'''/*
 * Upper bound on the entries a Release DC for @pending carries: every
 * untracked extent, and every member of each group an extent names.  A
 * group named twice counts twice; the mailbox payload caps the size.
 */
static int count_release_acks(struct cxl_memdev_state *mds,
			      struct list_head *pending)
{
	struct cxl_extent_list_node *pos;
	int cnt = 0;

	list_for_each_entry(pos, pending, list) {
		struct cxl_dc_tag_group *group;
		struct cxl_dc_extent *dc_extent;
		unsigned long idx;
		int rc;

		rc = cxl_resolve_extent(mds, &pos->extent, &group);
		if (rc == -ENXIO) {
			cnt++;
		} else if (!rc) {
			xa_for_each(&group->dc_extents, idx, dc_extent)
				cnt++;
		}
	}

	return cnt;
}

/*
 * Process a staged Release chain.
''')
s = edit(s, ''' * Everything released is acknowledged together in one Release DC once
 * the chain is processed (split across More-chained commands when the
 * list outgrows the mailbox payload), so a shareable tag is always returned
 * whole (CXL r4.0 8.2.10.9.9.4).
 */
''',
''' * Everything released is acknowledged in one Release DC (More-chained when
 * it outgrows the mailbox payload), allocated before the first teardown:
 * the groups are gone by then, so only the device can still refuse it.
 */
''')
s = edit(s, '''static int cxl_rm_pending(struct cxl_memdev_state *mds)
{
	struct list_head *pending = &mds->dc_chain.pending_extents;
	struct device *dev = mds->cxlds.dev;
	struct cxl_extent_list_node *pos, *tmp;
	LIST_HEAD(acks);
	int rc;

	/* Excludes a region teardown, which releases its groups under the write lock */
	guard(rwsem_read)(&cxl_rwsem.region);

''',
'''static int cxl_rm_pending(struct cxl_memdev_state *mds)
{
	struct list_head *pending = &mds->dc_chain.pending_extents;
	struct cxl_mailbox *cxl_mbox = &mds->cxlds.cxl_mbox;
	struct device *dev = mds->cxlds.dev;
	struct cxl_extent_list_node *pos, *tmp;
	LIST_HEAD(acks);
	u32 max_extents;
	size_t pl_size;
	int rc;

	/* Excludes a region teardown, which releases its groups under the write lock */
	guard(rwsem_read)(&cxl_rwsem.region);

	/* Allocated before any teardown: a torn-down group cannot be put back */
	pl_size = dc_response_size(cxl_mbox, count_release_acks(mds, pending),
				   &max_extents);
	struct cxl_mbox_dc_response *response __free(kfree) =
						kzalloc(pl_size, GFP_KERNEL);
	if (!response)
		return -ENOMEM;

''')
s = edit(s, '''	rc = cxl_send_dc_response(mds, CXL_MBOX_OP_RELEASE_DC, &acks);

	/* The caller frees @pending; hand the acknowledged entries back */
	list_splice(&acks, pending);
	return rc;
}
''',
'''	rc = send_dc_response(cxl_mbox, CXL_MBOX_OP_RELEASE_DC, &acks, response,
			      max_extents);
	if (rc)
		dev_err(dev,
			"Failed to release %zu extents (%d); capacity stays assigned to the host\\n",
			list_count_nodes(&acks), rc);

	/* The caller frees @pending; hand the acknowledged entries back */
	list_splice(&acks, pending);
	return rc;
}
''')

open(p, 'w').write(s)
print("p11b ok")

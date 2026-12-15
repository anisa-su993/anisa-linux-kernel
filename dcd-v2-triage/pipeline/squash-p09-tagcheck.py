# r21: tag-uniqueness commit (position 9).  A repeated tag is refused in the
# Add response: cxl_build_tag_group() checks the host-wide list before the
# group is built (cxl_tag_online()), and register_tag_group() checks again as
# the group comes online, for two memdevs accepting the same tag at once.
def edit(p, old, new):
    s = open(p).read()
    assert s.count(old) == 1, (p, s.count(old), old[:60])
    open(p, "w").write(s.replace(old, new))

p = "drivers/cxl/core/extent.c"
edit(p, """static int register_tag_group(struct cxl_dc_tag_group *group)
{
	guard(mutex)(&cxl_dc_group_lock);
	if (tag_online(&group->uuid)) {
""", """/* Checked before a group is accepted; register_tag_group() checks again */
bool cxl_tag_online(const uuid_t *tag)
{
	guard(mutex)(&cxl_dc_group_lock);
	return tag_online(tag);
}

static int register_tag_group(struct cxl_dc_tag_group *group)
{
	guard(mutex)(&cxl_dc_group_lock);
	if (tag_online(&group->uuid)) {
""")

# Placed before cxl_add_extent(), which later commits leave alone there, so
# that their declarations after it merge without a conflict.
p = "drivers/cxl/core/core.h"
edit(p, """void kill_regions(struct cxl_root_decoder *cxlrd);

int cxl_add_extent(struct cxl_memdev_state *mds, struct cxl_extent *extent,
""", """void kill_regions(struct cxl_root_decoder *cxlrd);

bool cxl_tag_online(const uuid_t *tag);
int cxl_add_extent(struct cxl_memdev_state *mds, struct cxl_extent *extent,
""")
edit(p, """	return ULLONG_MAX;
}

static inline int cxl_add_extent(struct cxl_memdev_state *mds,
""", """	return ULLONG_MAX;
}

static inline bool cxl_tag_online(const uuid_t *tag)
{
	return false;
}

static inline int cxl_add_extent(struct cxl_memdev_state *mds,
""")

p = "drivers/cxl/core/mbox.c"
edit(p, """	/* seq_num is a u16: a longer group cannot be numbered */
	if (list_count_nodes(group) > U16_MAX + 1) {
		dev_err(dev, "Tag %pUb: more than %d extents; dropping group\\n",
			tag, U16_MAX + 1);
		rc = -E2BIG;
		goto err_discard;
	}

	/* Each extent gets a dense dax-side seq_num, 0..n-1 */
""", """	/* seq_num is a u16: a longer group cannot be numbered */
	if (list_count_nodes(group) > U16_MAX + 1) {
		dev_err(dev, "Tag %pUb: more than %d extents; dropping group\\n",
			tag, U16_MAX + 1);
		rc = -E2BIG;
		goto err_discard;
	}

	/* A tag names one allocation: a repeated one is refused in the response */
	if (cxl_tag_online(tag)) {
		dev_warn_ratelimited(dev,
				     "Tag %pUb already online on this host; refusing the group\\n",
				     tag);
		rc = -EBUSY;
		goto err_discard;
	}

	/* Each extent gets a dense dax-side seq_num, 0..n-1 */
""")
print("applied")

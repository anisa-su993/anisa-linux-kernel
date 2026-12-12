p='drivers/cxl/core/extent.c'
s=open(p).read()
old='''	*groupp = NULL;

	dpa_range = (struct range) {
		.start = start_dpa,
		.end = start_dpa + le64_to_cpu(extent->length) - 1,
	};
	import_uuid(&tag, extent->uuid);
'''
assert s.count(old)==1
s=s.replace(old,'''	*groupp = NULL;

	dpa_range = (struct range) {
		.start = start_dpa,
		.end = start_dpa + le64_to_cpu(extent->length) - 1,
	};
	/* A zero-length or wrapped range would pass range_contains() */
	if (dpa_range.end < dpa_range.start)
		return -EINVAL;
	import_uuid(&tag, extent->uuid);
''')
old_doc=''' * Return: 0 when @extent matches an extent the host owns.  -ENXIO when the
 * extent overlaps nothing the host owns, so the release can simply be
 * acknowledged.  -EINVAL when it overlaps owned capacity without matching
 * any single host-owned extent: it straddles multiple extents, or the tag
 * doesn't match.
 */'''
assert s.count(old_doc)==1
s=s.replace(old_doc,''' * Return: 0 when @extent matches an extent the host owns.  -ENXIO when the
 * extent overlaps nothing the host owns, so the release can simply be
 * acknowledged.  -EINVAL when it is malformed (zero length or wrapped), or
 * overlaps owned capacity without matching any single host-owned extent: it
 * straddles multiple extents, or the tag doesn't match.
 */''')
open(p,'w').write(s)

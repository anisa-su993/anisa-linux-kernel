# r20: uuid claim commit (position 26).  DAX #15: uuid_store() refuses a device
# that delete_store() has invalidated under dax_dev_rwsem (id = -1), whose
# ranges are about to be freed; D11: the claim helpers take the amount
# allocated through __dev_dax_resize()'s @allocated.
def edit(p, old, new, count=1):
    s = open(p).read()
    assert s.count(old) == count, (p, s.count(old), old[:60])
    open(p, "w").write(s.replace(old, new))

p = "drivers/dax/bus.c"
edit(p, """	/* A claimed device already has capacity; do not overwrite its uuid. */
	if (dev_dax_size(dev_dax))
		return -EBUSY;
""", """	/* delete_store() invalidated the device before unregistering it */
	if (dev_dax->id < 0)
		return -ENXIO;

	/* A claimed device already has capacity; do not overwrite its uuid. */
	if (dev_dax_size(dev_dax))
		return -EBUSY;
""")
edit(p, """	struct dax_resource *dax_resource;
	resource_size_t to_alloc;
	struct device *extent_dev;
	ssize_t alloc;

	dax_region_walk_extents(dax_region, &match, find_uuid_extent);
""", """	struct dax_resource *dax_resource;
	resource_size_t to_alloc, alloc;
	struct device *extent_dev;
	int rc;

	dax_region_walk_extents(dax_region, &match, find_uuid_extent);
""")
edit(p, """	alloc = __dev_dax_resize(dax_resource->res, dev_dax, to_alloc,
				 dax_resource);
	put_device(extent_dev);
	if (alloc < 0)
		return alloc;
	if (alloc == 0)
		return -ENOENT;
	return 0;
""", """	rc = __dev_dax_resize(dax_resource->res, dev_dax, to_alloc,
			      dax_resource, &alloc);
	put_device(extent_dev);
	if (rc)
		return rc;
	if (!alloc)
		return -ENOENT;
	return 0;
""")
edit(p, """		resource_size_t to_alloc = resource_size(c.arr[i]->res);
		ssize_t alloc;

		if (!alloc_is_aligned(dev_dax, to_alloc)) {
			rc = -EINVAL;
			goto rollback;
		}
		alloc = __dev_dax_resize(c.arr[i]->res, dev_dax, to_alloc,
					 c.arr[i]);
		if (alloc < 0) {
			rc = alloc;
			goto rollback;
		}
		if (alloc == 0) {
			rc = -ENOSPC;
			goto rollback;
		}
""", """		resource_size_t to_alloc = resource_size(c.arr[i]->res);
		resource_size_t alloc;

		if (!alloc_is_aligned(dev_dax, to_alloc)) {
			rc = -EINVAL;
			goto rollback;
		}
		rc = __dev_dax_resize(c.arr[i]->res, dev_dax, to_alloc,
				      c.arr[i], &alloc);
		if (rc)
			goto rollback;
		if (!alloc) {
			rc = -ENOSPC;
			goto rollback;
		}
""")
print("applied")

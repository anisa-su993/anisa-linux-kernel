# r20: resize commit (position 25), sweep D11.  __dev_dax_resize() returns the
# amount allocated through @allocated instead of as a ssize_t, which a 32-bit
# kernel with 64-bit resource_size_t cannot hold; the return is 0 or -ERRNO.
def edit(p, old, new, count=1):
    s = open(p).read()
    assert s.count(old) == count, (p, s.count(old), old[:60])
    open(p, "w").write(s.replace(old, new))

p = "drivers/dax/bus.c"
edit(p, """ * @dax_resource: if dc; the parent resource
 *
 * Return: the amount of space allocated or -ERRNO on failure
 */
static ssize_t __dev_dax_resize(struct resource *parent,
				struct dev_dax *dev_dax,
				resource_size_t to_alloc,
				struct dax_resource *dax_resource)
{
	struct resource *res, *first;
	int rc;

	first = parent->child;
	if (!first) {
		rc = alloc_dev_dax_range(parent, dev_dax,
					 parent->start, to_alloc,
					 dax_resource);
		if (rc)
			return rc;
		return to_alloc;
	}
""", """ * @dax_resource: if dc; the parent resource
 * @allocated: the amount of space allocated, 0 when none was found
 *
 * Return: 0 or -ERRNO on failure
 */
static int __dev_dax_resize(struct resource *parent, struct dev_dax *dev_dax,
			    resource_size_t to_alloc,
			    struct dax_resource *dax_resource,
			    resource_size_t *allocated)
{
	struct resource *res, *first;
	int rc;

	*allocated = 0;
	first = parent->child;
	if (!first) {
		rc = alloc_dev_dax_range(parent, dev_dax,
					 parent->start, to_alloc,
					 dax_resource);
		if (rc)
			return rc;
		*allocated = to_alloc;
		return 0;
	}
""")
edit(p, """			rc = alloc_dev_dax_range(parent, dev_dax,
						 parent->start, alloc,
						 dax_resource);
			if (rc)
				return rc;
			return alloc;
		}
""", """			rc = alloc_dev_dax_range(parent, dev_dax,
						 parent->start, alloc,
						 dax_resource);
			if (rc)
				return rc;
			*allocated = alloc;
			return 0;
		}
""")
edit(p, """			rc = adjust_dev_dax_range(dev_dax, res, resource_size(res) + alloc);
			if (rc)
				return rc;
			return alloc;
		}
		rc = alloc_dev_dax_range(parent, dev_dax, res->end + 1, alloc,
					 dax_resource);
		if (rc)
			return rc;
		return alloc;
	}
""", """			rc = adjust_dev_dax_range(dev_dax, res, resource_size(res) + alloc);
			if (rc)
				return rc;
			*allocated = alloc;
			return 0;
		}
		rc = alloc_dev_dax_range(parent, dev_dax, res->end + 1, alloc,
					 dax_resource);
		if (rc)
			return rc;
		*allocated = alloc;
		return 0;
	}
""")
edit(p, """static ssize_t dev_dax_resize_static(struct dax_region *dax_region,
				     struct dev_dax *dev_dax,
				     resource_size_t to_alloc)
{
	return __dev_dax_resize(&dax_region->res, dev_dax, to_alloc, NULL);
}
""", """static int dev_dax_resize_static(struct dax_region *dax_region,
				 struct dev_dax *dev_dax,
				 resource_size_t to_alloc,
				 resource_size_t *allocated)
{
	return __dev_dax_resize(&dax_region->res, dev_dax, to_alloc, NULL,
				allocated);
}
""")
edit(p, """	struct device *dev = &dev_dax->dev;
	resource_size_t to_alloc;
	ssize_t alloc;

	if (dev->driver)
		return -EBUSY;
""", """	struct device *dev = &dev_dax->dev;
	resource_size_t to_alloc, alloc;
	int rc;

	if (dev->driver)
		return -EBUSY;
""")
edit(p, """retry:
	alloc = dev_dax_resize_static(dax_region, dev_dax, to_alloc);
	if (alloc < 0)
		return alloc;
	if (alloc == 0)
		return -ENOSPC;
""", """retry:
	rc = dev_dax_resize_static(dax_region, dev_dax, to_alloc, &alloc);
	if (rc)
		return rc;
	if (!alloc)
		return -ENOSPC;
""")
print("applied")

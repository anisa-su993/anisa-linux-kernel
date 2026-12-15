# r21: DAX add commit (position 21).  Sweep D1: dax_region_add_resource() has
# no caller; the static __dax_region_add_resource() serves the set add.
def edit(p, old, new):
    s = open(p).read()
    assert s.count(old) == 1, (p, s.count(old), old[:60])
    open(p, "w").write(s.replace(old, new))

p = "drivers/dax/bus.c"
edit(p, """int dax_region_add_resource(struct dax_region *dax_region,
			    struct device *device,
			    resource_size_t start, resource_size_t length,
			    const uuid_t *tag, u16 seq_num)
{
	guard(rwsem_write)(&dax_region_rwsem);
	return __dax_region_add_resource(dax_region, device, start, length,
					 tag, seq_num);
}
EXPORT_SYMBOL_GPL(dax_region_add_resource);

""", "")

p = "drivers/dax/dax-private.h"
edit(p, """/*
 * Similar to run_dax() dax_region_add_resource() is exported but is not
 * intended to be a generic operation outside the dax subsystem.  It is only
 * generic between the dax layer and the dax drivers.
 */
int dax_region_add_resource(struct dax_region *dax_region, struct device *dev,
			    resource_size_t start, resource_size_t length,
			    const uuid_t *tag, u16 seq_num);

/* One resource to add as part of an atomic dax_region_add_resources() set. */
struct dax_resource_spec {
	struct device *device;
	resource_size_t start;
	resource_size_t length;
	u16 seq_num;
};

int dax_region_add_resources(struct dax_region *dax_region,
			     const struct dax_resource_spec *specs,
			     unsigned int n, const uuid_t *tag);
""", """/* One resource to add as part of an atomic dax_region_add_resources() set. */
struct dax_resource_spec {
	struct device *device;
	resource_size_t start;
	resource_size_t length;
	u16 seq_num;
};

/*
 * Similar to run_dax(), dax_region_add_resources() is exported but is not
 * intended to be a generic operation outside the dax subsystem.  It is only
 * generic between the dax layer and the dax drivers.
 */
int dax_region_add_resources(struct dax_region *dax_region,
			     const struct dax_resource_spec *specs,
			     unsigned int n, const uuid_t *tag);
""")

p = "drivers/dax/cxl.c"
edit(p, """ * unregisters each dc_extent; the devm action armed by
 * dax_region_add_resource() then tears down each dax_resource.
""", """ * unregisters each dc_extent; the devm action armed by
 * dax_region_add_resources() then tears down each dax_resource.
""")
print("applied")

// SPDX-License-Identifier: GPL-2.0-only
/* Copyright(c) 2023 Intel Corporation. All rights reserved. */
#include <linux/module.h>
#include <linux/dax.h>

#include "../cxl/cxl.h"
#include "bus.h"
#include "dax-private.h"

static int cxl_dax_group_add(struct dax_region *dax_region,
			     struct cxl_dc_tag_group *group)
{
	struct dax_resource_spec *specs;
	struct cxl_dc_extent *dc_extent;
	unsigned long index;
	unsigned int n = 0;
	int rc;

	if (!group->nr_extents)
		return 0;

	specs = kmalloc_array(group->nr_extents, sizeof(*specs), GFP_KERNEL);
	if (!specs)
		return -ENOMEM;

	xa_for_each(&group->dc_extents, index, dc_extent) {
		if (n == group->nr_extents)
			break;
		specs[n++] = (struct dax_resource_spec) {
			.device = &dc_extent->dev,
			.start = dax_region->res.start + dc_extent->hpa_range.start,
			.length = range_len(&dc_extent->hpa_range),
			.seq_num = dc_extent->seq_num,
		};
	}

	/* Atomic all-or-none add, mirroring cxl_dax_group_rm(). */
	rc = dax_region_add_resources(dax_region, specs, n, &group->uuid);
	kfree(specs);
	return rc;
}

static int cxl_dax_group_rm(struct dax_region *dax_region,
			    struct cxl_dc_tag_group *group)
{
	struct cxl_dc_extent *dc_extent;
	struct device **devs;
	unsigned long index;
	unsigned int n = 0;
	int rc;

	if (!group->nr_extents)
		return 0;

	devs = kmalloc_array(group->nr_extents, sizeof(*devs), GFP_KERNEL);
	if (!devs)
		return -ENOMEM;

	xa_for_each(&group->dc_extents, index, dc_extent) {
		if (n == group->nr_extents)
			break;
		devs[n++] = &dc_extent->dev;
	}

	rc = dax_region_rm_resources(dax_region, devs, n);
	kfree(devs);
	return rc;
}

static int cxl_dax_region_notify(struct device *dev,
				 struct cxl_notify_data *notify_data)
{
	struct cxl_dax_region *cxlr_dax = to_cxl_dax_region(dev);
	struct dax_region *dax_region = dev_get_drvdata(dev);
	struct cxl_dc_tag_group *group = notify_data->group;

	switch (notify_data->event) {
	case DCD_ADD_CAPACITY:
		return cxl_dax_group_add(dax_region, group);
	case DCD_RELEASE_CAPACITY:
		return cxl_dax_group_rm(dax_region, group);
	case DCD_FORCED_CAPACITY_RELEASE:
	default:
		dev_err(&cxlr_dax->dev, "Unknown DC event %d\n",
			notify_data->event);
		return -ENXIO;
	}
}

static struct dax_dc_ops dc_ops = {
	.is_extent = is_cxl_dc_extent,
};

static void cxl_dax_region_remove(struct device *dev)
{
	/* Refuse new adds; devres returns the held extents */
	cxl_region_reset_extent_scan(to_cxl_dax_region(dev));
}

static void cxl_dax_region_clear_notify(void *cxlr_dax)
{
	cxl_dax_region_set_notify(cxlr_dax, NULL);
}

static void cxl_dax_region_release_extents(void *cxlr_dax)
{
	cxl_dax_region_release_groups(cxlr_dax);
}

static int cxl_dax_region_probe(struct device *dev)
{
	struct cxl_dax_region *cxlr_dax = to_cxl_dax_region(dev);
	int nid = phys_to_target_node(cxlr_dax->hpa_range.start);
	struct cxl_region *cxlr = cxlr_dax->cxlr;
	struct dax_region *dax_region;
	struct dev_dax_data data;
	resource_size_t dev_size;
	unsigned long flags;
	int rc;

	if (nid == NUMA_NO_NODE)
		nid = memory_add_physaddr_to_nid(cxlr_dax->hpa_range.start);

	if (cxlr->mode == CXL_PARTMODE_DYNAMIC_RAM) {
		flags = IORESOURCE_DAX_DCD;
		if (cxlr->read_only)
			flags |= IORESOURCE_DAX_READONLY;
	} else {
		flags = IORESOURCE_DAX_KMEM;
	}

	dax_region = alloc_dax_region(dev, cxlr->id, &cxlr_dax->hpa_range, nid,
				      PMD_SIZE, flags, &dc_ops);
	if (!dax_region)
		return -ENOMEM;

	if (cxlr->mode == CXL_PARTMODE_DYNAMIC_RAM) {
		/* Unbind returns the groups after the DAX devices, before dax_region */
		rc = devm_add_action_or_reset(dev, cxl_dax_region_release_extents,
					      cxlr_dax);
		if (rc)
			goto err_remove;

		/* Take DC events from here on, the recovered extents first */
		cxl_dax_region_set_notify(cxlr_dax, cxl_dax_region_notify);
		/* Cleared only once the DAX devices made later are gone */
		rc = devm_add_action_or_reset(dev, cxl_dax_region_clear_notify,
					      cxlr_dax);
		if (rc)
			goto err_remove;
		rc = cxl_region_add_existing_extents(cxlr_dax);
		if (rc)
			goto err_remove;

		/* Add empty seed dax device */
		dev_size = 0;
	} else {
		dev_size = range_len(&cxlr_dax->hpa_range);
	}

	data = (struct dev_dax_data) {
		.dax_region = dax_region,
		.id = -1,
		.size = dev_size,
		.memmap_on_memory = true,
	};

	rc = PTR_ERR_OR_ZERO(devm_create_dev_dax(&data));
	if (rc)
		goto err_remove;
	return 0;

err_remove:
	cxl_dax_region_remove(dev);
	return rc;
}

static struct cxl_driver cxl_dax_region_driver = {
	.name = "cxl_dax_region",
	.probe = cxl_dax_region_probe,
	.remove = cxl_dax_region_remove,
	.id = CXL_DEVICE_DAX_REGION,
	.drv = {
		.suppress_bind_attrs = true,
		.probe_type = PROBE_PREFER_ASYNCHRONOUS,
	},
};

static void cxl_dax_region_driver_register(struct work_struct *work)
{
	dax_hmem_flush_work();
	cxl_driver_register(&cxl_dax_region_driver);
}

static DECLARE_WORK(cxl_dax_region_driver_work, cxl_dax_region_driver_register);

static int __init cxl_dax_region_init(void)
{
	/*
	 * Need to resolve a race with dax_hmem wanting to drive regions
	 * instead of CXL
	 */
	queue_work(system_long_wq, &cxl_dax_region_driver_work);
	return 0;
}
module_init(cxl_dax_region_init);

static void __exit cxl_dax_region_exit(void)
{
	flush_work(&cxl_dax_region_driver_work);
	cxl_driver_unregister(&cxl_dax_region_driver);
}
module_exit(cxl_dax_region_exit);

MODULE_ALIAS_CXL(CXL_DEVICE_DAX_REGION);
MODULE_DESCRIPTION("CXL DAX: direct access to CXL regions");
MODULE_LICENSE("GPL");
MODULE_AUTHOR("Intel Corporation");
MODULE_IMPORT_NS("CXL");

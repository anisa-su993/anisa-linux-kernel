# r20: extent sysfs commit (position 16), CXL #28.  dc_extent_visible() reads the
# region's shareable bit instead of dereferencing the memdev's driver state
# without a lock; cxl_region_attach() keeps the two equal.
p = "drivers/cxl/core/extent.c"
s = open(p).read()
old = ("\tstruct cxl_dc_extent *dc_extent = to_cxl_dc_extent(kobj_to_dev(kobj));\n"
       "\tstruct cxl_dax_region *cxlr_dax = dc_extent->group->cxlr_dax;\n"
       "\tstruct cxl_endpoint_decoder *cxled = cxlr_dax->cxled;\n"
       "\tstruct cxl_dev_state *cxlds = cxlr_dax->cxlmd->cxlds;\n"
       "\n"
       "\t/* The device assigns the sequence only on a shareable partition */\n"
       "\tif (a == &dev_attr_shared_extn_seq.attr &&\n"
       "\t    !cxlds->part[cxled->part].shareable)\n"
       "\t\treturn 0;\n")
new = ("\tstruct cxl_dc_extent *dc_extent = to_cxl_dc_extent(kobj_to_dev(kobj));\n"
       "\tstruct cxl_region *cxlr = dc_extent->group->cxlr_dax->cxlr;\n"
       "\n"
       "\t/* The device assigns the sequence only on a shareable partition */\n"
       "\tif (a == &dev_attr_shared_extn_seq.attr && !cxlr->shareable)\n"
       "\t\treturn 0;\n")
assert s.count(old) == 1, s.count(old)
open(p, "w").write(s.replace(old, new))
print("applied")

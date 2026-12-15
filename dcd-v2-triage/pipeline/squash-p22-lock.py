# r20: sysfs commit (position 15), CXL #27.  The refresh of the memdev's sysfs
# groups from cxl_pci_probe() takes the memdev's device lock: the endpoint
# probe refreshes the same groups under it, and two refreshes at once leave a
# group removed (sysfs_update_group() removes the group on -EEXIST).  The outer
# if is braced: scoped_guard() expands to a for loop with an if/else body, and
# gcc warns about the dangling else otherwise.
p = "drivers/cxl/pci.c"
s = open(p).read()
old = ("\t/* cxl_event_config() may have disabled DCD; dynamic_ram_1 is keyed on it */\n"
       "\tif (dcd_supported && !cxl_dcd_supported(mds))\n"
       "\t\tcxl_memdev_update_perf(cxlmd);\n")
new = ("\t/*\n"
       "\t * cxl_event_config() may have disabled DCD; dynamic_ram_1 is keyed on\n"
       "\t * it.  The memdev lock serializes the refresh with the endpoint probe's.\n"
       "\t */\n"
       "\tif (dcd_supported && !cxl_dcd_supported(mds)) {\n"
       "\t\tscoped_guard(device, &cxlmd->dev)\n"
       "\t\t\tcxl_memdev_update_perf(cxlmd);\n"
       "\t}\n")
assert s.count(old) == 1, s.count(old)
open(p, "w").write(s.replace(old, new))
print("applied")

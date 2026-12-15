# r20: P11, CXL #18.  The dax region probe says why it refuses a host without
# cache invalidation; the driver core logs -ENXIO at debug level only.
p = "drivers/cxl/core/region_dax.c"
s = open(p).read()
old = ("\t/* Capacity that cannot be invalidated could never be given back */\n"
       "\tif (!cpu_cache_has_invalidate_memregion() &&\n"
       "\t    !IS_ENABLED(CONFIG_CXL_REGION_INVALIDATION_TEST))\n"
       "\t\treturn -ENXIO;\n")
new = ("\t/* Capacity that cannot be invalidated could never be given back */\n"
       "\tif (!cpu_cache_has_invalidate_memregion() &&\n"
       "\t    !IS_ENABLED(CONFIG_CXL_REGION_INVALIDATION_TEST)) {\n"
       "\t\tdev_err(&cxlr_dax->dev,\n"
       "\t\t\t\"no cache invalidation on this host; refusing dynamic capacity\\n\");\n"
       "\t\treturn -ENXIO;\n"
       "\t}\n")
assert s.count(old) == 1, s.count(old)
open(p, "w").write(s.replace(old, new))
print("applied")

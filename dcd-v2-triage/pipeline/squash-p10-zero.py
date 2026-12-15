# r20: P10.  B.22: cxl_resolve_extent() refuses a zero length in its own right,
# as cxl_validate_extent() does since r19 (a zero length at DPA 0 wraps to
# U64_MAX and passed the end < start test); CXL #1: kvzalloc for the Release DC.
def edit(p, old, new):
    s = open(p).read()
    assert s.count(old) == 1, (p, s.count(old), old[:60])
    open(p, "w").write(s.replace(old, new))

p = "drivers/cxl/core/extent.c"
edit(p, "\tu64 start_dpa = le64_to_cpu(extent->start_dpa);\n"
        "\tstruct cxl_memdev *cxlmd = mds->cxlds.cxlmd;\n"
        "\tstruct cxl_dc_tag_group *group;\n",
        "\tu64 start_dpa = le64_to_cpu(extent->start_dpa);\n"
        "\tu64 length = le64_to_cpu(extent->length);\n"
        "\tstruct cxl_memdev *cxlmd = mds->cxlds.cxlmd;\n"
        "\tstruct cxl_dc_tag_group *group;\n")
edit(p, "\t\t.end = start_dpa + le64_to_cpu(extent->length) - 1,\n"
        "\t};\n"
        "\t/* A zero-length or wrapped range would pass range_contains() */\n"
        "\tif (dpa_range.end < dpa_range.start)\n",
        "\t\t.end = start_dpa + length - 1,\n"
        "\t};\n"
        "\t/* A zero-length or wrapped range would pass range_contains() */\n"
        "\tif (!length || dpa_range.end < dpa_range.start)\n")
# squash-p11b.py rewrites cxl_send_dc_response() whole, with P04's kzalloc; both
# response allocations are converted here (P04's own step converts the first).
p = "drivers/cxl/core/mbox.c"
s = open(p).read()
old = ("\tstruct cxl_mbox_dc_response *response __free(kfree) =\n"
       "\t\t\t\t\t\tkzalloc(pl_size, GFP_KERNEL);\n")
new = ("\tstruct cxl_mbox_dc_response *response __free(kvfree) =\n"
       "\t\t\t\t\t\tkvzalloc(pl_size, GFP_KERNEL);\n")
assert s.count(old) == 2, s.count(old)
open(p, "w").write(s.replace(old, new))
print("applied")

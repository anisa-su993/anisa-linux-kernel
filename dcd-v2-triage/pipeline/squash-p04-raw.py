# r20: P04.  DAX #18: the two DCD commands that change what the host holds
# are refused on the RAW mailbox path; CXL #1: the response payload, up to the
# mailbox payload in size, is kvzalloc()ed.
def edit(p, old, new):
    s = open(p).read()
    assert s.count(old) == 1, (p, s.count(old), old[:60])
    open(p, "w").write(s.replace(old, new))

p = "drivers/cxl/core/mbox.c"
edit(p, "\tCXL_MBOX_OP_SET_FEATURE,\n};\n",
        "\tCXL_MBOX_OP_SET_FEATURE,\n"
        "\tCXL_MBOX_OP_ADD_DC_RESPONSE,\n"
        "\tCXL_MBOX_OP_RELEASE_DC,\n};\n")
edit(p, "\tstruct cxl_mbox_dc_response *response __free(kfree) =\n"
        "\t\t\t\t\t\tkzalloc(pl_size, GFP_KERNEL);\n",
        "\tstruct cxl_mbox_dc_response *response __free(kvfree) =\n"
        "\t\t\t\t\t\tkvzalloc(pl_size, GFP_KERNEL);\n")
print("applied")

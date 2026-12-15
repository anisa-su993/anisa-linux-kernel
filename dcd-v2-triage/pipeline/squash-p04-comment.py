import pathlib
p = pathlib.Path('drivers/cxl/core/mbox.c'); s = p.read_text()
old = "\t/* The detaching memdev driver drops the chain under this lock */\n"
new = ("\t/*\n"
       "\t * Hold the memdev's device lock so that an Add or Release chain\n"
       "\t * cannot race the memdev driver's unbind, which tears down the\n"
       "\t * endpoint the extents resolve through and drops the open chain\n"
       "\t * (cxl_drop_dc_chain()).\n"
       "\t */\n")
assert s.count(old) == 1, s.count(old)
p.write_text(s.replace(old, new))

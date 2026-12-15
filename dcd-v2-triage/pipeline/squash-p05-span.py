# r21e (Anisa, 14 Dec): the one-region rule for a tag group is a Linux choice; say so
# where it is enforced.
p = 'drivers/cxl/core/extent.c'
s = open(p).read()
old = "\t/* Several decoders may map one DC region (r4.0 9.13.3) */\n"
new = ("\t/*\n"
       "\t * A tag group stays in one region, a Linux choice: the spec confines\n"
       "\t * a group to one DC partition (r4.0 9.13.3), which several decoders\n"
       "\t * may map, but a group backs one DAX device of one dax_region.\n"
       "\t */\n")
assert s.count(old) == 1
open(p, 'w').write(s.replace(old, new))

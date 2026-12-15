# r21e (Anisa, 14 Dec): the comment on the extents staged from outside the decoder.
p = 'drivers/cxl/core/mbox.c'
s = open(p).read()
old = "\t\t\t/* Outside the decoder: ours only as part of a tag group */\n"
new = ("\t\t\t/*\n"
       "\t\t\t * Track extents outside the current decoder's range in\n"
       "\t\t\t * order to release its tag group as a whole.\n"
       "\t\t\t */\n")
assert s.count(old) == 1
open(p, 'w').write(s.replace(old, new))

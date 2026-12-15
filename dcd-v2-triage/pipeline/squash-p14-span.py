# r21e (Anisa, 14 Dec): the rst says the one-region rule is a Linux choice.
p = 'Documentation/driver-api/cxl/linux/cxl-driver.rst'
s = open(p).read()
def rep(s, old, new):
    assert s.count(old) == 1, old[:60]
    return s.replace(old, new)
s = rep(s, "  the same region.  The driver never clips an extent to fit.\n",
"""  the same region.  The driver never clips an extent to fit.  The spec
  confines a tag group only to one DC partition (Section 9.13.3), which
  the host may map with several decoders; keeping a group in one region
  is a Linux choice, because a group backs one DAX device of that
  region's :code:`dax_region`.  A group across two regions is refused
  whole.
""")
s = rep(s, """breaks a rule, including one with an extent outside the decoder, is
released back to the device whole, unless it repeats a tag or a range
""", """breaks a rule, including one with an extent outside the decoder (a
group across two regions, which the add path refuses), is released
back to the device whole, unless it repeats a tag or a range
""")
open(p, 'w').write(s)

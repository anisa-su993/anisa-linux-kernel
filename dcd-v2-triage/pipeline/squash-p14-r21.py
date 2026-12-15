# r21: documentation commit (position 14).  The tag rule is checked before
# the Add response (ECN fix); Sashiko #26: a Region Configuration Updated
# record does not drop a chain; #15: the invalidation is once per region per
# chain; #20: a recovered group that repeats held capacity is dropped.
def edit(p, old, new):
    s = open(p).read()
    assert s.count(old) == 1, (p, s.count(old), old[:60])
    open(p, "w").write(s.replace(old, new))

p = "Documentation/driver-api/cxl/linux/cxl-driver.rst"
edit(p, """One rule is checked as a group comes online: a non-null tag may be
online only once on the host, across all regions and memdevs.  The spec
does not require that.  It is host policy, because the tag is the name
by which an allocation is released and claimed.  A group that repeats
an online tag is returned to the device like any other group that
fails to come online.
""", """One rule is checked before a group is accepted: a non-null tag may be
online only once on the host, across all regions and memdevs, because
the tag is the name by which an allocation is released and claimed.  A
group that repeats an online tag is refused in the Add Dynamic
Capacity Response, so the capacity stays with the device.  The rule is
checked again as the group comes online, which catches two memdevs
accepting the same tag at once; a group refused there is returned to
the device like any other group that fails to come online.
""")
edit(p, """offer.  That happens when a record cannot be held, when a record of
another event type arrives inside the chain, when the memdev driver
detaches while the chain is open, and when the Dynamic Capacity Event
Log overflows while a chain is open (see the end of this section).
""", """offer.  That happens when a record cannot be held, when an add or
release record of a different type arrives inside the chain (a Region
Configuration Updated record is ignored and leaves the chain as it
is), when the memdev driver detaches while the chain is open, and when
the Dynamic Capacity Event Log overflows while a chain is open (see
the end of this section).
""")
edit(p, """Dynamic Capacity Response is sent for them.  A recovered group that
breaks a rule, including one with an extent outside the decoder, is
released back to the device whole.  Add events for the region are
""", """Dynamic Capacity Response is sent for them.  A recovered group that
breaks a rule, including one with an extent outside the decoder, is
released back to the device whole, unless it repeats a tag or a range
the host already holds: such a group is dropped with an error, since
releasing it would name capacity in use.  Add events for the region are
""")
edit(p, """* An extent whose range lies within an extent the host holds releases
  that extent's group (the host cannot split an extent, so a record for
  part of one names the whole of it): the region's cached lines are
  invalidated and the group's devices are removed.  If the invalidation
  fails the group is left out of the response, so the host keeps the
  capacity and the device may retry.
""", """* An extent whose range lies within an extent the host holds releases
  that extent's group (the host cannot split an extent, so a record for
  part of one names the whole of it): the region's cached lines are
  invalidated, once for all of the chain's groups in that region, and
  the group's devices are removed.  If the invalidation fails the group
  is left out of the response, so the host keeps the capacity and the
  device may retry.
""")
print("applied")

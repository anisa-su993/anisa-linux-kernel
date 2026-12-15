# r20: P14, CXL #24/#25/#26.  The chain-refusal list names the log overflow;
# the teardown text says what a deleted memdev means and what is reported;
# the release rule says a record for part of a held extent names the whole of it.
def edit(p, old, new):
    s = open(p).read()
    assert s.count(old) == 1, (p, s.count(old), old[:60])
    open(p, "w").write(s.replace(old, new))

p = "Documentation/driver-api/cxl/linux/cxl-driver.rst"
edit(p, """offer.  That happens when a record cannot be held, when a record of
another event type arrives inside the chain, and when the memdev driver
detaches while the chain is open.
""", """offer.  That happens when a record cannot be held, when a record of
another event type arrives inside the chain, when the memdev driver
detaches while the chain is open, and when the Dynamic Capacity Event
Log overflows while a chain is open (see the end of this section).
""")
edit(p, """a Release Dynamic Capacity command of its own.  This teardown cannot be
refused: if the invalidation fails, the failure is reported and the
groups are returned all the same.  A Release Dynamic Capacity command
that fails here is reported and recovered as described above.
""", """a Release Dynamic Capacity command of its own.  This teardown cannot be
refused: a missing platform invalidation is reported and the groups are
returned all the same.  A Release Dynamic Capacity command that fails
here is reported and recovered as described above.  A region whose
memdev has already been deleted drops its groups without a Release
Dynamic Capacity command; the device counts that capacity as the host's
until the fabric manager releases it.
""")
edit(p, """* An extent that names an extent the host holds releases that extent's
  group: the region's cached lines are invalidated and the group's
  devices are removed.  If the invalidation fails the group is left out
  of the response, so the host keeps the capacity and the device may
  retry.
""", """* An extent whose range lies within an extent the host holds releases
  that extent's group (the host cannot split an extent, so a record for
  part of one names the whole of it): the region's cached lines are
  invalidated and the group's devices are removed.  If the invalidation
  fails the group is left out of the response, so the host keeps the
  capacity and the device may retry.
""")
print("applied")

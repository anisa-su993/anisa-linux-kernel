# r17 audit: forced releases are not answered from this commit on; the recovery
# paragraph says so again (removed at the documentation commit by squash-p14-forced.py).
# r21g: the paragraph lives under Recovering Extents (squash-p14-recovery.py) by now.
p = "Documentation/driver-api/cxl/linux/cxl-driver.rst"
s = open(p).read()
old = """path that cleans up after a host crash.  Or the host reclaims it when
the region's :code:`dax_region` driver next binds and reads the
device's extent list, as described above.
"""
new = """path that cleans up after a host crash; a forced release of it needs
no answer at all.  Or the host reclaims it when the region's
:code:`dax_region` driver next binds and reads the device's extent
list, as described above.
"""
assert s.count(old) == 1, s.count(old)
open(p, "w").write(s.replace(old, new))

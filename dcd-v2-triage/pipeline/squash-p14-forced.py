# r17 audit: at this point of the series a Forced Capacity Release panics the
# host, so the recovery paragraph cannot say it "needs no answer"; the clause
# returns with the DAX half's forced-release rework (squash-p16-forced.py).
p = "Documentation/driver-api/cxl/linux/cxl-driver.rst"
s = open(p).read()
old = """Either side can recover it.  The fabric manager's next release of the
range is acknowledged because the host holds nothing there, the same
path that cleans up after a host crash; a forced release of it needs
no answer at all.  Or the host reclaims it when the region's
:code:`dax_region` driver next binds and reads the device's extent
list, as described below for existing extents.
"""
new = """Either side can recover it.  The fabric manager's next release of the
range is acknowledged because the host holds nothing there, the same
path that cleans up after a host crash.  Or the host reclaims it when
the region's :code:`dax_region` driver next binds and reads the
device's extent list, as described below for existing extents.
"""
assert s.count(old) == 1, s.count(old)
open(p, "w").write(s.replace(old, new))

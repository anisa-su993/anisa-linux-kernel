# P14: document what happens when a host-sent Release DC fails.
p = 'Documentation/driver-api/cxl/linux/cxl-driver.rst'
s = open(p).read()
old = '''an online tag is returned to the device like any other group that
fails to come online.
'''
new = old + '''
The host does not retry a Release Dynamic Capacity command that fails.
The failure is logged at error level, and the device goes on counting
that capacity as the host's although the host no longer tracks it.
Either side can recover it.  The fabric manager's next release of the
range is acknowledged because the host holds nothing there, the same
path that cleans up after a host crash; a forced release of it needs
no answer at all.  Or the host reclaims it when the region's
:code:`dax_region` driver next binds and reads the device's extent
list, as described below for existing extents.
'''
assert s.count(old) == 1
s = s.replace(old, new)
old = '''refused: if the invalidation fails, the failure is reported and the
groups are returned all the same.
'''
new = '''refused: if the invalidation fails, the failure is reported and the
groups are returned all the same.  A Release Dynamic Capacity command
that fails here is reported and recovered as described above.
'''
assert s.count(old) == 1
s = s.replace(old, new)
open(p, 'w').write(s)
print("p14 ok")

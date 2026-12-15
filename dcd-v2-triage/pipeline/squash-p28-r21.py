# r21: DAX documentation commit (position 28).  The release order: the DAX
# layer is asked first, the region's cached lines are invalidated once per
# region for the chain, then the group is removed (D3, #15).
def edit(p, old, new):
    s = open(p).read()
    assert s.count(old) == 1, (p, s.count(old), old[:60])
    open(p, "w").write(s.replace(old, new))

p = "Documentation/driver-api/cxl/linux/dax-driver.rst"
edit(p, """Only when the removal commits does the CXL core call
:code:`cxl_rm_tag_group()`, and the HPA capacity returns to the
region's free pool.  A region teardown does not ask: its DAX devices
are already gone.
""", """Only when the removal commits does the CXL core invalidate the
region's cached lines (once for all of the chain's groups in that
region) and call :code:`cxl_rm_tag_group()`, and the HPA capacity
returns to the region's free pool.  A region teardown does not ask:
its DAX devices are already gone.
""")
print("applied")

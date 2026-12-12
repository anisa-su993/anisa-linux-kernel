# P26: (20) five statements of dax-driver.rst that contradict the code, and
# what a forced release means for the DAX layer.
p = 'Documentation/driver-api/cxl/linux/dax-driver.rst'
s = open(p).read()
def rep(old, new):
    global s
    assert s.count(old) == 1, old[:60]
    s = s.replace(old, new)

# D17
rep('''  range across siblings.  Members of one tag group point at a
  shared :code:`cxl_dc_tag_group` (which holds the UUID and a
  manual refcount on the surviving siblings) but otherwise exist as
  independent kernel objects.
''', '''  range across siblings.  Members of one tag group point at a
  shared :code:`cxl_dc_tag_group`, which holds the UUID and the
  members in an xarray and is the parent device of a tagged group's
  extent devices.  The group comes and goes as a whole: its members
  are added together and removed together, and the group with them.
''')
# D18
rep('''  When the CXL DAX driver receives a :code:`DCD_ADD_CAPACITY`
  notification it iterates the tag group and calls
  :code:`dax_region_add_resource()` once per member, creating one
  :code:`dax_resource` per :code:`dc_extent`.  Each
''', '''  When the CXL DAX driver receives a :code:`DCD_ADD_CAPACITY`
  notification it collects the tag group's members and adds them
  with one all-or-none :code:`dax_region_add_resources()` call,
  creating one :code:`dax_resource` per :code:`dc_extent`.  Each
''')
# D19, D20 and the forced release
rep('''Release follows the same layering in reverse.  When the CXL core
calls :code:`cxl_rm_tag_group()` (after the device asks for release and
the DAX layer consents), the DAX bridge collects every matching
:code:`dax_resource` and removes them as a set via
:code:`dax_region_rm_resources()`.  The removal is refuse-all-or-none
under :code:`dax_region_rwsem`: if any member is in use, the whole
group stays.  When removal commits, the HPA capacity returns to the
region's free pool and any DAX device that had claimed it is left
with no backing capacity.  Userspace tears the DAX device down via
:code:`daxctl destroy-device` (size=0, then write the device name to
the region's :code:`delete` attribute).
''', '''Release follows the same layering in reverse.  When the device asks
for a release, the CXL core first asks the DAX bridge, which removes
the group's :code:`dax_resource`\\ s as a set via
:code:`dax_region_rm_resources()`.  The removal is refuse-all-or-none
under :code:`dax_region_rwsem`: if any member is claimed by a DAX
device, nothing is removed, the bridge answers :code:`-EBUSY` and the
CXL core keeps the group; the device may ask again once userspace has
torn the DAX device down via :code:`daxctl destroy-device` (size=0,
then write the device name to the region's :code:`delete` attribute).
Only when the removal commits does the CXL core call
:code:`cxl_rm_tag_group()`, and the HPA capacity returns to the
region's free pool.  A region teardown does not ask: its DAX devices
are already gone.

A Forced Capacity Release, and capacity missing from the device's
extent list after a DC event log overflow, cannot be refused: the
device has already taken the capacity back.  The group is removed the
same way, and a group the bridge cannot remove panics the host, which
would otherwise go on mapping memory that no longer exists.
''')
# D21
rep('''* Writes to the :code:`uuid` attribute on non-DC regions return
  :code:`-EOPNOTSUPP`; the attribute itself is read-only (0444) on
  non-DC devices.
''', '''* On non-DC regions the :code:`uuid` attribute is read-only (0444),
  so a write fails when the file is opened, with :code:`EACCES`.
''')
open(p, 'w').write(s)
print("p26 ok")

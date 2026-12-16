Draft cover letter for the ndctl side of the CXL half (anisa-ndctl `ndctl-part-1`, 4 commits on
pmem/ndctl `pending` 1a23dd5, v86).  The ndctl patches were never on the list, so this is their
first posting and there is no changelog.  Kernel dependency: the CXL half (dcd-cxl-v2).

----------------------------------------------------------------------------------------------

Subject: [ndctl PATCH 0/4] cxl: Dynamic Capacity partition, region and extent support

Dynamic Capacity (DCD, CXL r4.0 Section 9.13.3) lets a fabric manager
add and remove memory capacity on a CXL memory device at run time, as
extents of a dynamic capacity partition, without reprogramming the
device's decoders.  The kernel series "DCD CXL Series: Dynamic
Capacity extent handling" [1] is the CXL side of that support: it lets
a decoder and a region claim a DC partition, accepts the extents a
device offers, groups them by tag, and exposes the partition, the tag
groups and the extents in sysfs.

This series is the ndctl side of that kernel series: the libcxl and
cxl-cli support to read the partition, create a region on it and list
its extents, and the cxl_test suite that exercises the kernel's extent
handling.  It depends on the kernel series and on the cxl_test mock it
carries, which enables DCD for its own memdevs; a real device keeps
DCD off until the DAX half of the kernel work lands.  The DAX devices
built over the extents, and their daxctl support and tests, come with
that half as a second ndctl series that builds on this one.

What the series adds
====================

Partition (patch 1).  The kernel exposes a device's DC partition as
memX/dynamic_ram_1 with size, qos_class, shareable and read_only
attributes.  libcxl reads them and cxl list -M reports them as
dynamic_ram_1_size, dynamic_ram_1_qos_class, dynamic_ram_1_shareable
and dynamic_ram_1_read_only.  The partition's kind is one selector,
dynamic_ram with _shareable and/or _ro appended, and the kernel uses
it both for an endpoint decoder's mode and for the root decoder's
create_dynamic_ram*_region files.  cxl create-region -t dynamic_ram
composes the selector from the targets' partition properties, which
must all agree, writes it to the endpoint decoders and creates the
region through the matching file.  A root decoder is reported as
dynamic_ram_capable when it is volatile-capable and the kernel offers
the create_dynamic_ram_region file.

Extents (patches 2-3).  A DC region's accepted capacity sits under
its dax_region as tag_groupX.Y directories, one per tagged
allocation, each holding its extentX.Y members, with untagged extents
as extentX.Y children of the dax_region itself.  libcxl walks them and
cxl list -r <region> -N appends an "extents" array to the region
listing with each extent's offset, length, uuid and, on a shareable
partition, shared_extent_seq.

Tests (patch 4).  test/cxl-dcd.sh runs against the cxl_test mock and
drives the kernel's add and release paths through the mock's inject,
delete, force-delete and lose knobs.  Its 18 tests cover: the extents
the mock already holds being read when the region's dax driver binds;
untagged extents in one chain staying independent allocations; a
shared extent injected on the shareable partition; a shareable group
with a sequence gap refused; a tag reused across two Adds refused; a
misaligned extent dropping its group; a region destroyed with extents
still in it; an overlapping or re-offered extent, and a duplicate
inside one chain, dropping their group; a zero-length Release record
refused; a group accepted or refused whole, for plain and shareable
groups; two regions on one partition; a group spanning two regions
refused; a More-chained Add; the extents returned when the dax driver
unbinds and refused until it binds again; and the trace event.  The
test skips (exit 77) on a kernel whose cxl_test has no DCD support.

Library ABI
===========

Twelve symbols in a new LIBCXL_14 section:

  cxl_memdev_get_dynamic_ram_1_size
  cxl_memdev_get_dynamic_ram_1_qos_class
  cxl_memdev_is_dynamic_ram_1_shareable
  cxl_memdev_is_dynamic_ram_1_read_only
  cxl_decoder_is_dynamic_ram_capable
  cxl_decoder_create_dynamic_ram_region
  cxl_extent_get_first
  cxl_extent_get_next
  cxl_extent_get_offset
  cxl_extent_get_length
  cxl_extent_get_uuid
  cxl_extent_get_shared_extent_seq

Testing
=======

Each patch builds on its own on top of pending (v86) with meson,
without warnings.  test/cxl-dcd.sh passes against the kernel series
[1] applied on v7.4-rc7, with its cxl_test mock: 18 tests, exit 0.
The suite logs five expected refusals from the kernel (a re-offered
extent dropped, a release that names no owned extent held for retry,
an extent not in the accepted state) and nothing else.

Based on pmem/ndctl pending (v86).

GitHub branches:
  this series:
    https://github.com/anisa-su993/anisa-ndctl/tree/ndctl-part-1
  with the DAX-side daxctl support and tests on top:
    https://github.com/anisa-su993/anisa-ndctl/tree/ndctl-part-2
  kernel series this depends on:
    https://github.com/anisa-su993/anisa-linux-kernel/tree/dcd-cxl-v2

[1] <lore link of [PATCH v2 00/20] DCD CXL Series, once posted>

Ira Weiny (4):
  libcxl, cxl/region: Add dynamic_ram partition mode support
  libcxl: Add extent functionality to DC regions
  cxl/region: Add extent output to region query
  cxl/test: Add Dynamic Capacity extent tests

 Documentation/cxl/cxl-list.txt   |  29 ++
 Documentation/cxl/lib/libcxl.txt |  39 +-
 cxl/filter.h                     |   3 +
 cxl/json.c                       |  89 ++++
 cxl/json.h                       |   3 +
 cxl/lib/libcxl.c                 | 321 ++++++++++++-
 cxl/lib/libcxl.sym               |  16 +
 cxl/lib/private.h                |  16 +
 cxl/libcxl.h                     |  27 +-
 cxl/list.c                       |   3 +
 cxl/memdev.c                     |   4 +-
 cxl/region.c                     |  52 ++-
 test/cxl-dcd.sh                  | 944 +++++++++++++++++++++++++++++++++++++++
 test/meson.build                 |   2 +
 util/json.h                      |   1 +
 15 files changed, 1540 insertions(+), 9 deletions(-)

----------------------------------------------------------------------------------------------

Notes for Anisa
- [1] needs the lore link of the kernel v2 posting; post the kernel series first.
- Author: all four commits are Ira's, with your Signed-off-by (and Co-developed-by on patch 4),
  so "Ira Weiny (4)" is what format-patch --cover-letter will print.  Adjust if you want the
  patches re-authored before posting.
- The "five expected refusals" sentence is from logs/ndctl-extents-cxl-half-r22.log; drop it if
  you would rather not invite questions about dmesg noise.
- The test list is the suite's 18 top-level test functions in run order; build-and-tests.md
  counts 20 because test_driver_reload runs the tear-down and bring-up tests again.

# r17 audit: the create_dynamic_ram*_region entry dated its addition v7.4 and
# "November 2026"; the series' other new entries say v7.5 and "November, 2026".
p = "Documentation/ABI/testing/sysfs-bus-cxl"
s = open(p).read()
for old, new in (("Date:\t\tMay, 2022, January, 2023, November 2026\nKernelVersion:\tv6.0 (pmem), v6.3 (ram), v7.4 (dynamic_ram)\n",
                  "Date:\t\tMay, 2022, January, 2023, November, 2026\nKernelVersion:\tv6.0 (pmem), v6.3 (ram), v7.5 (dynamic_ram)\n"),):
    assert s.count(old) == 1, (s.count(old), old)
    s = s.replace(old, new)
open(p, "w").write(s)

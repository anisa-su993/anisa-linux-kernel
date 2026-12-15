# r20: uuid attribute commit (position 24), DAX #12.  The sysfs-bus-dax entry is
# dated like the series' sysfs-bus-cxl entries.
p = "Documentation/ABI/testing/sysfs-bus-dax"
s = open(p).read()
old = "What:\t\t/sys/bus/dax/devices/daxX.Y/uuid\nDate:\t\tJune, 2026\nKernelVersion:\tv7.3\n"
new = "What:\t\t/sys/bus/dax/devices/daxX.Y/uuid\nDate:\t\tNovember, 2026\nKernelVersion:\tv7.5\n"
assert s.count(old) == 1, s.count(old)
open(p, "w").write(s.replace(old, new))
print("applied")

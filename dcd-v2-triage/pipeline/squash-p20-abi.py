# r17 audit: the uuid ABI entry promised -EOPNOTSUPP for a write the file mode
# refuses first (the attribute is 0444 outside a DC region since this commit).
p = "Documentation/ABI/testing/sysfs-bus-dax"
s = open(p).read()
old = """		Writes are accepted only on dax devices in sparse (DCD)
		regions; writes to non-sparse devices return -EOPNOTSUPP.
"""
new = """		Writes are accepted only on dax devices in sparse (DCD)
		regions; on other devices the attribute is read-only.
"""
assert s.count(old) == 1, s.count(old)
open(p, "w").write(s.replace(old, new))

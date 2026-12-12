# A97 (Alison, cover): the extent's sysfs attribute is spelled shared_extn_seq,
# like the struct field, the trace event and the documentation.
import re
def sub(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, s.count(old), old[:60])
        s = s.replace(old, new)
    open(path, 'w').write(s)

sub('drivers/cxl/core/extent.c', [
 ("static ssize_t shared_extent_seq_show(struct device *dev,\n\t\t\t\t      struct device_attribute *attr, char *buf)\n",
  "static ssize_t shared_extn_seq_show(struct device *dev,\n\t\t\t\t    struct device_attribute *attr, char *buf)\n"),
 ("static DEVICE_ATTR_RO(shared_extent_seq);\n", "static DEVICE_ATTR_RO(shared_extn_seq);\n"),
 ("\t&dev_attr_shared_extent_seq.attr,\n", "\t&dev_attr_shared_extn_seq.attr,\n"),
 ("\tif (a == &dev_attr_shared_extent_seq.attr &&\n", "\tif (a == &dev_attr_shared_extn_seq.attr &&\n"),
])
sub('Documentation/ABI/testing/sysfs-bus-cxl', [
 ("/sys/bus/cxl/devices/dax_regionX/tag_groupX.Y/extentX.Y/shared_extent_seq\n",
  "/sys/bus/cxl/devices/dax_regionX/tag_groupX.Y/extentX.Y/shared_extn_seq\n"),
])
s = open('drivers/cxl/core/extent.c').read() + open('Documentation/ABI/testing/sysfs-bus-cxl').read()
assert 'shared_extent_seq' not in s
print("a97 ok")

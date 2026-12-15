# P21: (18) the fsdev character device refuses writable opens of read-only
# capacity, like the dax device does.
p = 'drivers/dax/fsdev.c'
s = open(p).read()
old = '''	struct dev_dax *dev_dax = dax_get_private(dax_dev);

	filp->private_data = dev_dax;

	return 0;
}
'''
new = '''	struct dev_dax *dev_dax = dax_get_private(dax_dev);

	/* The device drops writes to read-only capacity; fail loudly instead */
	if ((filp->f_mode & FMODE_WRITE) &&
	    (dev_dax->region->res.flags & IORESOURCE_DAX_READONLY))
		return -EROFS;

	filp->private_data = dev_dax;

	return 0;
}
'''
assert s.count(old) == 1
s = s.replace(old, new)
open(p, 'w').write(s)
print("p21 ok")

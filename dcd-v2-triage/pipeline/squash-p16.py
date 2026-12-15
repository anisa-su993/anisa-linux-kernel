#!/usr/bin/env python3
# P16: document the parameters and return value of dax_region_rm_resources() (W=1 kernel-doc).
p='drivers/dax/bus.c'; s=open(p).read()
old=""" * dax_region_rm_resources - atomically remove a set of dax_resources.
 *
 * Walk @devs twice under dax_region_rwsem.  First pass refuses the
"""
new=""" * dax_region_rm_resources - atomically remove a set of dax_resources.
 * @dax_region: the region the resources belong to
 * @devs: the extent devices whose dax_resources are removed
 * @n: number of entries in @devs
 *
 * Walk @devs twice under dax_region_rwsem.  First pass refuses the
"""
assert s.count(old)==1, s.count(old); s=s.replace(old,new)
old2=""" * dax_resource attached are silently skipped.
 */
int dax_region_rm_resources("""
new2=""" * dax_resource attached are silently skipped.
 *
 * Return: 0 on success, -EBUSY if any member is still claimed by a dax
 * device.
 */
int dax_region_rm_resources("""
assert s.count(old2)==1, s.count(old2); open(p,'w').write(s.replace(old2,new2))

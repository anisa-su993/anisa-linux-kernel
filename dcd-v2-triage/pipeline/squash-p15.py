#!/usr/bin/env python3
# P15: document the parameters and return value of dax_region_add_resources() (W=1 kernel-doc).
p='drivers/dax/bus.c'; s=open(p).read()
old=""" * dax_region_add_resources - atomically add a set of dax_resources.
 *
 * Hold dax_region_rwsem across the whole set so the add cannot interleave
 * with a concurrent claim (uuid_store) or removal.  On any failure, roll
 * back the resources already added in this call, leaving the region
 * unchanged.  Mirrors dax_region_rm_resources()'s all-or-none semantics.
 */
"""
new=""" * dax_region_add_resources - atomically add a set of dax_resources.
 * @dax_region: the region the resources are added to
 * @specs: one device and DPA range per resource to add
 * @n: number of entries in @specs
 * @tag: tag shared by every resource in the set, or the null uuid
 *
 * Hold dax_region_rwsem across the whole set so the add cannot interleave
 * with a concurrent claim (uuid_store) or removal.  On any failure, roll
 * back the resources already added in this call, leaving the region
 * unchanged.  Mirrors dax_region_rm_resources()'s all-or-none semantics.
 *
 * Return: 0 on success, or the error of the first resource that could not
 * be added.
 */
"""
assert s.count(old)==1, s.count(old); open(p,'w').write(s.replace(old,new))

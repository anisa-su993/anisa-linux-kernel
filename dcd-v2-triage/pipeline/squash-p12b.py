#!/usr/bin/env python3
# P12: kernel-doc -Wall wants a Return: section for cxl_process_extent_list().
p='drivers/cxl/core/mbox.c'; s=open(p).read()
old=""" * A retry of 10 is somewhat arbitrary, however, extent changes should be
 * relatively rare while bringing up a region.  So 10 should be plenty.
 */
int cxl_process_extent_list(struct cxl_dax_region *cxlr_dax)
"""
new=""" * A retry of 10 is somewhat arbitrary, however, extent changes should be
 * relatively rare while bringing up a region.  So 10 should be plenty.
 *
 * Return: 0 on success, -EAGAIN when the extent list generation changed on
 * every one of CXL_READ_EXTENT_LIST_RETRY reads, otherwise the mailbox or
 * extent-add error.
 */
int cxl_process_extent_list(struct cxl_dax_region *cxlr_dax)
"""
assert s.count(old)==1, s.count(old); open(p,'w').write(s.replace(old,new))

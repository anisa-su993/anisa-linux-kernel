#!/usr/bin/env python3
# P17: kernel-doc needs "Return:" for the return section to be recorded.
p='drivers/dax/bus.c'; s=open(p).read()
old=" * Return the amount of space allocated or -ERRNO on failure\n */\nstatic ssize_t dev_dax_resize_static("
new=" * Return: the amount of space allocated or -ERRNO on failure\n */\nstatic ssize_t dev_dax_resize_static("
assert s.count(old)==1, s.count(old); open(p,'w').write(s.replace(old,new))

# P14 (A66): the release section says the chain's response is allocated before
# any group is torn down and how a refused one is reported.
p = 'Documentation/driver-api/cxl/linux/cxl-driver.rst'
s = open(p).read()
old = '''Everything the chain gives back is sent to the device in one Release
Dynamic Capacity command, mirroring the Add response.  A list that does
not fit in one mailbox payload is sent as several commands chained with
the More flag.  A region teardown and a release chain never release the
same group twice: each waits for the other.
'''
new = '''Everything the chain gives back is sent to the device in one Release
Dynamic Capacity command, mirroring the Add response.  A list that does
not fit in one mailbox payload is sent as several commands chained with
the More flag.  The command's payload is allocated before any group is
torn down, so once the host has let capacity go the only thing that can
still fail is the device refusing the command; a refused command is
reported and recovered as described above.  A region teardown and a
release chain never release the same group twice: each waits for the
other.
'''
assert s.count(old) == 1
s = s.replace(old, new)
old = '''* `Alignment`: the extent's start and length must be aligned to
  :code:`PMD_SIZE`, the alignment the DAX region is created with.
'''
new = '''* `Alignment`: the host physical address the extent maps to, and its
  length, must be aligned to :code:`PMD_SIZE`, the alignment the DAX
  region is created with.
'''
assert s.count(old) == 1
s = s.replace(old, new)
open(p, 'w').write(s)
print("p14c ok")

# P16: stage_release_ack() takes the tag since P11; the resync's staging of
# still-listed members passes the group's.
p = 'drivers/cxl/core/mbox.c'
s = open(p).read()
old = '''		rc = stage_release_ack(&members, r);
'''
new = '''		rc = stage_release_ack(&members, r, &group->uuid);
'''
assert s.count(old) == 1
open(p, 'w').write(s.replace(old, new))
print("p16c ok")

# r21g (Anisa, 15 Dec, A88): the existing-extent scan and the failed-release
# recovery get a section of their own, "Recovering Extents", between Accepting
# and Releasing; the cross-references name it.  Paragraphs are found by their
# first line, so this applies before or after squash-p16-forced.py.
import re
p = 'Documentation/driver-api/cxl/linux/cxl-driver.rst'
s = open(p).read()
def take(s, first_line):
    m = re.search(r'^' + re.escape(first_line) + r'\n.*?\n\n', s, re.S | re.M)
    assert m and s.count(first_line) == 1, first_line
    return s[:m.start()] + s[m.end():], m.group(0)
def rep(s, old, new):
    assert s.count(old) == 1, old[:60]
    return s.replace(old, new)
s, failed = take(s, "The host does not retry a Release Dynamic Capacity command that fails.")
s, scan = take(s, "Extents the device already holds for a region, for instance after a")
failed = rep(failed, "as described below for existing extents.", "as described above.")
s = rep(s, "Releasing Extents\n-----------------\n",
        "Recovering Extents\n------------------\n\n" + scan + failed +
        "Releasing Extents\n-----------------\n")
s = rep(s, """returned all the same.  A Release Dynamic Capacity command that fails
here is reported and recovered as described above.  A region whose
memdev has already been deleted drops its groups without a Release
Dynamic Capacity command; the device counts that capacity as the host's
until the fabric manager releases it.
""", """returned all the same.  A Release Dynamic Capacity command that fails
here is reported and recovered as described under Recovering Extents.
A region whose memdev has already been deleted drops its groups without
a Release Dynamic Capacity command; the device counts that capacity as
the host's until the fabric manager releases it.
""")
s = rep(s, """still fail is the device refusing the command; a refused command is
reported and recovered as described above.  A region teardown and a
release chain never release the same group twice: each waits for the
other.
""", """still fail is the device refusing the command; a refused command is
reported and recovered as described under Recovering Extents.  A
region teardown and a release chain never release the same group
twice: each waits for the other.
""")
open(p, 'w').write(s)

# Resolve conflict markers in the file given as argv[1] by keeping the "ours" side.
import sys, re
p = sys.argv[1]
s = open(p).read()
n = s.count("<<<<<<< ")
s = re.sub(r'<<<<<<< [^\n]*\n(.*?)=======\n.*?>>>>>>> [^\n]*\n', r'\1', s, flags=re.S)
assert "<<<<<<<" not in s and ">>>>>>>" not in s
open(p, 'w').write(s)
print(f"resolved {n} conflict block(s) in {p}, ours kept")

# Like msg-replace.py, but a message without OLD passes through unchanged
# (for use as a filter-branch --msg-filter over a range).
import sys
m = sys.stdin.read()
old = open(sys.argv[1]).read().rstrip("\n")
new = open(sys.argv[2]).read().rstrip("\n")
n = m.count(old)
assert n <= 1, f"old text found {n} times"
sys.stdout.write(m.replace(old, new) if n else m)

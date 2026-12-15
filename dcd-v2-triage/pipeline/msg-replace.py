# stdin: commit message; argv[1]: file with OLD text; argv[2]: file with NEW text.
import sys
m = sys.stdin.read()
old = open(sys.argv[1]).read().rstrip("\n")
new = open(sys.argv[2]).read().rstrip("\n")
assert m.count(old) == 1, f"old text found {m.count(old)} times"
sys.stdout.write(m.replace(old, new))

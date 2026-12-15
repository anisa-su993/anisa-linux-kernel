# stdin: commit message; argv[1]: file with text to delete (exactly once)
import sys
m = sys.stdin.read(); old = open(sys.argv[1]).read()
assert m.count(old) == 1, f"found {m.count(old)} times"
sys.stdout.write(m.replace(old, '').rstrip('\n') + '\n')

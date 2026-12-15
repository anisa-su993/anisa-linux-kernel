# stdin: commit message; argv[1]: item text (without number). Appends as next
# numbered item of the "Changes:" section, adding the section when absent.
import re, sys
m = sys.stdin.read().rstrip("\n")
if not re.search(r'^Changes:$', m, re.M):
    m += "\n\n---\nChanges:"
nums = [int(x) for x in re.findall(r'^(\d+)\. ', m, re.M)]
n = (max(nums) if nums else 0) + 1
item = sys.argv[1].strip("\n")
lines = item.split("\n")
pad = " " * (len(str(n)) + 2)
out = f"{n}. {lines[0]}" + "".join("\n" + pad + l.strip() for l in lines[1:])
sys.stdout.write(m + "\n" + out + "\n")

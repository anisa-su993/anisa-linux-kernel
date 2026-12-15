# stdin: commit message; stdout: the message without its "Changes:" section (and
# the "---" separator append-item.py puts before one), trailers kept.  r20: the
# DAX half was never posted, so it carries no changelog (Anisa, 14 Dec).
import re, sys
m = sys.stdin.read()
lines = m.split("\n")
try:
    start = lines.index("Changes:")
except ValueError:
    sys.stdout.write(m)
    sys.exit(0)
end = start + 1
while end < len(lines) and not re.match(r"^[A-Z][A-Za-z-]+: \S", lines[end]):
    end += 1
if start > 0 and lines[start - 1] == "---":
    start -= 1
while start > 0 and lines[start - 1] == "":
    start -= 1
out = lines[:start] + [""] + lines[end:]
sys.stdout.write("\n".join(out))

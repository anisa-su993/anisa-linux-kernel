# stdin: commit message; stdout: the same with one space after a sentence-ending
# period (also one followed by a closing quote or bracket) inside a line.
import re, sys
m = sys.stdin.read()
sys.stdout.write(re.sub(r'(\.["\')\]]*) {2,}(?=\S)', r'\1 ', m))

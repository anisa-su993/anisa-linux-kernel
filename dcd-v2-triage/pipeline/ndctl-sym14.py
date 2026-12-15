# Move the series' libcxl symbols out of upstream's released LIBCXL_13 into a
# new LIBCXL_14 section.  Run on a checkout of each series commit that touches
# cxl/lib/libcxl.sym; idempotent.
import re
p='cxl/lib/libcxl.sym'; s=open(p).read()
up13=['cxl_decoder_is_back_invalidate_capable','cxl_decoder_is_back_invalidate']
m=re.search(r'LIBCXL_13 \{\nglobal:\n(.*?)\} LIBCXL_12;\n', s, re.S)
assert m
syms=[l.strip().rstrip(';') for l in m.group(1).splitlines() if l.strip()]
ours=[x for x in syms if x not in up13]
assert syms[:2]==up13, syms[:2]
if not ours:
    raise SystemExit(0)
sec13='LIBCXL_13 {\nglobal:\n'+''.join(f'\t{x};\n' for x in up13)+'} LIBCXL_12;\n'
sec14='\nLIBCXL_14 {\nglobal:\n'+''.join(f'\t{x};\n' for x in ours)+'} LIBCXL_13;\n'
s=s[:m.start()]+sec13+(sec14 if 'LIBCXL_14 {' not in s else '')+s[m.end():]
open(p,'w').write(s)

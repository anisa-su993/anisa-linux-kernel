import re,sys
S='/tmp/claude-0/s/907188311055/scratchpad'
def parse(p):
    out={}
    cur=None
    for l in open(p):
        m=re.match(r'=== \[(\d+)/\d+\] (\w+) (.*)',l)
        if m: cur=int(m.group(1)); out[cur]={'h':m.group(2),'s':m.group(3).strip(),'W':[]}; continue
        m=re.match(r'\s+build=(\d+) cxl_test=(\d+) warnings=(\d+) kernel-doc=(\d+) time=(\d+)s \| (.*)',l)
        if m and cur: out[cur].update(b=m.group(1),t=m.group(2),w=m.group(3),kd=m.group(4),tm=m.group(5),cp=m.group(6).strip())
        m=re.match(r'\s+W: (.*)',l)
        if m and cur: out[cur]['W'].append(m.group(1))
    return out
r21=parse(S+'/percommit-summary-squashed-r21.txt')
r20=parse(S+'/percommit-logs-squashed-r20/summary.txt')
changed={9,10,11,13,14,20,21,22,26,28}
def cp(s):
    m=re.match(r'total: (\d+) errors, (\d+) warnings, (\d+) checks, (\d+) lines checked',s or '')
    return f"{m.group(4)}/{m.group(2)}w/{m.group(1)}e/{m.group(3)}c" if m else (s or '?')
print("r21 vs r20 per-commit comparison ('*' = position changed in r21)")
print("pos hash      build cxl_t warn  kdoc  checkpatch(lines/warn/err/check)  vs r20")
unexpected=[]
for n in sorted(r21):
    a=r21[n]; b=r20.get(n)
    diff=[]
    if b:
        for k,lab in (('b','build'),('t','cxl_test'),('w','warnings'),('kd','kernel-doc')):
            if a.get(k)!=b.get(k): diff.append(f"{lab} {b.get(k)}->{a.get(k)}")
        if a.get('cp')!=b.get('cp'): diff.append(f"checkpatch {cp(b.get('cp'))}->{cp(a.get('cp'))}")
        if a['h']!=b['h']: diff.append(f"hash {b['h']}->{a['h']}")
    mark='*' if n in changed else ' '
    print(f"{n:2d}{mark} {a['h']:9} {a.get('b','?'):>5} {a.get('t','?'):>5} {a.get('w','?'):>5} {a.get('kd','?'):>5}  {cp(a.get('cp')):<32} {'same' if not diff else '; '.join(diff)}  {a['s'][:60]}")
    for w in a['W']: print("      W:",w)
    if diff and n not in changed: unexpected.append((n,diff))
print()
print("Positions expected to differ (changed in r21):", sorted(changed))
if unexpected:
    print("UNEXPECTED differences at unchanged positions:")
    for n,d in unexpected: print(f"  {n}: {'; '.join(d)}")
else:
    print("No differences at unchanged positions.")

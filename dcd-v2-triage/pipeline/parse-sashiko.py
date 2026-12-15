#!/usr/bin/env python3
"""Parse sashiko review logs into a findings markdown file + compact report.

usage: parse-sashiko.py REPO OUT.md LABEL=LOGPATH [LABEL=LOGPATH ...]
All log content is treated as data. Only read-only git commands are run.
"""
import re
import subprocess
import sys
from datetime import datetime, timezone

PROGRESS_RE = re.compile(r'^\s+\[Patch \d+\] .* \| ')
RUNNING_RE = re.compile(r'^Running review for (\d+) patches')
REVIEWING_RE = re.compile(r'^Reviewing: (\S+)')
SUM_PATCH_RE = re.compile(r'^\s*--- Patch \[(\d+)\] (.*) ---\s*$')
SUM_FINDING_RE = re.compile(r'^\s*\[(Critical|High|Medium|Low)\] (.*)$')
INL_PATCH_RE = re.compile(r'^--- Patch \[(\d+)\]: (.*) ---\s*$')
SEV_RE = re.compile(r'^\[Severity: (Critical|High|Medium|Low)\]\s*$')
TOTALS_RE = re.compile(r'^\s*Critical: (\d+)\s+High: (\d+)\s+Medium: (\d+)\s+Low: (\d+)')
EXIT_RE = re.compile(r'^SASHIKO (\w+) EXIT (\d+)')
HUNK_RE = re.compile(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)$')
DIFF_RE = re.compile(r'^diff --git a/(.*) b/(.*)$')
ELLIPSIS_RE = re.compile(r'^\[ \.\.\. \]\s*$')
TOKENS_RE = re.compile(r'^Tokens: ')


def git(repo, *args):
    try:
        return subprocess.run(['git', '-C', repo, *args], capture_output=True,
                              text=True, errors='replace', timeout=120).stdout
    except Exception as e:  # pragma: no cover
        return ''


_diff_cache = {}


def commit_diff(repo, commit):
    """Return {path: [(old_no, new_no, text, hunk_header), ...]} for a commit."""
    if commit in _diff_cache:
        return _diff_cache[commit]
    out = git(repo, 'show', '--format=', '--no-color', '--no-ext-diff', '-U3', commit)
    files = {}
    cur = None
    old = new = 0
    hunk = ''
    for line in out.split('\n'):
        m = DIFF_RE.match(line)
        if m:
            cur = m.group(2)
            files[cur] = []
            hunk = ''
            continue
        if cur is None:
            continue
        m = HUNK_RE.match(line)
        if m:
            old = int(m.group(1))
            new = int(m.group(3))
            hunk = line
            continue
        if not hunk:
            continue  # file header lines (index, ---, +++)
        if line.startswith('\\'):
            continue
        if line.startswith('+'):
            files[cur].append((None, new, line, hunk))
            new += 1
        elif line.startswith('-'):
            files[cur].append((old, None, line, hunk))
            old += 1
        elif line.startswith(' ') or line == '':
            files[cur].append((old, new, line if line else ' ', hunk))
            old += 1
            new += 1
    body = git(repo, 'show', '-s', '--format=%B', commit)
    _diff_cache[commit] = (files, body)
    return _diff_cache[commit]


_blob_cache = {}


def blob_lines(repo, rev, path):
    key = (rev, path)
    if key not in _blob_cache:
        out = git(repo, 'show', f'{rev}:{path}')
        _blob_cache[key] = out.split('\n') if out else []
    return _blob_cache[key]


FUNC_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_ \t\*]*\b([A-Za-z_][A-Za-z0-9_]*)\s*\(')
FUNC_NAME_ONLY_RE = re.compile(r'^([A-Za-z_][A-Za-z0-9_]*)\s*\(')
MACRO_DEF_RE = re.compile(r'^(DEVICE_ATTR|static DEVICE_ATTR|DEFINE_|EXPORT_SYMBOL|MODULE_|#)')


def _is_definition(lines, j):
    """Is lines[j] (column 0) the first line of a C function definition? Returns name or None."""
    l = lines[j]
    m = FUNC_NAME_ONLY_RE.match(l) or FUNC_RE.match(l)
    if not m:
        return None
    name = m.group(1)
    if name in ('if', 'for', 'while', 'switch', 'return', 'sizeof', 'else', 'do'):
        return None
    # walk to the end of the parameter list, then require an opening brace
    k = j
    while k < len(lines) and k < j + 12:
        s = lines[k].rstrip()
        if s.endswith(';'):
            return None  # prototype
        if s.endswith('{'):
            return name + '()'
        if s.endswith(')'):
            # next non-blank line must be '{'
            for q in range(k + 1, min(k + 3, len(lines))):
                if lines[q].strip():
                    return name + '()' if lines[q].startswith('{') else None
            return None
        k += 1
    return None


def enclosing_function(repo, rev, path, lineno):
    """Heuristic: nearest preceding column-0 C function definition not closed by a '}'."""
    if not (path.endswith('.c') or path.endswith('.h')) or not lineno:
        return None
    lines = blob_lines(repo, rev, path)
    if not lines or lineno > len(lines):
        return None
    i = lineno - 1
    for j in range(i, -1, -1):
        l = lines[j]
        if not l or l[0] in ' \t':
            continue
        if l.startswith('}'):
            if j < i:
                return None
            continue
        if l.startswith('{') or MACRO_DEF_RE.match(l) or l.startswith('/*') or l.startswith('*') or l.startswith('//'):
            continue
        name = _is_definition(lines, j)
        if name:
            return name
        if l.startswith(('struct ', 'enum ', 'union ', 'typedef')) and j < i:
            return None
        if l.rstrip().endswith((';', ',', '=')) and j < i:
            return None
    return None


def function_in_range(repo, rev, path, first, last):
    """A function definition whose first line lies within [first, last] (1-based)."""
    if not (path.endswith('.c') or path.endswith('.h')):
        return None
    lines = blob_lines(repo, rev, path)
    for j in range(max(first - 1, 0), min(last, len(lines))):
        l = lines[j]
        if l and l[0] not in ' \t{}' and not l.startswith(('/*', '*', '//', '#')):
            name = _is_definition(lines, j)
            if name:
                return name
    return None


HEADER_PREFIXES = ('diff --git', 'index ', '--- ', '+++ ', '@@', 'new file mode', 'deleted file mode',
                   'similarity index', 'rename ', 'old mode', 'new mode', 'Binary files')


def last_segment(anchor):
    """Split the quoted block at embedded diff/hunk headers; return (file, hunk, content_lines)."""
    file = hunk = None
    seg = []
    for l in anchor:
        dm = DIFF_RE.match(l)
        if dm:
            file = dm.group(2)
            hunk = None
            seg = []
            continue
        if HUNK_RE.match(l):
            hunk = l
            seg = []
            continue
        if l.startswith(HEADER_PREFIXES):
            continue
        seg.append(l if l != '' else ' ')
    return file, hunk, seg


def _line_ok(st, ct, k, n):
    """Quoted line k of n matches diff line st: exact, or truncated at the start (k==0),
    at the end (k==n-1), or both (single-line anchors). The diff marker (+/-/space) in
    column 0 must agree when the start is truncated."""
    if not ct.strip():
        return st.strip() == ''
    if st == ct:
        return True
    same_marker = bool(st) and bool(ct) and st[0] == ct[0]
    if n == 1:
        return same_marker and ct[1:] in st[1:]
    if k == 0:
        return same_marker and (st[1:].endswith(ct[1:]) or ct[1:] in st[1:])
    if k == n - 1:
        return st.startswith(ct)
    return False


def find_sequence(texts, content):
    """Find content as a contiguous run in texts; exact first, then tolerant of the
    tool truncating the first/last quoted line."""
    n = len(content)
    exact = [i for i in range(len(texts) - n + 1) if texts[i:i + n] == content]
    if exact:
        return exact, 'exact'
    ct = [c.rstrip() for c in content]
    st = [t.rstrip() for t in texts]
    tol = [i for i in range(len(st) - n + 1) if all(_line_ok(st[i + k], ct[k], k, n) for k in range(n))]
    if tol:
        return tol, 'truncated'
    cs = [c.strip() for c in content]
    ss = [t.strip() for t in texts]
    loose = [i for i in range(len(ss) - n + 1) if all(_line_ok(ss[i + k], cs[k], k, n) for k in range(n))]
    return loose, 'loose'


def resolve_location(repo, commit, path, hunk_hdr, anchor, body_hint):
    """Map the quoted anchor block to path:line using the commit's diff."""
    seg_file, seg_hunk, content = last_segment(anchor)
    if seg_file:
        path = seg_file
        hunk_hdr = seg_hunk
    elif seg_hunk:
        hunk_hdr = seg_hunk
    files, body = commit_diff(repo, commit) if commit else ({}, '')
    if path is None:
        if content and body and all(c.strip() in body for c in content if c.strip()):
            return 'commit message', None
        return 'commit message (quoted text not found in the diff)', None
    if not content:
        m = HUNK_RE.match(hunk_hdr or '')
        if m:
            return f'{path}:{m.group(3)} (hunk start)', hunk_hdr
        return path, hunk_hdr
    lines = files.get(path, [])
    texts = [t for (_, _, t, _) in lines]
    matches, how = find_sequence(texts, content) if lines else ([], None)
    if not matches:
        if body and all(c.strip() in body for c in content if c.strip()):
            return 'commit message', None
        if hunk_hdr:
            m = HUNK_RE.match(hunk_hdr)
            return f'{path}:{m.group(3)}.. (hunk start; quoted lines not matched in commit diff)', hunk_hdr
        return f'{path} (quoted lines not matched in commit diff)', hunk_hdr
    pick = matches[0]
    if len(matches) > 1 and hunk_hdr:
        hm = HUNK_RE.match(hunk_hdr)
        key = f'@@ -{hm.group(1)}' if hm else None
        for i in matches:
            if key and lines[i][3].startswith(key):
                pick = i
                break
    n = len(content)
    seg = lines[pick:pick + n]
    news = [nn for (_, nn, _, _) in seg if nn is not None]
    olds = [oo for (oo, _, _, _) in seg if oo is not None]
    if news:
        loc = f'{path}:{news[0]}' if news[0] == news[-1] else f'{path}:{news[0]}-{news[-1]}'
        func = (enclosing_function(repo, commit, path, news[0])
                or enclosing_function(repo, commit, path, news[-1])
                or function_in_range(repo, commit, path, news[0], news[-1]))
    else:
        loc = f'{path}:{olds[0]}-{olds[-1]} (removed lines, pre-patch numbering)'
        func = enclosing_function(repo, commit + '^', path, olds[0])
    if func:
        loc += f' (in {func})'
    if len(matches) > 1:
        loc += ' (ambiguous match; first hunk-consistent one used)'
    return loc, func



STOPWORDS = {'the', 'and', 'for', 'with', 'non', 'not', 'via', 'its', 'has', 'are', 'from', 'into',
             'per', 'that', 'this', 'when', 'after', 'before', 'one', 'can', 'but', 'any', 'all',
             'cxl', 'dax', 'mbox', 'mem', 'core', 'bus', 'test', 'region', 'docs', 'documentation',
             'says', 'say', 'does', 'still', 'then', 'than', 'only', 'never', 'without', 'left'}


def _stem(t):
    return t if len(t) < 5 else t[:max(4, len(t) - 2)]


def tokens(title):
    """Title tokens with weights; the 'subsystem:' prefix and stopwords are dropped."""
    if ': ' in title:
        pre, rest = title.split(': ', 1)
        if len(pre.split()) <= 3:
            title = rest
    toks = re.findall(r'[A-Za-z_][A-Za-z0-9_]*(?:\(\))?', title)
    out = []
    for t in toks:
        fn = t.endswith('()')
        t = t.rstrip('()')
        if len(t) < 3 or t.lower() in STOPWORDS:
            continue
        out.append((t.lower(), 3 if (fn or '_' in t) else 1))
    return out


def _hit(t, text):
    if t in text:
        return 1.0
    s = _stem(t)
    if s != t and s in text:
        return 0.75
    return 0.0


def score(title, expl, ctx='', others=(), func=None):
    """Overlap of title tokens with the explanation (full weight) and the quoted
    context/location (half weight for plain words, full weight for identifiers);
    tokens absent from every other candidate's text in the same patch/severity
    group count double; a title identifier equal to the anchor's enclosing
    function earns a bonus."""
    expl = expl.lower()
    ctx = ctx.lower()
    # the tool opens each explanation with a question that states the finding
    opening = ' '.join(expl.split('\n')[:2])
    s = 0.0
    for t, w in tokens(title):
        if w >= 3:
            h = max(_hit(t, expl), _hit(t, ctx))
        else:
            h = max(_hit(t, expl), 0.5 * _hit(t, ctx))
        if h and others and not any(_hit(t, o) for o in others):
            h *= 2
        s += w * h
        if h:
            s += w * _hit(t, opening)
        if func and w >= 3 and t == func.lower():
            s += 3
    return s


def hungarian(cost):
    """Minimum-cost assignment for a square matrix; returns column index per row."""
    n = len(cost)
    INF = float('inf')
    u = [0.0] * (n + 1)
    v = [0.0] * (n + 1)
    p = [0] * (n + 1)
    way = [0] * (n + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [INF] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = INF
            j1 = 0
            for j in range(1, n + 1):
                if not used[j]:
                    cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    assignment = [0] * n
    for j in range(1, n + 1):
        if p[j]:
            assignment[p[j] - 1] = j - 1
    return assignment


def parse_log(repo, label, path):
    with open(path, encoding='utf-8', errors='replace') as f:
        lines = f.read().split('\n')
    info = {'label': label, 'path': path, 'range': None, 'patch_count': None,
            'exit': None, 'totals': None, 'complete': False, 'other': [],
            'summary_block': [], 'summary': [], 'findings': [], 'tokens': None,
            'queue': {}}
    idx_find = idx_inline = idx_end = None
    for i, l in enumerate(lines):
        if idx_find is None:
            m = REVIEWING_RE.match(l)
            if m:
                info['range'] = m.group(1)
                continue
            m = RUNNING_RE.match(l)
            if m:
                info['patch_count'] = int(m.group(1))
                continue
            if PROGRESS_RE.match(l):
                pm = re.match(r'^\s+\[Patch (\d+)\] (.*) \| (.*)$', l)
                info['queue'][int(pm.group(1))] = (pm.group(2), pm.group(3))
                continue
            if l.startswith('Review complete'):
                info['complete'] = True
                continue
            if l.startswith('Findings:'):
                idx_find = i
                continue
            if l.startswith('Using prompts:') or not l.strip():
                continue
            m = EXIT_RE.match(l)
            if m:
                info['exit'] = int(m.group(2))
                continue
            info['other'].append((i + 1, l))
        elif idx_inline is None:
            if l.startswith('Inline Review:'):
                idx_inline = i
            else:
                m = EXIT_RE.match(l)
                if m:
                    info['exit'] = int(m.group(2))
        else:
            if TOKENS_RE.match(l):
                info['tokens'] = l
                idx_end = i
            m = EXIT_RE.match(l)
            if m:
                info['exit'] = int(m.group(2))
                if idx_end is None:
                    idx_end = i
    if idx_find is None:
        return info
    # ---- summary block ----
    stop = idx_inline if idx_inline is not None else len(lines)
    cur_patch = None
    for l in lines[idx_find + 1:stop]:
        info['summary_block'].append(l)
        m = TOTALS_RE.match(l)
        if m:
            info['totals'] = tuple(int(x) for x in m.groups())
            continue
        m = SUM_PATCH_RE.match(l)
        if m:
            cur_patch = (int(m.group(1)), m.group(2))
            continue
        m = SUM_FINDING_RE.match(l)
        if m and cur_patch:
            info['summary'].append({'patch': cur_patch[0], 'subject': cur_patch[1],
                                    'sev': m.group(1), 'title': m.group(2), 'used': False})
    while info['summary_block'] and not info['summary_block'][-1].strip():
        info['summary_block'].pop()
    if idx_inline is None:
        return info
    # ---- inline review ----
    end = idx_end if idx_end is not None else len(lines)
    body = lines[idx_inline + 1:end]
    patch = None
    commit = None
    header = []
    in_header = False
    cur_file = None
    cur_hunk = None
    blocks = []      # quoted blocks since last finding
    cur_block = None
    pending = None   # finding collecting explanation
    seq = 0

    def close_pending():
        nonlocal pending
        if pending is not None:
            while pending['explanation'] and not pending['explanation'][-1].strip():
                pending['explanation'].pop()
            info['findings'].append(pending)
            pending = None

    for l in body:
        m = INL_PATCH_RE.match(l)
        if m:
            close_pending()
            patch = (int(m.group(1)), m.group(2))
            commit = None
            header = []
            in_header = True
            cur_file = cur_hunk = None
            blocks = []
            cur_block = None
            continue
        if patch is None:
            continue
        if in_header:
            if l.startswith('> ') or l == '>' or SEV_RE.match(l) or ELLIPSIS_RE.match(l):
                in_header = False
            else:
                if l.startswith('commit ') and commit is None:
                    commit = l.split()[1]
                header.append(l)
                continue
        if l.startswith('> ') or l == '>':
            close_pending()
            q = l[2:]
            if cur_block is None:
                cur_block = {'file': cur_file, 'hunk': cur_hunk, 'lines': []}
                blocks.append(cur_block)
            dm = DIFF_RE.match(q)
            if dm:
                cur_file = dm.group(2)
                cur_hunk = None
                cur_block['file'] = cur_file
                cur_block['hunk'] = None
            hm = HUNK_RE.match(q)
            if hm:
                cur_hunk = q
                cur_block['hunk'] = cur_hunk
            cur_block['lines'].append(q)
            continue
        if ELLIPSIS_RE.match(l):
            close_pending()
            cur_block = None
            continue
        sm = SEV_RE.match(l)
        if sm:
            close_pending()
            seq += 1
            shared = False
            if not blocks and info['findings'] and info['findings'][-1]['patch'] == patch[0]:
                # marker follows the previous explanation directly: same quoted context
                blocks = info['findings'][-1]['blocks']
                shared = True
            anchor = blocks[-1] if blocks else None
            pending = {'seq': seq, 'patch': patch[0], 'subject': patch[1], 'commit': commit,
                       'sev': sm.group(1), 'blocks': blocks, 'anchor': anchor,
                       'file': (anchor['file'] if anchor else cur_file),
                       'hunk': (anchor['hunk'] if anchor else cur_hunk),
                       'shared_context': shared,
                       'explanation': [], 'title': None, 'pair_score': None}
            blocks = []
            cur_block = None
            continue
        if pending is not None:
            pending['explanation'].append(l)
            continue
        if l.strip():
            info['other'].append(('inline', l))
    close_pending()
    # ---- locations ----
    for f in info['findings']:
        anchor_lines = f['anchor']['lines'] if f['anchor'] else []
        f['location'], f['hunk_ctx'] = resolve_location(repo, f['commit'], f['file'], f['hunk'],
                                                        anchor_lines, None)
    # ---- pair titles (optimal assignment per patch/severity group) ----
    for pnum in sorted({f['patch'] for f in info['findings']} | {s['patch'] for s in info['summary']}):
        for sev in ('Critical', 'High', 'Medium', 'Low'):
            fs = [f for f in info['findings'] if f['patch'] == pnum and f['sev'] == sev]
            ss = [s for s in info['summary'] if s['patch'] == pnum and s['sev'] == sev]
            if not fs or not ss:
                continue
            fexpl = {f['seq']: '\n'.join(f['explanation']).lower() for f in fs}
            fctx = {f['seq']: ('\n'.join('\n'.join(b['lines']) for b in f['blocks']) + '\n'
                               + (f['location'] or '')).lower() for f in fs}
            n = max(len(fs), len(ss))
            cost = [[0.0] * n for _ in range(n)]
            for a, f in enumerate(fs):
                others = [fexpl[k] + '\n' + fctx[k] for k in fexpl if k != f['seq']]
                func = (f.get('hunk_ctx') or '').rstrip('()') if f.get('hunk_ctx') else None
                for b, s in enumerate(ss):
                    cost[a][b] = -score(s['title'], fexpl[f['seq']], fctx[f['seq']], others, func)
            assign = hungarian(cost)
            for a, f in enumerate(fs):
                b = assign[a]
                if b < len(ss):
                    sc = -cost[a][b]
                    if sc > 0 or (len(fs) == 1 and len(ss) == 1):
                        f['title'] = ss[b]['title']
                        f['pair_score'] = sc
                        ss[b]['used'] = True
    return info


def md_escape_code(lines):
    return '```\n' + '\n'.join(lines) + '\n```'


def main():
    repo, out = sys.argv[1], sys.argv[2]
    halves = []
    for arg in sys.argv[3:]:
        label, path = arg.split('=', 1)
        halves.append(parse_log(repo, label, path))
    md = []
    md.append('# Sashiko review r17: findings\n')
    md.append(f'Generated {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")} from the sashiko logs '
              + ', '.join(f'`{h["path"]}`' for h in halves)
              + '. All wording below is the tool\'s own; titles come from the tool\'s "Findings" '
              'summary, explanations and quoted context from its "Inline Review", in inline-review order. '
              '"Location" is derived mechanically by matching the quoted context against the commit diff.\n')
    md.append('| Half | Range | Patches | Exit code | Critical | High | Medium | Low | Findings in inline review |')
    md.append('|---|---|---|---|---|---|---|---|---|')
    for h in halves:
        t = h['totals'] or ('?', '?', '?', '?')
        md.append(f'| {h["label"]} | `{h["range"]}` | {h["patch_count"]} | {h["exit"]} | {t[0]} | {t[1]} | {t[2]} | {t[3]} | {len(h["findings"])} |')
    md.append('')
    compact = []
    for h in halves:
        md.append(f'\n## {h["label"]} half: `{h["range"]}` ({h["patch_count"]} patches, exit {h["exit"]})\n')
        if h['tokens']:
            md.append(f'Tool token line: `{h["tokens"]}`\n')
        bad = [(n, subj, st) for n, (subj, st) in sorted(h['queue'].items())
               if re.search(r'fail|error|retry|timeout|abort', st, re.I)]
        if bad:
            md.append('Patches whose last progress status reports a problem:\n')
            for n, subj, st in bad:
                md.append(f'- [Patch {n}] {subj} | {st}')
            md.append('')
        if not h['complete']:
            md.append('NOTE: the log has no "Review complete" line; the run may not have finished.\n')
        if h['other']:
            md.append('Other (non-progress) tool output lines:\n')
            md.append(md_escape_code([f'{a}: {b}' for a, b in h['other']]))
            md.append('')
        md.append('### Tool summary (verbatim)\n')
        md.append(md_escape_code(h['summary_block']))
        md.append('')
        unpaired = [s for s in h['summary'] if not s['used']]
        if unpaired:
            md.append('Summary titles with no matching inline-review entry:\n')
            for s in unpaired:
                md.append(f'- Patch [{s["patch"]}] [{s["sev"]}] {s["title"]}')
            md.append('')
        md.append('### Findings (inline-review order)\n')
        compact.append(f'{h["label"]}: exit {h["exit"]}, {h["patch_count"]} patches, '
                       f'Critical {h["totals"][0] if h["totals"] else "?"} High {h["totals"][1] if h["totals"] else "?"} '
                       f'Medium {h["totals"][2] if h["totals"] else "?"} Low {h["totals"][3] if h["totals"] else "?"}; '
                       f'{len(h["findings"])} inline entries')
        for f in h['findings']:
            title = f['title'] if f['title'] else '(no summary title paired; see explanation)'
            if f['title'] and f['pair_score'] is not None and f['pair_score'] < 3:
                title += '  [title pairing uncertain]'
            md.append(f'#### {h["label"]} #{f["seq"]}: Patch [{f["patch"]}] {f["subject"]}\n')
            md.append(f'- Severity: **{f["sev"]}**')
            md.append(f'- Title: {title}')
            md.append(f'- Commit: {f["commit"]}')
            md.append(f'- Location: {f["location"]}')
            if f['hunk']:
                md.append(f'- Hunk: `{f["hunk"]}`')
            if f.get('shared_context'):
                md.append('- Quoted context: same as the previous finding (the tool printed this '
                          'finding directly after the previous one, with no new quote):\n')
            else:
                md.append('- Quoted context (as printed by the tool):\n')
            ctx = []
            for i, b in enumerate(f['blocks']):
                if i:
                    ctx.append('[ ... ]')
                ctx.extend('> ' + x for x in b['lines'])
            md.append(md_escape_code(ctx if ctx else ['(none)']))
            md.append('\n- Explanation (verbatim):\n')
            md.append(md_escape_code(f['explanation']))
            md.append('')
            compact.append(f'  P{f["patch"]} [{f["sev"]}] {title} -- {f["location"]}')
        for s in unpaired:
            compact.append(f'  P{s["patch"]} [{s["sev"]}] {s["title"]} -- (summary only, no inline entry)')
    with open(out, 'w', encoding='utf-8') as fo:
        fo.write('\n'.join(md) + '\n')
    print('\n'.join(compact))
    # pairing diagnostics
    for h in halves:
        low = [f for f in h['findings'] if f['pair_score'] is not None and f['pair_score'] < 3]
        if low:
            print(f'[diag] {h["label"]}: low-confidence pairings: ' + ', '.join(f'#{f["seq"]}({f["pair_score"]})' for f in low))


if __name__ == '__main__':
    main()

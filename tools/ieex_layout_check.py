#!/usr/bin/env python3
"""Cross-check our Win32 struct layouts against IEexHelper's engine_structs.h.

IEexHelper (Bubb13, github.com/RedChimera/IEexHelper) ships engine_structs.h:
536 IWD2 engine structs written `#pragma pack(1)` with explicit `_0xNNNN`
padding fields, so every member offset in it is the original exe's, worked
out independently of this project. This tool has clang compute those layouts
for i386-pc-windows-msvc and compares them, member by member, with the Win32
offsets our PDB records (docs/offsets/win32-vs-linux64.tsv, produced by
tools/offset_table.py). For every disagreement it also reads the offset
comment in our own header (`/* 0246 */ LONG m_iPicked;`), which says what
the recovery author read off the exe.

Usage:
  python3 -I tools/ieex_layout_check.py IEEXHELPER_CHECKOUT [OUT_DIR]

Needs clang (any recent version) plus the MSVC STL and Windows SDK headers
(found under /mnt/c by default; override with MSVC_INCLUDE and WINSDK_INCLUDE,
the latter being the versioned Include/10.0.x directory).

Outputs (OUT_DIR defaults to docs/offsets):
  ieexhelper-vs-ours.tsv       every SIZE and OFFSET disagreement
  ieexhelper-vs-ours-first.tsv first divergent member per class, with the
                               offset our header comment gives
"""
import collections
import csv
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Two constructors in engine_structs.h use a non-dependent enable_if, which
# MSVC accepts and clang rejects. Making the condition dependent changes no
# layout.
SFINAE_FIXES = [
    ('typename = std::enable_if_t<CONSTRUCT_FLAG == CONSTRUCT::NO>>',
     'typename = std::enable_if_t<sizeof(U*) && CONSTRUCT_FLAG == CONSTRUCT::NO>>'),
    ('typename... Args, typename = std::enable_if_t<CONSTRUCT_FLAG == CONSTRUCT::YES>>',
     'typename... Args, typename = std::enable_if_t<sizeof...(Args) >= 0 && CONSTRUCT_FLAG == CONSTRUCT::YES>>'),
]


def _latest(pattern):
    hits = sorted(glob.glob(pattern))
    return hits[-1] if hits else None


def clang_layouts(ieex_dir):
    msvc = os.environ.get('MSVC_INCLUDE') or _latest(
        '/mnt/c/Program Files/Microsoft Visual Studio/*/*/VC/Tools/MSVC/*/include')
    sdk = os.environ.get('WINSDK_INCLUDE') or _latest(
        '/mnt/c/Program Files (x86)/Windows Kits/10/Include/10.*')
    if not msvc or not sdk:
        sys.exit('MSVC STL / Windows SDK headers not found; set MSVC_INCLUDE and WINSDK_INCLUDE')
    src = os.path.join(ieex_dir, 'IEexHelper')
    with tempfile.TemporaryDirectory() as tmp:
        text = open(os.path.join(src, 'engine_structs.h'), encoding='utf-8', errors='replace').read()
        for old, new in SFINAE_FIXES:
            if old not in text:
                sys.exit('engine_structs.h changed: SFINAE patch site not found: ' + old)
            text = text.replace(old, new)
        open(os.path.join(tmp, 'es.h'), 'w', encoding='utf-8').write(text)
        shutil.copy(os.path.join(src, 'logging.h'), tmp)
        shutil.copytree(os.path.join(src, 'luajit51'), os.path.join(tmp, 'luajit51'))
        os.mkdir(os.path.join(tmp, 'stub'))
        open(os.path.join(tmp, 'stub', 'ddraw.h'), 'w').write('#pragma once\n')
        names = sorted(set(re.findall(r'^struct ([A-Za-z_]\w*)$', text, re.M)))
        templates = set(re.findall(r'^template<[^\n]*>\s*\nstruct ([A-Za-z_]\w*)', text, re.M))
        with open(os.path.join(tmp, 'tu.cpp'), 'w') as f:
            f.write('#include "es.h"\n')
            for n in names:
                if n not in templates:
                    f.write(f'static_assert(sizeof({n}) > 0);\n')
        cmd = ['clang++', '-target', 'i386-pc-windows-msvc', '-fms-extensions',
               '-fms-compatibility', '-fms-compatibility-version=19.44', '-std=c++20',
               '-fdelayed-template-parsing', '-D_ALLOW_COMPILER_AND_STL_VERSION_MISMATCH',
               '-Wno-everything', '-isystem', msvc, '-isystem', os.path.join(sdk, 'ucrt'),
               '-isystem', os.path.join(sdk, 'um'), '-isystem', os.path.join(sdk, 'shared'),
               '-isystem', 'stub', '-fsyntax-only', '-Xclang', '-fdump-record-layouts', 'tu.cpp']
        p = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, errors='replace')
        errors = [l for l in p.stderr.splitlines() if ' error: ' in l]
        if errors:
            sys.exit('clang errors:\n' + '\n'.join(errors[:20]))
        return p.stdout


def parse_layouts(dump):
    """Return ({class: {path: offset}}, {class: sizeof}). Base classes appear in
    the dump as a member named `baseclass`; their members get a `Base::` path
    prefix, matching tools/offset_table.py. Nested member structs are not
    expanded."""
    layouts, sizes = {}, {}
    cur, stack = None, []
    line_re = re.compile(r'^\s*(\d+)(?::\d+-\d+)? \| (\s*)(.*)$')
    for raw in dump.splitlines():
        if raw.startswith('*** Dumping AST Record Layout'):
            cur = None
            continue
        m = re.match(r'^\s*\| \[sizeof=(\d+)', raw)
        if m:
            if cur:
                sizes.setdefault(cur, int(m.group(1)))
            continue
        m = line_re.match(raw)
        if not m:
            continue
        off, depth, rest = int(m.group(1)), len(m.group(2)) // 2, m.group(3)
        if depth == 0:
            name = re.sub(r'^(struct|class|union) ', '', rest)
            cur = None if name in layouts else name
            if cur:
                layouts[cur] = {}
            stack = []
            continue
        if cur is None:
            continue
        stack = stack[:depth - 1]
        if any(s is None for s in stack):
            stack.append(None)
            continue
        parts = rest.rsplit(' ', 1)
        if len(parts) != 2:
            stack.append(None)
            continue
        typ, name = parts
        if name == 'baseclass':
            stack.append(re.sub(r'^(struct|class|union) ', '', typ).strip() + '::')
            continue
        stack.append(None)
        if name.startswith('_0x') or name in ('vftable', 'vfptr'):
            continue
        layouts[cur][''.join(stack[:-1]) + name] = off
    return layouts, sizes


def header_comment_offsets():
    """{class: body} for every struct/class in src/*.h."""
    bodies = {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'src', '*.h'))):
        text = open(f, encoding='utf-8', errors='replace').read()
        for m in re.finditer(r'^(?:struct|class)\s+(\w+)[^;{]*\{(.*?)^\};', text, re.S | re.M):
            bodies.setdefault(m.group(1), (os.path.basename(f), m.group(2)))
    return bodies


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    ieex_dir = sys.argv[1]
    out_dir = sys.argv[2] if len(sys.argv) == 3 else os.path.join(ROOT, 'docs', 'offsets')
    bubb, bsize = parse_layouts(clang_layouts(ieex_dir))

    ours = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(ROOT, 'docs', 'offsets', 'win32-vs-linux64.tsv')), delimiter='\t'):
        if r['win32_off']:
            ours[r['class']][r['member']] = int(r['win32_off'], 16)
    osize = {k: v['win32_size'] for k, v in json.load(
        open(os.path.join(ROOT, 'docs', 'offsets', 'win32-vs-linux64-classes.json'))).items()}

    rows, first, stats = [], {}, collections.Counter()
    common = sorted(set(bubb) & set(osize))
    for c in common:
        b, o = bsize.get(c), osize[c]
        # engine_structs.h is pack(1), so its sizeof is not rounded up to the
        # struct's alignment; a difference inside that rounding is not a finding.
        if b is not None and not (b <= o <= (b + 3) // 4 * 4):
            rows.append(('SIZE', c, '', b, o))
            stats['size'] += 1
        bl, ol = collections.defaultdict(list), collections.defaultdict(list)
        for p in bubb[c]:
            bl[p.split('::')[-1]].append(p)
        for p in ours[c]:
            ol[p.split('::')[-1]].append(p)
        for p, boff in bubb[c].items():
            leaf = p.split('::')[-1]
            if p in ours[c]:
                oo = ours[c][p]
            elif len(bl[leaf]) == 1 and len(ol[leaf]) == 1:
                oo = ours[c][ol[leaf][0]]
            else:
                stats['unmatched_names'] += 1
                continue
            stats['matched_members'] += 1
            if oo != boff:
                rows.append(('OFFSET', c, p, boff, oo))
                stats['offset'] += 1
                if c not in first or boff < first[c][1]:
                    first[c] = (p, boff, oo)

    bodies = header_comment_offsets()
    with open(os.path.join(out_dir, 'ieexhelper-vs-ours.tsv'), 'w') as f:
        f.write('kind\tclass\tmember\tieexhelper_win32\tours_win32\tdelta\n')
        for kind, c, m, b, o in rows:
            f.write(f'{kind}\t{c}\t{m}\t{b:#x}\t{o:#x}\t{o - b:+d}\n')
    with open(os.path.join(out_dir, 'ieexhelper-vs-ours-first.tsv'), 'w') as f:
        f.write('class\tfirst_divergent_member\tieexhelper_win32\tours_win32\tour_header_comment\theader\n')
        for c, (p, b, o) in sorted(first.items(), key=lambda kv: kv[1][1]):
            leaf = p.split('::')[-1]
            owner = p.split('::')[-2] if '::' in p else c
            hfile, body = bodies.get(owner, ('', ''))
            cm = re.search(r'/\*\s*([0-9A-Fa-f]{2,5})\s*\*/[^\n;]*\b' + re.escape(leaf) + r'\b', body)
            ann = f'{int(cm.group(1), 16):#x}' if cm else ''
            stats['comment_agrees_with_ieexhelper' if cm and int(cm.group(1), 16) == b else
                  'comment_agrees_with_ours' if cm and int(cm.group(1), 16) == o else
                  'comment_other_or_missing'] += 1
            f.write(f'{c}\t{p}\t{b:#x}\t{o:#x}\t{ann}\t{hfile}\n')
    stats['ieexhelper_records'] = len(bubb)
    stats['classes_compared'] = len(common)
    stats['classes_with_offset_drift'] = len(first)
    print(json.dumps(dict(stats), indent=1, sort_keys=True))


if __name__ == '__main__':
    main()

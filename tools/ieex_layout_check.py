#!/usr/bin/env python3
"""Cross-check our Win32 struct layouts against IEexHelper's engine_structs.h.

IEexHelper (Bubb13, github.com/RedChimera/IEexHelper) ships engine_structs.h:
536 IWD2 engine structs written `#pragma pack(1)` with explicit `_0xNNNN`
padding fields, so every member offset in it is the original exe's, worked
out independently of this project. This tool has clang compute those layouts
for i386-pc-windows-msvc and compares them with the layouts MSVC stored in our
Win32 build's PDB, in two ways:

  by name      members whose names match (the first run's method), and
  by boundary  names aside: per class, every member START on one side must
               be a member start on the other side too, or fall in a region
               the other side leaves unknown (IEexHelper's `_0x` padding).
               A start that falls strictly inside the other side's scalar
               member, or in our alignment padding, is a drift candidate.

Structs are paired by name, then through ALIASES (IEexHelper spells MFC
templates CPtrList_X, CResHelper_X, ...; some engine classes have different
names on the two sides). Structs left unpaired are listed with the reason.
For every candidate the tool also reads the offset comment in our own header
(`/* 0246 */ LONG m_iPicked;`), the recovery author's reading of the exe.

Usage:
  python3 -I tools/ieex_layout_check.py IEEXHELPER_CHECKOUT PDB_X86 [OUT_DIR]

PDB_X86 is the Win32 RelWithDebInfo iwd2r.pdb (see docs/offsets/README.md).
Needs clang (any recent version) plus the MSVC STL and Windows SDK headers
(found under /mnt/c by default; override with MSVC_INCLUDE and WINSDK_INCLUDE,
the latter being the versioned Include/10.0.x directory).

Outputs (OUT_DIR defaults to docs/offsets):
  ieexhelper-vs-ours.tsv        by name: every SIZE and OFFSET disagreement
  ieexhelper-vs-ours-first.tsv  by name: first divergent member per class,
                                with the offset our header comment gives
  ieexhelper-pairs.tsv          every IEexHelper struct: its pair (or why it
                                has none), sizes, boundaries compared and
                                matched, candidates, first candidate
  ieexhelper-boundaries.tsv     by boundary: every drift candidate
"""
import bisect
import collections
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

# IEexHelper struct -> our PDB type, where the names differ. Each entry was
# found by containment (the two parents hold the struct at the same offset:
# the parent and member are cited) and checked against both layouts.
ALIASES = {
    # MFC templates: IEexHelper spells one struct per instantiation.
    'CPtrList_CAIAction': 'CTypedPtrList<CPtrList,CAIAction *>',            # CAIResponse +0x08
    'CPtrList_CAIConditionResponse': 'CTypedPtrList<CPtrList,CAIConditionResponse *>',  # CAIScript
    'CPtrList_CAITrigger': 'CTypedPtrList<CPtrList,CAITrigger *>',          # CAICondition
    'CPtrList_CBlood': 'CTypedPtrList<CPtrList,CBlood *>',
    'CPtrList_CButtonData': 'CTypedPtrList<CPtrList,CButtonData *>',
    'CPtrList_CDisplayString': 'CTypedPtrList<CPtrList,CDisplayString *>',
    'CPtrList_CGameEffect': 'CTypedPtrList<CPtrList,CGameEffect *>',
    'CPtrList_CMemINIValue': 'CTypedPtrList<CPtrList,CMemINIValue *>',
    'CPtrList_CMessage': 'CTypedPtrList<CPtrList,CMessage *>',
    'CPtrList_CPersistantEffect': 'CTypedPtrList<CPtrList,CPersistantEffect *>',
    'CPtrList_CScreenStoreItem': 'CTypedPtrList<CPtrList,CScreenStoreItem *>',
    'CPtrList_CSpawn': 'CTypedPtrList<CPtrList,CSpawn *>',
    'CPtrList_CStoreFileItem': 'CTypedPtrList<CPtrList,CStoreFileItem *>',
    'CPtrList_CUIControlBase': 'CTypedPtrList<CPtrList,CUIControlBase *>',
    'CPtrList_CUIPanel': 'CTypedPtrList<CPtrList,CUIPanel *>',
    'CPtrList_Int': 'CTypedPtrList<CPtrList,int *>',
    'CPtrList_BifKeyThing': 'CTypedPtrList<CPtrList,CResCache::Entry *>',   # CResCache
    'CPtrList_CSpawnList': 'CTypedPtrList<CPtrList,void *>',
    'CPtrList_CAIObjectType': 'CImmunitiesAIType',          # CDerivedStats +0x1C0
    'CPersistantEffectList': 'CTypedPtrList<CPtrList,CPersistantEffect *>',
    'CPtrList_CBaldurEngine': 'CObList',                    # CChitin engine list
    'CPtrList_CRes': 'CObList',                             # CDimm res lists
    'CPtrList_CSoundImp': 'CObList',                        # CSoundMixer lists
    'CPtrList_CVoice': 'CObList',
    'CObArray_CSoundChannel': 'CObArray',                   # CSoundMixer +0x0
    'CPtrArray_CGameDialogEntry': 'CTypedPtrArray<CPtrArray,CGameDialogEntry *>',
    'CPtrArray_CGameDialogReply': 'CTypedPtrArray<CPtrArray,CGameDialogReply *>',
    'CNode': 'CList<void *,void *>::CNode',
    'CNode_CAIAction': 'CList<void *,void *>::CNode',
    'CNode_CAIObjectType': 'CList<void *,void *>::CNode',
    'CNode_CMessage': 'CList<void *,void *>::CNode',
    'CNode_CSoundImp': 'CList<CObject *,CObject *>::CNode',
    **{f'CPtrList_{t}_CNode': 'CList<void *,void *>::CNode' for t in (
        'BifKeyThing', 'CAIConditionResponse', 'CAITrigger', 'CBlood', 'CButtonData',
        'CDisplayString', 'CGameEffect', 'CGameSprite', 'CMemINIValue', 'CPersistantEffect',
        'CScreenStoreItem', 'CSpawn', 'CSpawnList', 'CStoreFileItem', 'CUIControlBase',
        'CUIPanel', 'Int')},
    **{f'CPtrList_{t}_CNode': 'CList<CObject *,CObject *>::CNode' for t in (
        'CBaldurEngine', 'CRes', 'CVoice')},
    'CResHelper_CResBAH': 'CResHelper<CResCellHeader,1100>',
    'CResHelper_CResBAM': 'CResHelper<CResCell,1000>',
    'CResHelper_CResBitmap': 'CResHelper<CResBitmap,1>',
    'CResHelper_CResCRE': 'CResHelper<CResCRE,1009>',
    'CResHelper_CResItem': 'CResHelper<CResItem,1005>',
    'CResHelper_CResMosaic': 'CResHelper<CResMosaic,1004>',
    'CResHelper_CResSpell': 'CResHelper<CResSpell,1006>',
    'CResHelper_CResWave': 'CResHelper<CResWave,4>',
    # Engine classes our recovery names differently.
    'CResBAH': 'CResCellHeader',                            # CResHelper<..,1100> +0x0 pRes
    'CResBAM': 'CResCell',                                  # CVidCell resource
    'CResourceManager': 'CDimm',                            # CChitin m_cDimm
    'CResourceManagerBIFEntry': 'CResFile',
    'CResourceManagerUnknown5': 'CDimmKeyTable',
    'CResourceManagerUnknown5HashEntry': 'CDimmKeyTableEntry',
    'CRes_UnknownSubstruct2': 'CCriticalSection',           # CDimm critical sections
    'CSoundImp': 'CSound',
    'CScreenSpell': 'CScreenSpellbook',                     # CBaldurChitin m_pEngineSpell
    'CButtonArray': 'CInfButtonArray',                      # CScreenWorld/CInfGame button bar
    'CResRefArray': 'CSpellResRefList',
    'CPersistantEffectListRegenerated': 'CRegeneratedPersistantEffectList',  # CDerivedStats
    'CPersistantEffectUnknown': 'CPersistantEffect',
    'CProjectile_CGameObject': 'CGameObject',
    'CSpellListArray': 'CGameSpriteSpellList',              # CGameSprite spell lists
    'RedBlackTree': 'CDamageReductionList',
    'CircularLinkedList': 'std::list<CMessage *,std::allocator<CMessage *> >',
    'UnknownConnectionStruct': 'GUID',
    'WAV_Header': 'WAVEFORMATEX',
    'st_tiledef': 'TileDefinition',
    '_EdgeDescription': 'CVidPolyEdge',
    'CVideoUnknownSub': 'CVidBlitter',                      # CVideo +0x8
    'CUnknownOptionsThing': 'CVidFont',                     # CScreenOptions +0x490
    'bifHeader_st': 'biffHeader_st',
    'bifFileEntry_st': 'biffVarTableEntry_st',
    'bifTilesetEntry_st': 'biffFixedTableEntry_st',
    'BAHFileFormatHeader': 'bamHeader_st',
    'CAbilityData': 'CButtonData',                          # CGameSprite m_quickWeapons[8]
    'UnknownSpellStructType': 'CGroupedSpellList',          # CInfGame m_spellsByClass[7]
    'CSpellListCasterType': 'CGameSpriteGroupedSpellList',  # CGameSprite m_spells.m_spellsByClass[7]
}

# Why an IEexHelper struct has no counterpart. Patterns are tried in order.
UNPAIRED = [
    (r'_VFTable$|_vftable$', 'vtable layout, not a data struct'),
    (r'^(Array|EngineVal|Pointer|Primitive|VoidPointer|CharString|ConstCharString|'
     r'UnmappedUserType|hasDestruct|StringContainer)$', 'IEexHelper helper template/type'),
    (r'^CUIControlButton|^CPersistantEffect|^CGameEffect', "derived class in Bart's lane; "
     'pairing it needs the vtable the ctor stores'),
    (r'^CProjectile', 'derived projectile class (GLM lane); pairing needs the ctor vtable'),
    (r'^(CMapStringToString_CAssoc|CPlex|CFixedAlloc)$',
     'MFC internals; compat/ replaces CMapStringToString with std::unordered_map'),
    (r'^(RedBlackNode|RedBlackTree_Sub1|UnknownContainer4|UnknownContainerRetVal|'
     r'CircularLinkedListNode|CSpellListArray_Entry)$',
     'VC6 STL node; ours uses the modern std:: container'),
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
        return p.stdout, names


# -- IEexHelper side: clang's record dump as a tree ---------------------------

_DUMP_LINE = re.compile(r'^\s*(\d+)(?::(\d+)-(\d+))? \| (\s*)(.*)$')
_DIMS = re.compile(r'\[(\d+)\]')


def parse_tree(dump):
    """{record: node}; a node is {name, type, off, bits, base, union, size,
    children}. Offsets are absolute within the dumped record. engine_structs.h
    is pack(1) with explicit padding, so a member's size is the distance to
    the next sibling (the parent's end for the last one)."""
    recs, cur, stack = {}, None, []
    for raw in dump.splitlines():
        if raw.startswith('*** Dumping AST Record Layout'):
            cur = None
            continue
        m = re.match(r'^\s*\| \[sizeof=(\d+)', raw)
        if m:
            if cur is not None and cur['size'] is None:
                cur['size'] = int(m.group(1))
            continue
        m = _DUMP_LINE.match(raw)
        if not m:
            continue
        off, depth, rest = int(m.group(1)), len(m.group(4)) // 2, m.group(5)
        if depth == 0:
            name = re.sub(r'^(struct|class|union) ', '', rest)
            cur = None if name in recs else dict(
                name=name, type=name, off=0, bits=False, base=False,
                union=rest.startswith('union '), size=None, children=[])
            if cur:
                recs[name] = cur
                stack = [cur]
            continue
        if cur is None:
            continue
        stack = stack[:depth]
        rest = rest.replace(' (empty)', '').replace(' (primary base)', '')
        typ, _, nm = rest.rpartition(' ')
        base = nm in ('baseclass', 'base') and typ.startswith(('struct ', 'class '))
        if base:
            nm = re.sub(r'^(struct|class) ', '', typ).strip()
        node = dict(name=nm, type=typ, off=off, bits=m.group(2) is not None, base=base,
                    union=typ.startswith('union '), size=None, children=[])
        stack[-1]['children'].append(node)
        stack.append(node)

    def sizes(n):
        ch = n['children']
        for i, c in enumerate(ch):
            nxt = [d['off'] for d in ch[i + 1:] if d['off'] > c['off']]
            c['size'] = (nxt[0] if nxt and not n['union'] else n['off'] + n['size']) - c['off']
            sizes(c)
    for r in recs.values():
        if r['size'] is not None:
            sizes(r)
    return recs


def ieex_atoms(node, prefix='', groups=()):
    """[(off, size, path, kind, elem_size, groups)]: the leaves, nested
    structs and bases expanded. kind: pad (IEexHelper's `_0x` or `paddingN`
    filler, i.e. unknown), scalar, array, union, bits. groups: the
    (start, end) of every nested struct holding the leaf."""
    out = []
    for c in node['children']:
        if c['children'] and not c['union']:
            g = groups if c['base'] else groups + ((c['off'], c['off'] + c['size']),)
            out += ieex_atoms(c, prefix + c['name'] + ('::' if c['base'] else '.'), g)
            continue
        if c['base']:
            continue
        kind, elem = 'scalar', None
        if c['name'].startswith('_0x') or re.match(r'padding\d*$', c['name']):
            kind = 'pad'
        elif c['union']:
            kind = 'union'
        elif c['bits']:
            kind = 'bits'
        elif _DIMS.search(c['type']):
            n = 1
            for d in _DIMS.findall(c['type']):
                n *= int(d)
            kind, elem = 'array', (c['size'] // n if n else None)
        out.append((c['off'], c['size'], prefix + c['name'], kind, elem, groups))
    return out


def ieex_by_name(node, prefix=''):
    """{path: offset} of the named members, bases prefixed `Base::` and
    nested structs NOT expanded (the first run's name comparison)."""
    out = {}
    for c in node['children']:
        if c['base']:
            out.update(ieex_by_name(c, prefix + c['name'] + '::'))
        elif not c['name'].startswith('_0x') and c['name'] not in ('vftable', 'vfptr'):
            out[prefix + c['name']] = c['off']
    return out


# -- our side: the Win32 PDB ---------------------------------------------------

def load_pdb(pdb_path):
    """{type name: {size, union, vfptr, bases: [(name, off)], members:
    [(name, off, size, type name, udt name, elem udt/size, bit_len)]}}.
    A type the incremental linker recorded several times keeps its last
    record (the stale ones have lower type indices; tools/emu/layout.py)."""
    sys.path.insert(0, os.path.join(ROOT, 'third_party'))
    from ie_pdb2linux.msf import MsfFile
    from ie_pdb2linux.tpi import TypeStream
    from ie_pdb2linux.model import Model, Udt, Pointer, Prim, Array, Enum, MemberPointer

    def tsize(t):
        if isinstance(t, Pointer):
            return 4
        if isinstance(t, (MemberPointer, Prim, Udt)):
            return t.win_size
        if isinstance(t, Array):
            return t.win_bytes
        if isinstance(t, Enum):
            return tsize(t.underlying) if t.underlying else 4
        return None

    def tname(t):
        if isinstance(t, Pointer):
            return tname(t.target) + '*'
        if isinstance(t, Array):
            es = tsize(t.elem) or 1
            return '%s[%d]' % (tname(t.elem), t.win_bytes // es)
        return getattr(t, 'name', type(t).__name__)

    with open(pdb_path, 'rb') as f:
        model = Model(TypeStream(MsfFile(f.read()).stream(2)))
    out = {}
    for u in model.udts:
        if u.incomplete:
            continue
        mem = []
        for m in u.members:
            t = m.type
            elem = None
            if isinstance(t, Array):
                elem = tsize(t.elem)
            mem.append((m.name, m.win_offset, tsize(t), tname(t),
                        t.name if isinstance(t, Udt) else None, elem, m.bit_len))
        out[u.name] = dict(size=u.win_size, union=u.is_union, vfptr=u.own_vfptr,
                           bases=[(b.type.name, b.win_offset) for b in u.bases
                                  if not b.virtual and isinstance(b.type, Udt)],
                           members=mem)
    return out


def our_atoms(pdb, name, prefix='', base=0, seen=()):
    """Leaves of our type: (off, size, path, kind, elem_size, owner class,
    top-level member, its offset in the owner, groups); the owner and member
    locate the header comment (the third witness)."""
    u = pdb.get(name)
    if u is None or name in seen:
        return []
    seen += (name,)
    out = []
    for bn, bo in u['bases']:
        out += our_atoms(pdb, bn, prefix + bn.replace(' ', '') + '::', base + bo, seen)
    if u['vfptr'] and not any(a[0] == base for a in out):
        out.insert(0, (base, 4, prefix + '__vfptr', 'scalar', None, name, None, 0, ()))
    bit_seen = set()
    for nm, off, size, tn, udt, elem, bits in u['members']:
        o = base + off
        if bits:
            if o not in bit_seen:
                bit_seen.add(o)
                out.append((o, size, prefix + nm, 'bits', None, name, nm, off, ()))
            continue
        sub = pdb.get(udt) if udt else None
        if sub and not sub['union'] and not udt.startswith('std::') \
                and (sub['members'] or sub['bases']):
            for a in our_atoms(pdb, udt, prefix + nm + '.', o, seen):
                out.append(a[:5] + (name, nm, off, ((o, o + size),) + a[8]))
            continue
        kind = 'union' if sub and sub['union'] else 'std' if udt and udt.startswith('std::') \
            else 'array' if elem else 'scalar'
        out.append((o, size, prefix + nm, kind, elem, name, nm, off, ()))
    return out


def our_by_name(pdb, name, prefix='', base=0, seen=()):
    u = pdb.get(name)
    if u is None or name in seen:
        return {}
    out = {}
    for bn, bo in u['bases']:
        out.update(our_by_name(pdb, bn, prefix + bn.replace(' ', '') + '::', base + bo,
                               seen + (name,)))
    for nm, off, *_ in u['members']:
        out[prefix + nm] = base + off
    return out


# -- our header comments: the third witness -----------------------------------

def header_comments():
    """{class: (header file, {member: commented offset})}. The comment is
    relative to the class that declares the member."""
    out = {}
    decl = re.compile(r'/\*\s*(?:0[xX])?([0-9A-Fa-f]{2,5})\s*\*/\s*([^;{}()]+?)'
                      r'\b([A-Za-z_]\w*)\s*(?:\[[^\]]*\]\s*)*(?:=[^;]*)?;')
    for f in sorted(glob.glob(os.path.join(ROOT, 'src', '*.h'))):
        text = open(f, encoding='utf-8', errors='replace').read()
        for m in re.finditer(r'^(?:struct|class)\s+(\w+)[^;{]*\{(.*?)^\};', text, re.S | re.M):
            ms = {d.group(3): int(d.group(1), 16) for d in decl.finditer(m.group(2))}
            out.setdefault(m.group(1), (os.path.basename(f), ms))
    return out


# -- comparison ----------------------------------------------------------------

def unpaired_reason(name):
    for pat, why in UNPAIRED:
        if re.search(pat, name):
            return why
    return 'no counterpart found'


def covering(index, starts, off):
    """The atom of `index` (sorted by start) that covers off, or None."""
    i = bisect.bisect_right(starts, off) - 1
    while i >= 0:
        a = index[i]
        if a[0] <= off < a[0] + max(a[1] or 0, 1):
            return a
        if a[0] + 64 * 1024 < off:
            break
        i -= 1
    return None


def soft(a, off, other=None):
    """off is a start inside atom a that is a typing difference, not a
    layout one: at an element boundary of an array, inside a union or std::
    container, or `other` (the atom starting at off) sits in a nested struct
    exactly as wide as a (a DWORD on one side, an RGBQUAD on the other)."""
    if a[3] in ('union', 'std'):
        return True
    if other is not None and (a[0], a[0] + (a[1] or 0)) in other[-1]:
        return True
    return bool(a[3] == 'array' and a[4] and (off - a[0]) % a[4] == 0)


def boundary_compare(ia, oa, isize, osize):
    """Candidates [(kind, off, ieex atom, our atom)] and (compared, matched).

    SPAN  an IEexHelper member starts strictly inside our member
    GAP   an IEexHelper member starts in our alignment padding (our atom
          reported is the next member after the gap)
    RSPAN one of our members starts strictly inside an IEexHelper member
    """
    o_sorted = sorted(oa, key=lambda a: a[0])
    o_starts = [a[0] for a in o_sorted]
    i_sorted = sorted(ia, key=lambda a: a[0])
    i_starts = [a[0] for a in i_sorted]
    o_set, cands, compared, matched = set(o_starts), [], 0, 0
    limit = min(isize, osize)
    for a in i_sorted:
        if a[3] == 'pad' or a[0] >= limit or not a[1]:
            continue
        compared += 1
        if a[0] in o_set:
            matched += 1
            continue
        c = covering(o_sorted, o_starts, a[0])
        if c is None:
            # report the member after the gap: the one that moved
            j = bisect.bisect_right(o_starts, a[0])
            cands.append(('GAP', a[0], a, o_sorted[j] if j < len(o_sorted) else None))
        elif not soft(c, a[0], a):
            cands.append(('SPAN', a[0], a, c))
        else:
            matched += 1
    i_set = set(i_starts)
    for b in o_sorted:
        if b[0] >= limit or not b[1] or b[0] in i_set:
            continue
        c = covering(i_sorted, i_starts, b[0])
        if c is None or c[3] == 'pad' or soft(c, b[0], b):
            continue
        cands.append(('RSPAN', b[0], c, b))
    cands.sort(key=lambda c: (c[1], c[0]))
    return cands, compared, matched


def fmt_atom(a):
    if a is None:
        return '', ''
    return a[2], '%#x+%#x' % (a[0], a[1] or 0)


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    ieex_dir, pdb_path = sys.argv[1:3]
    out_dir = sys.argv[3] if len(sys.argv) == 4 else os.path.join(ROOT, 'docs', 'offsets')
    os.makedirs(out_dir, exist_ok=True)
    dump, names = clang_layouts(ieex_dir)
    tree = parse_tree(dump)
    pdb = load_pdb(pdb_path)
    comments = header_comments()
    stats = collections.Counter()

    pairs = {}
    for n in names:
        if n in pdb and n not in ALIASES:
            pairs[n] = (n, 'exact')
        elif ALIASES.get(n) in pdb:
            pairs[n] = (ALIASES[n], 'alias')

    def witness(oatom):
        """(comment offset, header) of our top-level member holding oatom."""
        if oatom is None or len(oatom) < 8 or oatom[6] is None:
            return '', ''
        hfile, ms = comments.get(oatom[5], ('', {}))
        c = ms.get(oatom[6])
        return (('%#x' % c) if c is not None else ''), hfile

    name_rows, first = [], {}
    pair_rows, cand_rows = [], []
    for n in names:
        rec = tree.get(n)
        if n not in pairs or rec is None or rec['size'] is None:
            why = unpaired_reason(n) if rec is not None else 'template, not laid out by clang'
            pair_rows.append((n, '', 'none', why, rec['size'] if rec else None, None,
                              0, 0, 0, ''))
            stats['unpaired'] += 1
            continue
        o, how = pairs[n]
        stats['paired_' + how] += 1
        isize, osize = rec['size'], pdb[o]['size']
        if not (isize <= osize <= (isize + 3) // 4 * 4):
            name_rows.append(('SIZE', n, o, '', isize, osize))
        # by name
        bn, on = ieex_by_name(rec), our_by_name(pdb, o)
        bl, ol = collections.defaultdict(list), collections.defaultdict(list)
        for p in bn:
            bl[p.split('::')[-1]].append(p)
        for p in on:
            ol[p.split('::')[-1]].append(p)
        for p, boff in bn.items():
            leaf = p.split('::')[-1]
            if p in on:
                oo = on[p]
            elif len(bl[leaf]) == 1 and len(ol[leaf]) == 1:
                oo = on[ol[leaf][0]]
            else:
                stats['name_unmatched_members'] += 1
                continue
            stats['name_matched_members'] += 1
            if oo != boff:
                name_rows.append(('OFFSET', n, o, p, boff, oo))
                if n not in first or boff < first[n][1]:
                    first[n] = (p, boff, oo)
        # by boundary
        ia, oa = ieex_atoms(rec), our_atoms(pdb, o)
        cands, compared, matched = boundary_compare(ia, oa, isize, osize)
        stats['boundary_ieex_members_compared'] += compared
        stats['boundary_ieex_members_matched'] += matched
        stats['boundary_candidates'] += len(cands)
        stats['classes_with_candidates'] += bool(cands)
        for kind, off, a, b in cands:
            cm, hfile = witness(b)
            own = ('%#x' % b[7]) if b is not None and len(b) > 7 else ''
            cand_rows.append((n, o, kind, off, *fmt_atom(a), *fmt_atom(b), own, cm, hfile))
        fc = ('%s %#x' % (cands[0][0], cands[0][1])) if cands else ''
        pair_rows.append((n, o, how, '', isize, osize, compared, matched, len(cands), fc))

    with open(os.path.join(out_dir, 'ieexhelper-vs-ours.tsv'), 'w') as f:
        f.write('kind\tclass\tours_class\tmember\tieexhelper_win32\tours_win32\tdelta\n')
        for kind, c, o, m, b, oo in name_rows:
            f.write(f'{kind}\t{c}\t{o}\t{m}\t{b:#x}\t{oo:#x}\t{oo - b:+d}\n')
    with open(os.path.join(out_dir, 'ieexhelper-vs-ours-first.tsv'), 'w') as f:
        f.write('class\tfirst_divergent_member\tieexhelper_win32\tours_win32\t'
                'our_header_comment\theader\n')
        for c, (p, b, o) in sorted(first.items(), key=lambda kv: kv[1][1]):
            leaf = p.split('::')[-1]
            owner = p.split('::')[-2] if '::' in p else pairs[c][0]
            hfile, ms = comments.get(owner, ('', {}))
            cm = ms.get(leaf)
            stats['first_comment_agrees_with_ieexhelper' if cm == b else
                  'first_comment_agrees_with_ours' if cm == o else
                  'first_comment_other_or_missing'] += 1
            f.write(f'{c}\t{p}\t{b:#x}\t{o:#x}\t{"" if cm is None else hex(cm)}\t{hfile}\n')
    with open(os.path.join(out_dir, 'ieexhelper-pairs.tsv'), 'w') as f:
        f.write('ieexhelper\tours\tpairing\tunpaired_reason\tieexhelper_size\tours_size\t'
                'ieexhelper_members_compared\tstarts_matched\tcandidates\tfirst_candidate\n')
        for r in pair_rows:
            f.write('\t'.join('' if v is None else ('%#x' % v if i in (4, 5) else str(v))
                              for i, v in enumerate(r)) + '\n')
    with open(os.path.join(out_dir, 'ieexhelper-boundaries.tsv'), 'w') as f:
        f.write('ieexhelper\tours\tkind\toffset\tieexhelper_member\tieexhelper_span\t'
                'ours_member\tours_span\tours_member_off_in_owner\tour_header_comment\theader\n')
        for r in cand_rows:
            f.write('\t'.join(('%#x' % v) if i == 3 else str(v) for i, v in enumerate(r)) + '\n')
    stats['ieexhelper_structs'] = len(names)
    stats['classes_with_name_drift'] = len(first)
    stats['name_offset_rows'] = sum(1 for r in name_rows if r[0] == 'OFFSET')
    stats['size_rows'] = sum(1 for r in name_rows if r[0] == 'SIZE')
    print(json.dumps(dict(stats), indent=1, sort_keys=True))


if __name__ == '__main__':
    main()

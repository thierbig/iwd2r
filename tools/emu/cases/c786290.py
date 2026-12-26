"""0x786290 CDimm::GetElementInDirectoryList(int nIndex, CString& sDirName)
-- index into m_lDirectories and hand back the alias-resolved name.

exe 0x786290 (ret 8, BOOL, ~256 bytes); ours src/CDimm.cpp `// 0x786290`
(GetElementInDirectoryList, 0x4b7560 in the build).  The body is pure
walk-and-copy control flow:  head load `mov eax,[ecx+0x27C]` (m_lDirectories
base 0x278 + CList<CString,CString>::m_pNodeHead at +4 -- ours live-checked
via layout.nested_offset), the `while (pos != NULL && nIndex > 0)` loop
(nIndex re-read from the arg slot each pass, node advance `mov eax,[eax]`
= pNext at node+0), the `je` fail path on a NULL head, the found path
`add eax,8` (CNode::data at node+8), three CString::operator= copies
(entry -> v1, resolve-miss v1 -> v2, v2 -> *sDirName), the
g_pChitin->lAliases.ResolveFileName call (this = [g_pChitin]+0x1916 on
both sides), the BOOL tail (TRUE found / FALSE fail), and two stack
CString dtors.

Honest data: the m_lDirectories chain is a case-owned CNode fixture
(pNext@0, pPrev@4, CString m_pchData@8 -- compat/mfc_list.h:43) whose
node structs and VC6 CStringData blobs (nRefs -1 at ptr-12, length at
ptr-8, chars at ptr) are preseeded in the SAME order on both sides, so
every blob/node address -- and hence every compared write value --
matches absolutely.  nIndex rides a by-value arg cell; sDirName is a
'ref' arg whose cell is written by the tail operator= (the only
non-stack write the body makes -- the exe's inline stack-CString
initialisation from its shared-empty global [0x8C1758] and ours' out of
line ??0CString ctor call both stay inside the stack lane, which keep()
drops in non-strict mode).

Watched (inline_ok=False, form the compared stream): only
CAliasList::ResolveFileName (exe 0x781AC0 ret 8 / ours
?ResolveFileName@CAliasList@@QAEHABVCString@@AAV2@@Z ret 8 -- per-set
`rets` picks the hit/miss arm; the hit arm's rets_writes slot 1 stores
the resolved-empty ptr through &v2 so the tail *sDirName = v2 carries a
matched value).

Invisible substrate (inline_ok=True): CString::operator= on both sides
(exe 0x7FCD07 / ours ??4CString@@QAEAAV0@ABV0@@Z -- action='assign_ecx'
deref=True: both real bodies reduce to the same shared-pointer store,
so v1 = GetAt(pos), the miss-arm v2 = v1 and the tail *sDirName = v2
all execute with matched semantics), CString dtor on both sides (exe
0x7FCC1A / ours ??1CString@@QAE@XZ -- no-op), ours-only CString default
ctor ??0CString@@QAE@XZ (the exe initialises its two locals inline) and
@__security_check_cookie (cdecl, keep_eax).

Sets: 'empty-list' (head NULL -> FALSE, no ResolveFileName, no op=),
'idx0-head' (one entry, nIndex 0, resolve MISS -> *sDirName = entry,
TRUE), 'idx1-mid' (three entries, nIndex 1 -> second entry, TRUE),
'idx-beyond' (nIndex past the end -> walk to NULL -> FALSE),
'idx-negative' (nIndex -1 -> jle straight into the found path, TRUE),
'resolve-hit' (ResolveFileName returns 1 -> the v2 = v1 fallback is
skipped, *sDirName = resolved, TRUE).

Precedents: c410b40 (assign_ecx CString substrate, blob()/preseed_heap
plant shape), c788be0 (CDimm blob fixture, layout assert seams).
"""

import struct
from pathlib import Path

# Frozen exe-side addresses (listing-verified; the exe image never
# changes).  Ours resolves live through the build map by symbol.
EXE = {
    'rfn': 0x781AC0,   # CAliasList::ResolveFileName(const CString&, CString&)
    'csop': 0x7FCD07,  # CString::operator=(const CString&)
    'csdt': 0x7FCC1A,  # CString::~CString
    'gchitin': 0x8CF6D8,  # g_pChitin
}

OURS = {
    'rfn': ('map', '?ResolveFileName@CAliasList@@QAEHABVCString@@AAV2@@Z'),
    'csop': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
    'csdef': ('map', '??0CString@@QAE@XZ'),
    'csdt': ('map', '??1CString@@QAE@XZ'),
    'gchitin': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    'sec': ('map', '@__security_check_cookie@4'),
}

CASE = {
    'name': 'CDimm::GetElementInDirectoryList',
    'short': 'CDimm::GetElementInDirectoryList',
    'exe': 0x786290,
    'ours': 'CDimm::GetElementInDirectoryList',
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x2A8,
    'members': (),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    src = EXE if side == 'orig' else OURS
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    # exe walk slot: `mov eax,[ecx+0x27C]` (m_lDirectories base 0x278,
    # CList<CString,CString>::m_pNodeHead at +4).  Ours live-checked.
    head_off = 0x27C
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        di = layout.our_offsets(pdb, 'CDimm')
        base = di['m_lDirectories'][0]
        h = layout.nested_offset(pdb, 'CDimm',
                                 ('m_lDirectories', 'm_pNodeHead'))
        assert base == 0x278 and h == 0x27C, (hex(base), hex(h))
        head_off = h

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    nbi = blk_alloc(4)
    outcell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('nIndex', nbi, 4, 'val'), ('sDirName', outcell, 4, 'ref')])

    def blob(text):
        b = text.encode('latin-1')
        hdr = struct.pack('<iii', -1, len(b), len(b))
        base = m.preseed_heap(len(hdr) + len(b) + 1, hdr + b + b'\0', 0xFF)
        return base + len(hdr)          # m_pchData

    # Same plant order on both sides => identical absolute addresses.
    strptrs = [blob(s) for s in inp['items']]
    nodes = [m.preseed_heap(12, b'\xAA' * 12, 0xFF) for _ in strptrs]
    for i, nd in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        m.uc.mem_write(nd, struct.pack('<III', nxt, 0, strptrs[i]))
    head = nodes[0] if nodes else 0
    es = blob('')                       # "resolved" ptr for the hit arm

    chitin = 0x10048000
    writes = [
        (this + head_off, struct.pack('<I', head)),
        (nbi, struct.pack('<i', inp['nIndex'])),
        (a['gchitin'], struct.pack('<I', chitin)),
    ]
    for at, val in writes:
        m.uc.mem_write(at, val)

    def watch(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    hide = {'inline_ok': True}

    def sub(name, key, nargs, pop, **kw):
        d = dict(hide)
        d.update(kw)
        watch(name, key, nargs, pop, **d)

    # --- watched, scripted callee -------------------------------------
    watch('CAliasList::ResolveFileName', 'rfn', 2, 8,
          rets=[inp['res']] if inp['res'] is not None else [],
          rets_writes=[[(1, [es])]] if inp.get('res') else [])

    # --- invisible CString substrate ----------------------------------
    sub('CString::operator=', 'csop', 1, 4, action='assign_ecx')
    sub('CString::~CString', 'csdt', 0, 0, default={'ret': 0})
    if side == 'ours':
        sub('CString::CString()', 'csdef', 0, 0, default={'ret': 0})
        m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                    'addr': a['sec'], 'conv': 'cdecl', 'nargs': 0,
                    'pop': 0, 'default': {'ret': 0}, 'keep_eax': True,
                    **hide})

    return m


SETS = {
    # head NULL -> FALSE; no ResolveFileName, no operator=.
    'empty-list': dict(items=[], nIndex=0, res=None),
    # One entry, nIndex 0: jle skips the loop, found head, resolve MISS
    # (ret 0) -> v2 = v1 fallback, *sDirName = entry, TRUE.
    'idx0-head': dict(items=['AR1000'], nIndex=0, res=0),
    # Three entries, nIndex 1: one GetNext, second entry wins, TRUE.
    'idx1-mid': dict(items=['AR1000', 'AR2000', 'AR3000'], nIndex=1, res=0),
    # nIndex past the end: walk runs to NULL -> FALSE.
    'idx-beyond': dict(items=['AR1000', 'AR2000'], nIndex=5, res=0),
    # nIndex negative: the jle gate fires with pos != NULL -> found.
    'idx-negative': dict(items=['AR1000'], nIndex=-1, res=0),
    # ResolveFileName hit (ret 1, writes v2): the fallback is skipped,
    # *sDirName = resolved ptr, TRUE.
    'resolve-hit': dict(items=['AR1000', 'AR2000'], nIndex=0, res=1),
}

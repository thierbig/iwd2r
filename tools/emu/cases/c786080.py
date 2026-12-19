"""0x786080 CDimm::FindDirectoryInDirectoryList(const CString& sDirName)
-- find a directory's index in m_lDirectories by alias-resolved name.

exe 0x786080 (ret 4, int, ~0x100 bytes); ours src/CDimm.cpp:1292
(FindDirectoryInDirectoryList, 0x4b7080 in the build).  The body is
resolve-then-walk:  two stack CStrings (exe initialises both inline from
its shared-empty global [0x8C1758], ours calls ??0CString -- both stay in
the stack lane, which keep() drops in non-strict mode), the
g_pChitin->lAliases.ResolveFileName(sDirName, v1) call (this =
[g_pChitin]+0x1916 on both sides), the resolve-miss fallback
v1 = sDirName (CString::operator=), the head load `mov esi,[reg+0x27C]`
(m_lDirectories base 0x278 + CList m_pNodeHead at +4 -- ours live-checked
via layout.nested_offset), the while-loop that copies each node's data
 CString (CNode::data at node+8) into v2 and compares v1 against it, the
match path (two dtors, `mov eax,edi` = the running index, ret 4), and
the exhaustion path (two dtors, `mov eax,0x50` =
DIMM_NOT_IN_DIRECTORY_LIST, ret 4).

Honest data: the m_lDirectories chain is a case-owned CNode fixture
(pNext@0, pPrev@4, CString m_pchData@8 -- compat/mfc_list.h:43) whose
node structs and VC6 CStringData blobs (nRefs -1 at ptr-12, length at
ptr-8, chars at ptr) are preseeded in the SAME order on both sides, so
every blob/node address matches absolutely.  sDirName rides a by-value
arg cell holding a planted CString object ({m_pchData -> blob}); the
function never writes through it.

Watched (inline_ok=False, form the compared stream): only
CAliasList::ResolveFileName (exe 0x781AC0 ret 8 / ours
?ResolveFileName@CAliasList@@QAEHABVCString@@AAV2@@Z ret 8 -- per-set
`rets` picks hit/miss; the hit arm's rets_writes slot 1 stores the
resolved-empty ptr through &v1) and the compare itself --
'C_STRING::Compare' on both sides but with DIFFERENT ABIs the same
source line compiles to: the exe inlines CString::Compare down to the
cdecl CRT helper CompareStrings 0x7E8182 (2 stack args v1/v2, caller
`add esp,8`), while ours keeps the out-of-line thiscall
?Compare@CString@@QBEHPBD@Z (this=v1, 1 stack arg v2, callee pops 4).
Thiscall records prepend ECX, cdecl records do not, so each side masks
index 0 (exe's v1 ptr / ours' &v1 ECX) to 0x0 with arg_masks and the
records align on index 1 = v2's m_pchData (same preseeded heap address
both sides).  Per-set `rets` scripts 0 only at the matching node, so the
walk index -- and hence the return -- is decided by data both sides
agree on.

Invisible substrate (inline_ok=True): CString::operator= on both sides
(exe 0x7FCD07 / ours ??4CString@@QAEAAV0@ABV0@@Z -- action='assign_ecx':
the resolve-miss v1 = sDirName and the loop v2 = node data), CString
dtor on both sides (exe 0x7FCC1A / ours ??1CString@@QAE@XZ -- no-op;
both exit paths dtor v2 then v1), ours-only CString default ctor
??0CString@@QAE@XZ and @__security_check_cookie (cdecl, keep_eax).

Sets: 'empty-list' (head NULL after the resolve-miss fallback -> 0x50,
no compare call), 'idx0-match' (first entry matches -> 0),
'idx1-match' (third-entry list, second matches -> 1), 'no-match' (walk
to NULL -> 0x50), 'resolve-hit-match' (ResolveFileName returns 1 and
writes v1 -> the fallback operator= is skipped, first entry -> 0),
'resolve-hit-nomatch' (resolved v1 matches nothing -> 0x50).

Precedents: c786290 (same directory-list fixture: blob()/preseed_heap
plant shape, layout assert seams, g_pChitin plant, ResolveFileName
watch), c410b40 (assign_ecx CString substrate).
"""

import struct
from pathlib import Path

# Frozen exe-side addresses (listing-verified; the exe image never
# changes).  Ours resolves live through the build map by symbol.
EXE = {
    'rfn': 0x781AC0,   # CAliasList::ResolveFileName(const CString&, CString&)
    'cmp': 0x7E8182,   # CompareStrings (CRT compare, cdecl 2 args)
    'csop': 0x7FCD07,  # CString::operator=(const CString&)
    'csdt': 0x7FCC1A,  # CString::~CString
    'gchitin': 0x8CF6D8,  # g_pChitin
}

OURS = {
    'rfn': ('map', '?ResolveFileName@CAliasList@@QAEHABVCString@@AAV2@@Z'),
    'cmp': ('map', '?Compare@CString@@QBEHPBD@Z'),
    'csop': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
    'csdef': ('map', '??0CString@@QAE@XZ'),
    'csdt': ('map', '??1CString@@QAE@XZ'),
    'gchitin': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    'sec': ('map', '@__security_check_cookie@4'),
}

CASE = {
    'name': 'CDimm::FindDirectoryInDirectoryList',
    'short': 'CDimm::FindDirectoryInDirectoryList',
    'exe': 0x786080,
    'ours': 'CDimm::FindDirectoryInDirectoryList',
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

    # exe walk slot: `mov esi,[reg+0x27C]` (m_lDirectories base 0x278,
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
    sdncell = blk_alloc(4)      # arg cell: holds the sDirName object ptr
    sdnobj = blk_alloc(4)       # planted CString object {m_pchData}

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('sDirName', sdncell, 4, 'val')])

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
    sdn = blob(inp['dir'])              # sDirName's character blob

    chitin = 0x10048000
    writes = [
        (this + head_off, struct.pack('<I', head)),
        (sdncell, struct.pack('<I', sdnobj)),
        (sdnobj, struct.pack('<I', sdn)),
        (a['gchitin'], struct.pack('<I', chitin)),
    ]
    for at, val in writes:
        m.uc.mem_write(at, val)

    def watch(name, key, nargs, pop, conv='thiscall', **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': conv, 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    hide = {'inline_ok': True}

    def sub(name, key, nargs, pop, **kw):
        d = dict(hide)
        d.update(kw)
        watch(name, key, nargs, pop, **d)

    # --- watched, scripted callees (the compared stream) ---------------
    watch('CAliasList::ResolveFileName', 'rfn', 2, 8,
          rets=[inp['res']] if inp['res'] is not None else [],
          rets_writes=[[(1, [es])]] if inp.get('res') else [])
    # Compare: exe cdecl 2-arg callee-cleans-nothing vs ours thiscall
    # callee-pops-4.  Mask raw index 0 (exe's v1 ptr / ours' ECX=&v1) to
    # align the records; index 1 is v2's m_pchData on both sides.
    compare_rets = ([1] * inp['match'] + [0]) if inp['match'] is not None \
        else [1] * len(inp['items'])
    if side == 'orig':
        watch('CString::Compare', 'cmp', 2, 0, conv='cdecl',
              arg_masks=[0, None], rets=compare_rets, default={'ret': 1})
    else:
        watch('CString::Compare', 'cmp', 1, 4, conv='thiscall',
              arg_masks=[0, None], rets=compare_rets, default={'ret': 1})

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
    # Resolve-miss fallback, then head NULL -> 0x50; no compare call.
    'empty-list': dict(items=[], dir='AR1000', res=None, match=None),
    # First entry matches -> 0 (resolve MISS -> v1 = sDirName fallback).
    'idx0-match': dict(items=['AR1000', 'AR2000'], dir='AR1000',
                       res=None, match=0),
    # Three entries, second matches -> 1 (one nonzero compare first).
    'idx1-match': dict(items=['AR1000', 'AR2000', 'AR3000'], dir='AR1000',
                       res=None, match=1),
    # Nothing matches: walk runs to NULL -> 0x50.
    'no-match': dict(items=['AR1000', 'AR2000', 'AR3000'], dir='AR9999',
                     res=None, match=None),
    # ResolveFileName hit (ret 1, writes v1): the fallback operator= is
    # skipped, first entry still matches -> 0.
    'resolve-hit-match': dict(items=['AR1000', 'AR2000'], dir='whatever',
                              res=1, match=0),
    # Resolved v1 matches nothing -> 0x50.
    'resolve-hit-nomatch': dict(items=['AR1000', 'AR2000'], dir='whatever',
                                res=1, match=None),
}

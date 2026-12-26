"""0x6A0E40 CMemINI::GetSection(this, const CString& sectionName)
(evidence docs/evidence/6A0E40.md).

Exe 0x6A0E40 (thiscall, 1 stack arg, ret 4): pure list walk -- NO cache
shortcut.  esi = [this+4] head; loop (0x6a0e51): edi = [node+8]
(section), esi = [node] next; NULL-data guard 0x6a0e5a (je 0x6a0e6f);
compare [section+0x1C] (mSectionName pch) with [arg] (pch) via
CompareStrings 0x7E8182 (0x6a0e63, cdecl, caller pops 8); on eax==0 ->
0x6a0e7c `mov [this+0x20], edi` (cache the hit for GetFast), eax = edi,
ret 4; exhausted -> 0x6a0e73 xor eax,eax, ret 4 -- cache is never
checked at entry and never cleared on a miss.

Ours (src/CMemINI.cpp:150): same walk via GetHeadPosition/GetNext,
NULL guard, GetSectionName().CompareNoCase (inline code, no call --
same as the c6a0e90 precedent), and THE FIX 2e3978148:
`mpLastSection = section` on a hit (exe 0x6a0e7c / GetFast's inlined
store 0x6a0f23); miss returns NULL without touching the cache.

Fixture = c6a0e90's, one CString arg, sections as 0x20 blocks with only
mSectionName written (GetSection reads nothing else); exe-only
CompareStrings stub inline_ok stricmp.  The compared payload: returned
pointer (u32) + the +0x20 cache store (hit overwrites a stale cache --
set D; miss leaves it unchanged -- set E).  Sets: empty / hit /
cache-alias (still walks) / stale-cache overwrite / miss-no-clear /
NULL-section skip.
returns 'u32'.
"""

from struct import pack

CASE = {
    'name': 'CMemINI::GetSection',
    'short': 'c6a0e40',
    'exe': 0x6A0E40,
    'ours': ('map',
             '?GetSection@CMemINI@@QAEPAVCMemINISection@@ABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CMemINI',
    'this_size': 0x28,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'u32',
    'extra': {
        'wcmp_orig': 0x7E8182,   # MFC CompareStrings (cdecl, caller pops 8)
    },
}

_EXE_OFFS = {
    'cache': 0x20,    # 0x6a0e7c mov [ebp+0x20], edi (mpLastSection)
    'secname': 0x1C,  # 0x6a0e5c mov eax,[edi+0x1c]
    'head': 0x4,      # 0x6a0e45 mov esi,[ebp+4]
    'count': 0xC,
}

_OFFS = {}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        o = layout.our_offsets(pdb, 'CMemINI')
        off = {
            'cache': o['mpLastSection'][0],
            # list head/tail/count are the shared CPtrList base layout
            # (proven on ours' side by the committed c6a0dc0); section
            # name offset likewise via CMemINISection.
            'secname': 0x1C,
            'head': 0x4,
            'count': 0xC,
        }
        assert off['cache'] == 0x20, 'exe mpLastSection'
        s = layout.our_offsets(pdb, 'CMemINISection')
        assert s['mSectionName'][0] == 0x1C, 'exe mSectionName'
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def _blob(m, text):
    """CStringData heap block (nRefs=-1 locked); returns m_pchData."""
    b = text.encode('ascii')
    hdr = pack('<iii', -1, len(b), len(b))
    base = m.preseed_heap(len(hdr) + len(b) + 1, hdr + b + b'\0', 0x00)
    return base + len(hdr)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = _build_offsets(side, pe)
    this = blk_alloc(CASE['this_size'])
    sec_arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sec', sec_arg, 4, 'ref')])
    m.uc.mem_write(sec_arg, pack('<I', _blob(m, inp['q'])))

    # sections: exe CMemINISection = CObList base 0x1C + name pch 0x1C;
    # GetSection reads only the name -- value-list fields stay zero.
    secs = []
    for sname, _vals in inp['secs']:
        sec = blk_alloc(0x20)
        m.uc.mem_write(sec + off['head'], pack('<I', 0))
        m.uc.mem_write(sec + off['secname'], pack('<I', _blob(m, sname)))
        secs.append(sec)

    snodes = []
    for sec in secs:
        node = blk_alloc(0x10)
        snodes.append((node, sec))
    if inp.get('null_data', False) and snodes:
        snodes.append((blk_alloc(0x10), 0))
        snodes.reverse()
    for i, (node, sec) in enumerate(snodes):
        nxt = snodes[i + 1][0] if i + 1 < len(snodes) else 0
        m.uc.mem_write(node, pack('<III', nxt, 0, sec))
    head = snodes[0][0] if snodes else 0
    tail = snodes[-1][0] if snodes else 0
    m.set_this(off['head'], pack('<I', head))
    m.set_this(off['head'] + 4, pack('<I', tail))
    m.set_this(off['count'], pack('<I', len(snodes)))
    cache_ptr = 0 if inp['cache'] is None else secs[inp['cache']]
    m.set_this(off['cache'], pack('<I', cache_ptr))

    if side == 'orig':
        # exe-only compare callee; ours' CompareNoCase is inline code with
        # no call, so this stub is inline_ok to keep the streams paired.
        m.add_stub({'name': 'CompareStrings', 'kind': 'code',
                    'addr': addrs['wcmp_orig'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'stricmp',
                    'arg_cstr': [True, True], 'inline_ok': True})
    return m


SETS = {
    'A-empty': dict(q='SECT', secs=[], cache=None),
    'B-hit': dict(q='SECT', secs=[('SECT', [])], cache=None),
    'C-cache-alias': dict(q='SECT', secs=[('SECT', [])], cache=0),
    'D-stale-overwrite': dict(q='bbb', secs=[('AAA', []), ('BBB', [])],
                              cache=0),
    'E-miss-no-clear': dict(q='CCC', secs=[('AAA', []), ('BBB', [])],
                            cache=0),
    'F-null-section-skip': dict(q='SECT', secs=[('SECT', [])],
                                cache=None, null_data=True),
}

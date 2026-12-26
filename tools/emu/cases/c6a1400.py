"""0x6A1400 CMemINISection::Get(this, const CString& name)
(evidence docs/evidence/6A1400.md).

Exe 0x6A1400 (thiscall, 1 stack arg, ret 4): pure value walk -- esi =
[this+4] head; loop (0x6a140e): edi = [node+8] (CMemINIValue*), esi =
[node] next; NULL guard 0x6a1413/0x6a1417 (je 0x6a142c); compare
[value+4] (mName pch) with [arg] (pch) via CompareStrings 0x7E8182
(0x6a1420, cdecl caller pops 8); match -> 0x6a1438 eax = edi, ret 4;
exhausted -> 0x6a1430 xor eax,eax, ret 4.

Ours (src/CMemINI.cpp:83): same GetHeadPosition/GetNext walk, NULL
guard, GetName().CompareNoCase(name) (inline code, no call -- c6a0e90
precedent), return v, else NULL.

Fixture = c6a0e40's shape with this = CMemINISection (0x20: list base
0x1C + mSectionName at +0x1C, untouched by Get) and values as 0x10
blocks {vptr, mName pch +4, mValue pch +8} with only the name written.
Exe-only CompareStrings stub inline_ok stricmp.  Sets: empty / hit /
second-value hit / NULL-value skip / miss / case-insensitive hit.
returns 'u32'.
"""

from struct import pack

CASE = {
    'name': 'CMemINISection::Get',
    'short': 'c6a1400',
    'exe': 0x6A1400,
    'ours': ('map',
             '?Get@CMemINISection@@QAEPAVCMemINIValue@@ABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CMemINISection',
    'this_size': 0x20,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'u32',
    'extra': {
        'wcmp_orig': 0x7E8182,   # MFC CompareStrings (cdecl, caller pops 8)
    },
}

_EXE_OFFS = {
    'valname': 0x4,   # 0x6a1419 mov eax,[edi+4] (CMemINIValue::mName)
    'head': 0x4,      # 0x6a1402 mov esi,[ecx+4]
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
        v = layout.our_offsets(pdb, 'CMemINIValue')
        off = {
            'valname': v['mName'][0],
            # list head/tail/count are the shared CPtrList base layout
            # (proven on ours' side by the committed c6a0dc0).
            'head': 0x4,
            'count': 0xC,
        }
        assert off['valname'] == 0x4, 'exe CMemINIValue::mName'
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
    name_arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('name', name_arg, 4, 'ref')])
    m.uc.mem_write(name_arg, pack('<I', _blob(m, inp['q'])))

    # values: exe CMemINIValue = {vptr, mName pch +4, mValue pch +8};
    # Get reads only the name.
    vals = []
    for _v in inp['vals']:
        val = blk_alloc(0x10)
        m.uc.mem_write(val + off['valname'],
                       pack('<I', _blob(m, inp['q'] if False else _v)))
        vals.append(val)

    vnodes = []
    for val in vals:
        node = blk_alloc(0x10)
        vnodes.append((node, val))
    if inp.get('null_data', False) and vnodes:
        vnodes.insert(0, (blk_alloc(0x10), 0))
    for i, (node, val) in enumerate(vnodes):
        nxt = vnodes[i + 1][0] if i + 1 < len(vnodes) else 0
        m.uc.mem_write(node, pack('<III', nxt, 0, val))
    head = vnodes[0][0] if vnodes else 0
    tail = vnodes[-1][0] if vnodes else 0
    m.set_this(off['head'], pack('<I', head))
    m.set_this(off['head'] + 4, pack('<I', tail))
    m.set_this(off['count'], pack('<I', len(vnodes)))

    if side == 'orig':
        # exe-only compare callee; ours' CompareNoCase is inline code with
        # no call, so this stub is inline_ok to keep the streams paired.
        m.add_stub({'name': 'CompareStrings', 'kind': 'code',
                    'addr': addrs['wcmp_orig'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'stricmp',
                    'arg_cstr': [True, True], 'inline_ok': True})
    return m


SETS = {
    'A-empty': dict(q='KEY', vals=[]),
    'B-hit': dict(q='KEY', vals=['KEY']),
    'C-second-hit': dict(q='KEY', vals=['NOPE', 'KEY']),
    'D-null-value-skip': dict(q='KEY', vals=['KEY'], null_data=True),
    'E-miss': dict(q='CCC', vals=['AAA', 'BBB']),
    'F-case-insensitive': dict(q='key', vals=['KEY']),
}

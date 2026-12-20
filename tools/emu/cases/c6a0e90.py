"""CMemINI::GetFast (0x6A0E90) vs ours.

Exe 0x6a0e90..0x6a0f67 thiscall ret 8 (this=ecx->ebx, [entry esp+4]=
&sectionName holder, +8]=&name holder; after the four pushes they sit at
esp+0xc / esp+0x18, each holding the CString's m_pchData dword):
fast path 0x6a0e98 tests [this+0x20] mpLastSection, je 0x6a0eee slow;
0x6a0ea9 CompareStrings 0x7e8182([lastSec+0x1c] name pch, [ebp] query
pch), jne slow; value walk 0x6a0eb5..0x6a0f0b over [lastSec+4] nodes
(node next +0, value +8, NULL values skipped at 0x6a0ec8, mName pch at
[value+4]), hit -> 0x6a0f5e eax=edi ret 8; fast path NEVER writes
this+0x20. Slow path 0x6a0eee walks [this+4] section nodes (NULL
sections skipped), 0x6a0f08 compares [sec+0x1c] vs query; hit ->
0x6a0f23 `mov [ebx+0x20], esi` CACHES the section, then a duplicated
value walk 0x6a0f28..0x6a0f53; all-miss and empty-list exits
(0x6a0ef1/0x6a0f14) return 0 with NO cache write.

FINDING (fixed before this case): ours' CMemINI::GetSection
(src/CMemINI.cpp 0x6A0E40) never wrote mpLastSection on a hit; the exe
caches it at 0x6a0e7c `mov [ebp+0x20], edi` in GetSection and again
inlined at 0x6a0f23 in GetFast. ours' GetFast calls Get->GetSection, so
the GetSection-side fix reproduces both exe stores' observable effect.
Miss paths stay uncached on both sides.

Ours runs its whole path REAL (GetFast -> CompareNoCase inline in
compat/mfc_string.cpp:213 -- self-contained AsciiLower, no calls;
GetSectionName/GetName return const refs so no CString temporaries;
Get/GetSection plain walks) and therefore emits ZERO call records; the
exe's single compare callee 0x7e8182 is stubbed with the canonical
stricmp action but inline_ok=True so its records drop per-side and both
streams pair empty. The compared payload is the branch structure (via
the stricmp result driving the je/jne), the this+0x20 cache write in
the write-seq, and the returned CMemINIValue* (fixture blocks are
allocated with the BLK_PTR reset so the same value address means the
same section/value on both sides).

Fixtures: exe CMemINI layout -- list head +4 / tail +8 / count +0xC
(CObList base, same offsets proven for ours' CTypedPtrList<CPtrList,..>
in c6a0dc0), mpLastSection +0x20, section name m_pchData +0x1C, value
mName m_pchData +4; ours' mpLastSection/mName/mValue offsets are read
live via layout.our_offsets and asserted equal to the exe literals.
Node shape {next,0,data} 0x10 bytes per c6a0dc0. Strings are
nRefs=-1 CStringData blobs (blob() per c550f70) so nothing frees.
The arg holders are 4-byte ref blocks whose content is the query
m_pchData pointer.
"""

from struct import pack

CASE = {
    'name': 'CMemINI::GetFast',
    'short': 'c6a0e90',
    'exe': 0x6A0E90,
    'ours': ('map', '?GetFast@CMemINI@@QAEPAVCMemINIValue@@ABVCString@@0@Z'),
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
    'cache': 0x20,    # 0x6a0e98 mov eax,[ebx+0x20] (mpLastSection)
    'secname': 0x1C,  # 0x6a0ea4 mov eax,[eax+0x1c]; 0x6a0f00
    'valname': 0x4,   # 0x6a0ece mov eax,[edi+0x4] (CMemINIValue::mName)
    'head': 0x4,      # 0x6a0eb8 mov esi,[eax+4]; 0x6a0eee mov edi,[ebx+4]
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
        v = layout.our_offsets(pdb, 'CMemINIValue')
        off = {
            'cache': o['mpLastSection'][0],
            'valname': v['mName'][0],
        }
        assert off['cache'] == 0x20, 'exe mpLastSection'
        assert off['valname'] == 0x4, 'exe CMemINIValue::mName'
        # list head/tail/count are the shared CPtrList base layout
        # (proven on ours' side by the committed c6a0dc0); section name
        # offset likewise via CMemINISection.
        s = layout.our_offsets(pdb, 'CMemINISection')
        assert s['mSectionName'][0] == 0x1C, 'exe mSectionName'
        off['secname'] = 0x1C
        off['head'] = 0x4
        off['count'] = 0xC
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
    name_arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sec', sec_arg, 4, 'ref'), ('name', name_arg, 4, 'ref')])
    m.uc.mem_write(sec_arg, pack('<I', _blob(m, inp['q'])))
    m.uc.mem_write(name_arg, pack('<I', _blob(m, inp['k'])))

    # sections: exe CMemINISection = CObList base 0x1C + name pch 0x1C;
    # value objects {vptr, mName pch 4, mValue pch 8}.
    secs = []
    for sname, vals in inp['secs']:
        sec = blk_alloc(0x20)
        vnodes = []
        for v in vals:
            node = blk_alloc(0x10)
            data = 0
            if v is not None:
                val = blk_alloc(0x10)
                data = val
                m.uc.mem_write(val + off['valname'], pack('<I', _blob(m, v)))
            vnodes.append((node, data))
        for i, (node, data) in enumerate(vnodes):
            nxt = vnodes[i + 1][0] if i + 1 < len(vnodes) else 0
            m.uc.mem_write(node, pack('<III', nxt, 0, data))
        head = vnodes[0][0] if vnodes else 0
        tail = vnodes[-1][0] if vnodes else 0
        m.uc.mem_write(sec + off['head'], pack('<I', head))
        m.uc.mem_write(sec + off['head'] + 4, pack('<I', tail))
        m.uc.mem_write(sec + off['count'], pack('<I', len(vnodes)))
        m.uc.mem_write(sec + off['secname'], pack('<I', _blob(m, sname)))
        secs.append(sec)

    snodes = []
    for sec in secs:
        node = blk_alloc(0x10)
        snodes.append((node, sec))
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
    'A-empty-ini': dict(q='SECT', k='KEY', secs=[], cache=None),
    'B-slow-hit': dict(q='SECT', k='KEY', secs=[('SECT', ['KEY'])],
                       cache=None),
    'C-slow-hit-val-miss': dict(q='SECT', k='NOPE', secs=[('SECT', ['KEY'])],
                                cache=None),
    'D-fast-hit': dict(q='SECT', k='KEY', secs=[('SECT', ['KEY'])], cache=0),
    'E-cache-overwrite': dict(q='OTHR', k='KEY',
                              secs=[('SECT', []), ('OTHR', ['KEY'])], cache=0),
    'F-fast-val-miss': dict(q='OTHR', k='KEY', secs=[('OTHR', [])], cache=0),
    'G-all-miss-no-cache': dict(q='CCC', k='KEY',
                                secs=[('AAA', []), ('BBB', [])], cache=None),
    'H-null-value-skip': dict(q='SECT', k='KEY',
                              secs=[('SECT', [None, 'KEY'])], cache=None),
    'I-second-value-hit': dict(q='SECT', k='KEY',
                               secs=[('SECT', ['A', 'KEY'])], cache=None),
}

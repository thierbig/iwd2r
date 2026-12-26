"""0x6A0D40 CMemINIValue::~CMemINIValue(this) -- the value dtor
(evidence docs/evidence/6A0D40.md).

Exe 0x6A0D40 (thiscall, ret; SEH frame): stamps vtable 0x85A9FC at +0
(0x6a0d4e); CString_Destruct 0x7FCC1A on mValue at +8 (0x6a0d63), then
on mName at +4 (0x6a0d73) -- reverse declaration order; plain ret.

Ours: compiler-generated body of `virtual ~CMemINIValue()`
(src/CMemINI.h:11; ??1CMemINIValue@@UAE@XZ) -- same stamp (vptr_norm
zaps it) and the same reverse-order member destruction through our
CString::~CString.  Both sides' CString dtors are inline_ok no-ops
(fixture strings are inert), and the stub name is shared so the two
calls compare; ECX is NOT masked -- the BLK_PTR reset gives both sides
identical block addresses, so &mValue vs &mName order and targets are
compared exactly.  Sets: both empty / both filled / mixed.
returns 'void'.
"""

from struct import pack

CASE = {
    'name': 'CMemINIValue::~CMemINIValue',
    'short': 'CMemINIValue::dtor',
    'exe': 0x6A0D40,
    'ours': ('map', '??1CMemINIValue@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'cstr_orig': 0x7FCC1A,
        'cstr_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}

# exe CMemINIValue: vptr +0, mName +4, mValue +8 (0x6a0d63/0x6a0d73)
_EXE_OFFS = {'name': 0x4, 'value': 0x8}

_OFFS = {}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        v = layout.our_offsets(pdb, 'CMemINIValue')
        assert v['mName'][0] == 0x4, 'exe CMemINIValue::mName'
        assert v['mValue'][0] == 0x8, 'exe CMemINIValue::mValue'
        off = dict(_EXE_OFFS)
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
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    m.uc.mem_write(this, pack('<I', blk_alloc(4)))  # vptr slot (zapped)
    name = _blob(m, inp['name']) if inp['name'] else 0
    value = _blob(m, inp['value']) if inp['value'] else 0
    m.set_this(off['name'], pack('<I', name))
    m.set_this(off['value'], pack('<I', value))

    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True})
    return m


SETS = {
    'A-empty': dict(name='', value=''),
    'B-filled': dict(name='ab', value='cd'),
    'C-mixed': dict(name='ab', value=''),
}

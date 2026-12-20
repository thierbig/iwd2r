"""0x6A0CE0 CMemINIValue::CMemINIValue(this, const CString& name,
const CString& value) -- the value ctor (evidence
docs/evidence/6A0CE0.md).

Exe 0x6A0CE0 (thiscall, 2 stack args, ret 8; SEH frame): esi = this;
CString_Construct 0x7FC98F(&mName @+4, &name) at 0x6a0d05, then
(&mValue @+8, &value) at 0x6a0d1a -- declaration order; vtable stamp
0x85A9FC at +0 AFTER the members (0x6a0d23); returns eax = this.

Ours: CMemINIValue(const CString&, const CString&)
(src/CMemINI.h:10, map ??0CMemINIValue@@QAE@ABVCString@@0@Z) -- member
init list constructs mName then mValue through our CString copy ctor
(??0CString@@QAE@ABV0@@Z, out-of-line in compat/mfc_string.cpp:150).

The two copy-ctor calls ARE the compared payload: both sides get the
same-named stub with action 'assign_ecx' (deref -- store [src] = the
source's m_pchData through ECX, return ECX), which is what both real
bodies reduce to (exe 0x7FC98F's refcount dance; ours Init+Assign deep
copy is replaced by the same shared-pointer store).  ECX unmasked --
the BLK_PTR reset gives both sides identical block addresses, so
targets (&this+4 before &this+8) and order compare exactly.  vptr_norm
zaps the stamp.  Args are 'ref' blocks holding CStringData blobs
(nRefs=-1).  Sets: empty / filled / mixed.
returns 'u32' (eax = this).
"""

from struct import pack

CASE = {
    'name': 'CMemINIValue::CMemINIValue',
    'short': 'CMemINIValue::ctor',
    'exe': 0x6A0CE0,
    'ours': ('map', '??0CMemINIValue@@QAE@ABVCString@@0@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'cc_orig': 0x7FC98F,
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
    },
    'returns': 'u32',
}

# exe CMemINIValue: vptr +0, mName +4, mValue +8 (0x6a0d05/0x6a0d1a)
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
    name_arg = blk_alloc(4)
    value_arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('name', name_arg, 4, 'ref'),
                 ('value', value_arg, 4, 'ref')])
    m.uc.mem_write(name_arg, pack('<I', _blob(m, inp['name'])))
    m.uc.mem_write(value_arg, pack('<I', _blob(m, inp['value'])))

    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': addrs['cc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx'})
    return m


SETS = {
    'A-empty': dict(name='', value=''),
    'B-filled': dict(name='ab', value='cd'),
    'C-mixed': dict(name='ab', value=''),
}

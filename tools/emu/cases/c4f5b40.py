"""0x4F5B40 CMessageLoadDialog::~CMessageLoadDialog.

Vanilla 0x4F5B40 (annotate): SEH frame (tib+stack writes, dropped),
then `lea ecx, [esi+0xc]; call 0x7fcc1a (CString_Destruct)` for
m_sDialog, then the vtable store `mov dword ptr [esi], 0x847b40` and a
bare ret -- the complete destructor (this in ecx, no stack args).
Ours is `CMessageLoadDialog::~CMessageLoadDialog` (src/CMessage.h:
m_sDialog CString at native 000C, body empty at the 0x4F5B40 marker
in src/CMessage.cpp).

The CString member dtor is a real compared call on both sides: exe
CString_Destruct 0x7FCC1A, ours the map-named ??1CString@@QAE@XZ.
Its arg is this+0xC on both sides (first member) -- normalized
'blk+0xc' vs 'blk+0xc'.  vptr_norm so the vtable store compares as "a
vptr was stored at offset 0"; returns 'void' (bare ret).

Sets: all-zero this and garbage-preseeded this -- no branch on member
content (the VC6 refcount/heap release lives inside the stubbed
member dtor on both sides).
"""

import struct

CASE = {
    'name': 'CMessageLoadDialog::~CMessageLoadDialog',
    'short': 'CMessageLoadDialog::dtor',
    'exe': 0x4F5B40,
    'ours': 'CMessageLoadDialog::~CMessageLoadDialog',
    'convention': 'thiscall',
    'this_class': 'CMessageLoadDialog',
    'this_size': 0x20,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'str_orig': 0x7FCC1A,
              'str_ours': ('map', '??1CString@@QAE@XZ')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    if inp.get('seed') is not None:
        m.set_this(0, struct.pack('<6I', *inp['seed']))
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['str_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 0})
    return m


SETS = {
    'set1-zeroed': dict(seed=None),
    'set2-garbage': dict(seed=[0xDEADBEEF, 0x11111111, 0x22222222,
                               0x33333333, 0x44444444, 0x55555555]),
}

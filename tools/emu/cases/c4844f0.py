"""0x4844F0 CMessagePickedDialogResponse::~CMessagePickedDialogResponse.

Vanilla 0x4844F0 (annotate): SEH frame (tib+stack writes, dropped),
then TWO CString_Destruct calls in reverse declaration order --
`lea ecx, [esi+0x20]; call 0x7fcc1a` (m_sNextDialog) first, then
`lea ecx, [esi+0xc]; call 0x7fcc1a` (m_sName) -- then the vtable store
`mov dword ptr [esi], 0x847b40` and a bare ret.  Ours is
`CMessagePickedDialogResponse::~CMessagePickedDialogResponse`
(src/CMessage.h: m_sName at native 000C, m_sNextDialog at native
0020, body empty at the 0x4844F0 marker in src/CMessage.cpp).

Both member dtors are real compared calls: exe CString_Destruct
0x7FCC1A, ours the map-named ??1CString@@QAE@XZ.  m_sNextDialog sits
behind m_sName, so if our CString packs differently from VC6 the
second member's this-offset drifts -- field_mapped on
(m_sName, m_sNextDialog) reconciles writes, and the stub's arg_masks[0]
masks the member pointer to 0 ("A CString member was destroyed, in
this order") so the comparison stays on the two calls' order + count +
the vtable store rather than the drift the field_map already declares.

vptr_norm; complete destructor (no flags arg); returns 'void'.  Sets:
all-zero this and garbage-preseeded this -- no branch on member
content.
"""

import struct

CASE = {
    'name': 'CMessagePickedDialogResponse::~CMessagePickedDialogResponse',
    'short': 'CMessagePickedDialogResponse::dtor',
    'exe': 0x4844F0,
    'ours': 'CMessagePickedDialogResponse::~CMessagePickedDialogResponse',
    'convention': 'thiscall',
    'this_class': 'CMessagePickedDialogResponse',
    'this_size': 0x40,
    'members': ('m_sName', 'm_sNextDialog'),
    'field_mapped': True,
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
        m.set_this(0, struct.pack('<12I', *inp['seed']))
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['str_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 0, 'arg_masks': [0]})
    return m


SETS = {
    'set1-zeroed': dict(seed=None),
    'set2-garbage': dict(seed=[0xDEADBEEF, 0x11111111, 0x22222222, 0x33333333,
                               0x44444444, 0x55555555, 0x66666666, 0x77777777,
                               0x88888888, 0x99999999, 0xAAAAAAAA, 0xBBBBBBBB]),
}

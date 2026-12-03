"""0x57D4C0 CProjectileReboundingBolt::~CProjectileReboundingBolt -- the
scalar deleting destructor.

Vanilla 0x57D4C0 (annotate): `push esi; mov esi, ecx; call 0x57d5d0
(CProjectileReboundingBolt::~CProjectileReboundingBolt, the complete
dtor); test byte ptr [esp+8], 1; je skip; push esi; call 0x7fc984
(operator delete); add esp, 4; mov eax, esi; pop esi; ret 4` --
deleting entry over the complete dtor, the free gated on the caller's
flags bit 0, eax = this.  Ours is the compiler's deleting destructor
??_ECProjectileReboundingBolt@@UAEPAXI@Z (src/CProjectileReboundingBolt
in src/CProjectileArea.h: m_nDuration 02AE, m_nBounces 02B2,
IcewindCProjectileTargetMap m_targetMap 02B6).

The inner complete dtor is stubbed on BOTH sides (exe 0x57D5D0; ours
the map-named ??1CProjectileReboundingBolt@@UAE@XZ) -- deliberately,
because its body tears down m_targetMap, a std::map: the VC6 RB-tree
node walk and our std::map teardown are different stdlib
representations (the batch-5 NEEDS-STATE family) and must not be
compared here; this case pins the thunk shape itself.  operator delete
is a real compared call ('free' action, NOT inline_ok -- exe
0x7FC984, ours ??3@YAXPAX@Z).  vptr_norm; thiscall with the flags
dword on the stack (callee pops, ret 4); returns 'ptr'.

Sets cover both flags arms: 0 (no free) and 1 (free of this).
"""

import struct

CASE = {
    'name': 'CProjectileReboundingBolt::~CProjectileReboundingBolt',
    'short': 'CProjectileReboundingBolt::dtor',
    'exe': 0x57D4C0,
    'ours': '??_ECProjectileReboundingBolt@@UAEPAXI@Z',
    'convention': 'thiscall',
    'this_class': 'CProjectileReboundingBolt',
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'comp_orig': 0x57D5D0,
              'comp_ours': ('map', 'CProjectileReboundingBolt::~CProjectileReboundingBolt'),
              'del_orig': 0x7FC984,
              'del_ours': ('map', '??3@YAXPAX@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    flags = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('flags', flags, 4, 'val')])
    m.set_arg('flags', 0, struct.pack('<I', inp['flags']))
    m.add_stub({'name': 'CProjectileReboundingBolt::~CProjectileReboundingBolt (complete)',
                'kind': 'code', 'addr': addrs['comp_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 0})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})
    return m


SETS = {
    'set1-flags0-no-free': dict(flags=0),
    'set2-flags1-free': dict(flags=1),
}

"""0x5768A0 CProjectileArea84F3AC::~CProjectileArea84F3AC -- the scalar
deleting destructor.

Vanilla 0x5768A0 (annotate): `push esi; mov esi, ecx; call 0x575b20
(CProjectileArea84F3AC::~CProjectileArea84F3AC, the complete dtor);
test byte ptr [esp+8], 1; je skip; push esi; call 0x7fc984 (operator
delete); add esp, 4; mov eax, esi; pop esi; ret 4` -- deleting entry
over the complete dtor (which walks the CProjectileArea base teardown
-- the area/ projectile members -- stubbed here on both sides so the
comparison stays on the thunk shape), the free gated on the caller's
flags bit 0, eax = this.  Ours is the compiler's deleting destructor
??_ECProjectileArea84F3AC@@UAEPAXI@Z (the class is a CProjectileArea
subclass declared for the 0x84F3AC vtable slot, src/CProjectileArea.h).

Stubs: the inner complete dtor (exe 0x575B20; ours the map-named
CProjectileArea84F3AC::~CProjectileArea84F3AC, i.e. the UAE virtual
??1CProjectileArea84F3AC@@UAE@XZ) and operator delete ('free' action,
NOT inline_ok -- exe 0x7FC984, ours ??3@YAXPAX@Z).  vptr_norm;
thiscall with the flags dword on the stack (callee pops, ret 4);
returns 'ptr'.

Sets cover both flags arms: 0 (no free) and 1 (free of this).
"""

import struct

CASE = {
    'name': 'CProjectileArea84F3AC::~CProjectileArea84F3AC',
    'short': 'CProjectileArea84F3AC::dtor',
    'exe': 0x5768A0,
    'ours': '??_ECProjectileArea84F3AC@@UAEPAXI@Z',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea84F3AC',
    'this_size': 0x700,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'comp_orig': 0x575B20,
              'comp_ours': ('map', 'CProjectileArea84F3AC::~CProjectileArea84F3AC'),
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
    m.add_stub({'name': 'CProjectileArea84F3AC::~CProjectileArea84F3AC (complete)',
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

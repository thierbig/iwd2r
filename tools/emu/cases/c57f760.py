"""0x57F760 CProjectileWhirlwind::~CProjectileWhirlwind -- the scalar
deleting destructor (vtable slot 0 of 0x851444).

Evidence (docs/evidence/57F760.md) + exe disasm: the body at 0x57F760 is
the deleting thunk MSVC emits beside the destructor definition --
`push esi; mov esi, ecx; call 0x57F780 (the complete dtor, plain
thiscall ret; the pushed esi is the register save it sits over);
test BYTE PTR [esp+8], 1; je` over the free, `push esi; call 0x7FC984
(operator delete); add esp, 4; mov eax, esi; pop esi; ret 4` -- the
free gated on the caller's flags bit 0, eax = this.  The scalar body
0x57F780 (CSound dtor on +0x2F0, the parked strike-tracker map walk at
+0x2C2, the CProjectileSingleTarget base dtor 0x5F9AA0) is stubbed
here on both sides so the comparison stays on the thunk shape, exactly
like the 0x5768A0 batch-8 case; its map walk is the parked-raw-bytes
dependency (docs/wso/import-parked/57F640.json) ours cannot spell yet.

Ours is the compiler's deleting destructor
??_ECProjectileWhirlwind@@UAEPAXI@Z (the class lives in
src/CProjectileSingleTarget.h, empty braces in src/CProjectile.cpp).

Stubs: the inner complete dtor (exe 0x57F780; ours the map-named
CProjectileWhirlwind::~CProjectileWhirlwind, i.e. the UAE virtual
??1CProjectileWhirlwind@@UAE@XZ) and operator delete ('free' action,
NOT inline_ok -- exe 0x7FC984, ours ??3@YAXPAX@Z, the unsized form
both sides use here).  vptr_norm (neither thunk stores a vtable, but
the chain under them does and is stubbed); thiscall with the flags
dword on the stack (callee pops, ret 4); returns 'ptr'.

Sets cover both flags arms: 0 (no free) and 1 (free of this).
"""

import struct

CASE = {
    'name': 'CProjectileWhirlwind::~CProjectileWhirlwind',
    'short': 'CProjectileWhirlwind::dtor',
    'exe': 0x57F760,
    'ours': '??_ECProjectileWhirlwind@@UAEPAXI@Z',
    'convention': 'thiscall',
    'this_class': 'CProjectileWhirlwind',
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'comp_orig': 0x57F780,
              'comp_ours': ('map', 'CProjectileWhirlwind::~CProjectileWhirlwind'),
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
    m.add_stub({'name': 'CProjectileWhirlwind::~CProjectileWhirlwind (complete)',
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

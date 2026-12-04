"""0x574D50 CProjectileArea85024C::CProjectileArea85024C(this) -- effect 274
sunray-carrier ctor (evidence docs/evidence/574D50.md); ported in tree.

Vanilla: `mov eax,[0x84f1bc]; push eax; call 0x56edd0; mov [esi],0x85024c;
mov dword [esi+0x4d4],0xa; mov dword [esi+0x4dc],0xa;
mov dword [esi+0x4d8],0; mov dword [esi+0x4c0],0x145;
mov word [esi+0x2ae],0x96; ret` -- the base ctor gets the pool WORD
(256), then pure field stores: m_nTriggerInterval=10 (0x4D4),
m_nHitModulus=10 (0x4DC), m_nTriggerCountdown=0 (0x4D8),
m_nDuration=325 (0x4C0), m_nRadius=150 (0x2AE, WORD).  The pool read is
a real image read on the exe side; ours (src/CProjectile.cpp
`// 0x574D50`) calls CProjectileArea(0x100) and uses the literals --
same values, and ours' source store order (4D4, 4DC, 4D8, 4C0, 2AE)
matches the exe's post-vptr-drop sequence exactly (no fusing: the exe
walks backwards 4D4->4DC->4D8->4C0->2AE).

The base ctor is stubbed on both sides (exe 0x56EDD0; ours the exact
mangled WORD ctor ??0CProjectileArea@@QAE@G@Z), NOT inline_ok so the
256 argument is compared on the call (the c574970 family contract).
field_mapped through CProjectileArea: all five field writes compared at
each side's own offsets; vtable stamps normalize (vptr_norm).  No stack
args; returns 'ptr' (eax = this).
"""

CASE = {
    'name': 'CProjectileArea85024C::CProjectileArea85024C',
    'short': 'CProjectileArea85024C::ctor',
    'exe': 0x574D50,
    'ours': 'CProjectileArea85024C::CProjectileArea85024C',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x700,
    'members': ('m_nTriggerInterval', 'm_nHitModulus', 'm_nTriggerCountdown',
                'm_nDuration', 'm_nRadius'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {'base_orig': 0x56EDD0,
              'base_ours': ('map', '??0CProjectileArea@@QAE@G@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.add_stub({'name': 'CProjectileArea::CProjectileArea', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 'ecx'})
    return m


SETS = {
    'set1-ctor': dict(),
}

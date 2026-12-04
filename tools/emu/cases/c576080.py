"""0x576080 CProjectileArea8507C8::CProjectileArea8507C8(this) -- effect 350
area strike ctor (the one-shot dual-gather, evidence docs/evidence/576080.md).

Vanilla (33 bytes, branch-free): `mov eax,[0x84f1bc]; push eax;
call 0x56edd0; mov [esi],0x8507c8; mov word [esi+0x2ae],0x1c2; ret` --
the base ctor gets the pool WORD 0x84F1BC (256), the leaf then stamps
its vtable 0x8507C8 and stores m_nRadius = 450.  The pool read is a real
image read on the exe side (the emu maps the whole iwd2.exe image); ours
(src/CProjectile.cpp `// 0x576080`) calls CProjectileArea(0x100) and
stores the literal 450 -- same values.

The base ctor is stubbed on both sides (exe 0x56EDD0; ours the exact
mangled WORD ctor ??0CProjectileArea@@QAE@G@Z), NOT inline_ok so the
256 argument is compared on the call (the c574970 family contract).
field_mapped through CProjectileArea: the leaf's m_nRadius word write
is compared at each side's own offset; the vtable stamps normalize
(vptr_norm).  No stack args; returns 'ptr' (eax = this).
"""

CASE = {
    'name': 'CProjectileArea8507C8::CProjectileArea8507C8',
    'short': 'CProjectileArea8507C8::ctor',
    'exe': 0x576080,
    'ours': 'CProjectileArea8507C8::CProjectileArea8507C8',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x700,
    'members': ('m_nRadius',),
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

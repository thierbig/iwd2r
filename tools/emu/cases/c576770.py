"""0x576770 CProjectileArea850864::CProjectileArea850864(this) -- effect 355
warrior-gated one-shot strike ctor (evidence docs/evidence/576770.md).

Vanilla (32 bytes, branch-free): `mov eax,[0x84f1bc]; push eax;
call 0x56edd0; mov word [esi+0x2ae],0x1c2; mov [esi],0x850864; ret` --
the VC6-flattened chain: the exe calls the AREA BASE 0x56EDD0 directly
with the pool WORD (256) and re-stores m_nRadius = 450 itself.  Ours
(src/CProjectile.cpp `// 0x576770`, parity_waiver task81) chains to the
parent CProjectileArea8507C8() instead, whose end state is identical:
the parent is pool 0x100 + radius 450 + its own (normalized) vtable
stamp.

Only the AREA BASE ctor is stubbed on both sides (exe 0x56EDD0; ours
??0CProjectileArea@@QAE@G@Z), NOT inline_ok so the 256 argument is
compared on the call (the c574970 family contract); ours' parent ctor
CProjectileArea8507C8 therefore runs NATIVE -- its compiled body is
exactly the stubbed base call + the m_nRadius 450 store + the vptr, so
the measured (post-vptr_norm) write streams match the exe's flat shape.
field_mapped through CProjectileArea; no stack args; returns 'ptr'.
"""

CASE = {
    'name': 'CProjectileArea850864::CProjectileArea850864',
    'short': 'CProjectileArea850864::ctor',
    'exe': 0x576770,
    'ours': 'CProjectileArea850864::CProjectileArea850864',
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

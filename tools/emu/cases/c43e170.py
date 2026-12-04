"""0x43E170 CMessageSpellHitEffectSecondaryProjectile::GetCommType -- BROADCAST_FORCED.

Evidence docs/evidence/43E170.md: the exe folds every BROADCAST_FORCED
GetCommType into one body (`mov ax, word ptr [0x84820e]; ret`,
annotated listing 0x43e170/0x43e176; objdump 66 a1 0e 82 84 00 / c3);
the SHORT table at 0x848208 reads [1, 2, 3, 4, 5, 0xFFFF], so
0x84820E holds 4 = CMessage::BROADCAST_FORCED (src/CMessage.cpp:76).
The new class's vtable slot points at this same shared body already
used by CMessageContainerStatus and CMessageDisplayText; ours is one
`return BROADCAST_FORCED;` copy (src/CMessage.cpp // 0x504C40 marker
-- the fork's per-class label; the folded exe body is what all of them
share at runtime).  returns 'u16' pins the SHORT; one set.
"""

CASE = {
    'name': 'CMessageSpellHitEffectSecondaryProjectile::GetCommType',
    'short': 'CMessageSpellHitEffectSecondaryProjectile::GetCommType',
    'exe': 0x43E170,
    'ours': '?GetCommType@CMessageSpellHitEffectSecondaryProjectile@@UAEFXZ',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])


SETS = {
    'set1-const': dict(),
}

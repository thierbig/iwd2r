"""0x56FEC0 CProjectileAreaExplosion3::GetChanceRange(this) -- the 10000
(100.00%) scatter chance of the third explosion projectile type.

Evidence docs/evidence/56FEC0.md: `mov eax,0x2710; ret` -- the range
chance is hardcoded, no field read (the whole CProjectileArea hierarchy
reports its chance through this vtable slot; only Explosion3 returns the
max).  Ours (src/CProjectileArea.cpp:1751) `return 10000;` -- 0x2710.
returns 'u32' pins EAX==10000; one set.
"""

CASE = {
    'name': 'CProjectileAreaExplosion3::GetChanceRange',
    'short': 'GetChanceRange',
    'exe': 0x56FEC0,
    'ours': '?GetChanceRange@CProjectileAreaExplosion3@@QAEHXZ',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])


SETS = {
    'set1-const': dict(),
}

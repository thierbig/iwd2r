"""0x5297D0 CProjectileSingleTarget::GetField_E6(this) -- the projectile's
DWORD at +0xE6 (inherited from CProjectile), read by sparkle/color paths.

Evidence docs/evidence/5297D0.md: `mov eax,[ecx+0xE6]; ret` -- plain
dword load of the base-class field, no parse gate.  Ours
(src/CProjectileBAM.cpp:697) `return field_E6;` -- the same field at the
same /* 00E6 */ offset (declared in the shared CProjectile base,
src/CProjectile.h:62).  field_mapped through CProjectileSingleTarget so
the inherited offset resolves on both sides; each set seeds the field at
that side's own offset.  Sets cover zero, the sign bit, and all-ones.
"""

import struct

CASE = {
    'name': 'CProjectileSingleTarget::GetField_E6',
    'short': 'SingleTarget::GetField_E6',
    'exe': 0x5297D0,
    'ours': '?GetField_E6@CProjectileSingleTarget@@UAEIXZ',
    'convention': 'thiscall',
    'this_class': 'CProjectileSingleTarget',
    'this_size': 0x130,
    'members': ('field_E6',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x130)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x130, [])
    m.set_this(ctx['off'][side]['field_E6'],
               struct.pack('<I', inp['field_E6']))
    return m


SETS = {
    'set1-zero':    dict(field_E6=0),
    'set2-signbit': dict(field_E6=0x80000000),
    'set3-ones':    dict(field_E6=0xFFFFFFFF),
}

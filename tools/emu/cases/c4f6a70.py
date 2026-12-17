"""CMessageProjectileTrailingVFX::GetMsgSubType (exe 0x4F6A70).

The exe body is the tiny byte-table read shared by all the tiny
GetMsgSubType overrides: `mov al, [.rdata byte]; ret`, here reading the
BYTE at 0x84CF2D (86 = MSG_SUBTYPE_CMESSAGE_PROJECTILE_TRAILING_VFX).
Ours returns the CBaldurMessage constant of the same value. The method
never dereferences this.
"""

CASE = {
    'name': 'CMessageProjectileTrailingVFX::GetMsgSubType',
    'short': 'CMessageProjectileTrailingVFX::GetMsgSubType',
    'exe': 0x4f6a70,
    'ours': '?GetMsgSubType@CMessageProjectileTrailingVFX@@UAEEXZ',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])


SETS = {'set1-const': dict()}

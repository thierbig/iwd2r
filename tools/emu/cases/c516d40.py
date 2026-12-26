"""0x516D40 CMessageSpellLevelImmumityUpdate::GetMsgSubType() -> BYTE.

Three-instruction image getter (exe 0x516D40..0x516D46):
    mov al, byte ptr [0x84CF3F] ; ret
The image byte is 104 (0x68, MSG_SUBTYPE_CMESSAGE_SPELL_LEVEL_IMMUNITIES_
UPDATE); each side reads its own image, so no fixture -- the comparison
surface is the u8 return alone. The exe folds (/OPT:ICF) this one body
onto CMessageProjectileImmumityUpdate's slot too (vtables 0x84D548 and
0x84D580); ours mirrors the fold by defining the same constant on both
classes.
this is never touched; this_size is the class's exe extent (0x34: body
0x0C + CImmunitiesSpellLevel 0x28).
"""

CASE = {
    'name': 'CMessageSpellLevelImmumityUpdate::GetMsgSubType',
    'short': 'CMsgSpellLvlImm-GetMsgSubType',
    'exe': 0x516D40,
    'ours': 'CMessageSpellLevelImmumityUpdate::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageSpellLevelImmumityUpdate',
    'this_size': 0x34,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x34)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x34, [])


SETS = {
    # single arm -- constant read, no inputs
    'set1-constant': dict(),
}

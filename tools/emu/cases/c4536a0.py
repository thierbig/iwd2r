"""CMessageSetAreaExplored::GetMsgSubType (exe 0x4536A0) - BYTE thiscall(), a virtual: the subtype byte of the message on the wire.

The body is one load of the image byte 0x84CF49, which holds 0x72; ours loads its own constant.
No input: the whole result is the returned value.
"""

CASE = {
    'name': 'CMessageSetAreaExplored::GetMsgSubType',
    'short': 'CMessageSetAreaExplored::GetMsgSubType',
    'exe': 0x4536a0,
    'ours': ('map', '?GetMsgSubType@CMessageSetAreaExplored@@UAEEXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}

SETS = {'constant': dict()}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    return Machine(side, pe, addrs[side], 'thiscall', blk_alloc(0x10), 0x10, [])

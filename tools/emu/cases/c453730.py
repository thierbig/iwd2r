"""CMessageSetAreaRestEncounter::GetMsgSubType (exe 0x453730) - BYTE thiscall(), a virtual: the subtype byte of the message on the wire.

The body is one load of the image byte 0x84CF45, which holds 0x6e; ours loads its own constant.
No input: the whole result is the returned value.
"""

CASE = {
    'name': 'CMessageSetAreaRestEncounter::GetMsgSubType',
    'short': 'CMessageSetAreaRestEncounter::GetMsgSubType',
    'exe': 0x453730,
    'ours': ('map', '?GetMsgSubType@CMessageSetAreaRestEncounter@@UAEEXZ'),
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

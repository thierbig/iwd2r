"""0x40A0D0 CMessageDoorOpen::GetCommType(this) -- SEND.

Evidence docs/evidence/40A0D0.md: `mov ax,ds:0x848208; ret` (objdump
0x40a0d0: 66 a1 08 82 84 00 / c3) -- the SHORT comm-type table at
0x848208 holds 1 = CMessage::SEND (our src/CMessage.cpp
`const SHORT CMessage::SEND = 1;`).  The KNO arm of CGameDoor::AddEffect
(0x486860) constructs the message; Send routes it.  returns 'u16' pins
the SHORT; one set.
"""

CASE = {
    'name': 'CMessageDoorOpen::GetCommType',
    'short': 'CMessageDoorOpen::GetCommType',
    'exe': 0x40A0D0,
    'ours': '?GetCommType@CMessageDoorOpen@@UAEFXZ',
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

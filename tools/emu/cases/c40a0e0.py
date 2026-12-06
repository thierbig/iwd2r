"""0x40A0E0 CMessageDoorOpen::GetMsgType(this) -- message-type byte.

Evidence docs/evidence/40A0E0.md: `mov al,ds:0x84ced6; ret` (objdump
0x40a0e0: a0 d6 ce 84 00 / c3) -- the VC6 build loads the type constant
from .rdata = CBaldurMessage::MSG_TYPE_CMESSAGE.  No field is read and
ECX is untouched; ours returns the matching constant (the knock test in
tests/test_ai.cpp posts this message through the same getter).
returns 'u8' pins the byte; one set.
"""

CASE = {
    'name': 'CMessageDoorOpen::GetMsgType',
    'short': 'CMessageDoorOpen::GetMsgType',
    'exe': 0x40A0E0,
    'ours': '?GetMsgType@CMessageDoorOpen@@UAEEXZ',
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


SETS = {
    'set1-const': dict(),
}

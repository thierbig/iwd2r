"""0x43E060 CMessageDisplayText::GetMsgSubType() -> BYTE.

Two-instruction constant getter (exe 0x43E060..0x43E062):
    mov al, ds:0x84CEE7 ; ret
The image dword at 0x84CEE7 is 16 (MSG_SUBTYPE_CMESSAGE_DISPLAY_TEXT);
each side reads its own image, so no fixture -- the comparison surface
is the u8 return alone.  this is never touched (virtual call site passes
it, the body ignores it); this_size is the exe's real CMessageDisplayText
extent per src/CMessage.h comments, no members declared.

Ours returned 15 until the constant table was fixed 2026-11-24
(docs/evidence/43E060.md); this case pins it.
"""

CASE = {
    'name': 'CMessageDisplayText::GetMsgSubType',
    'short': 'CMessageDisplayText-GetMsgSubType',
    'exe': 0x43E060,
    'ours': 'CMessageDisplayText::GetMsgSubType',
    'convention': 'thiscall',
    'this_class': 'CMessageDisplayText',
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x1C)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x1C, [])


SETS = {
    # single arm -- constant read, no inputs
    'set1-constant': dict(),
}

"""0x453630 CMessageFloatText::GetMsgSubType(this) -- subtype byte 91.

Evidence docs/evidence/453630.md: `return 0x5b` (Ghidra) -- the VC6 build is
the `mov al, ds:<.rdata>; ret` getter shape (see the twin 0x4534B0
disassembly, objdump a0 46 cf 84 00 / c3).  No field is read and ECX is
untouched; ours returns CBaldurMessage::MSG_SUBTYPE_CMESSAGE_FLOAT_TEXT.
returns 'u8' pins the byte.  The second set pre-fills `this` with garbage to
prove neither side reads a field.
"""

CASE = {
    'name': 'CMessageFloatText::GetMsgSubType',
    'short': 'CMessageFloatText::GetMsgSubType',
    'exe': 0x453630,
    'ours': 'CMessageFloatText::GetMsgSubType',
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
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    fill = inp.get('fill')
    if fill:
        m.uc.mem_write(this, bytes([fill]) * 0x10)
    return m


SETS = {
    'set1-zeroed': dict(),
    'set2-garbage-this': dict(fill=0x9E),
}

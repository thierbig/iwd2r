"""0x453480 CMessageFamiliarAdd::GetMsgSubType(this) -- subtype byte 80.

Evidence docs/evidence/453480.md: `return 0x50` (Ghidra) -- the VC6 build is
the `mov al, ds:<.rdata>; ret` getter shape (see the twin 0x4534B0
disassembly, objdump a0 46 cf 84 00 / c3).  No field is read and ECX is
untouched; ours returns CBaldurMessage::MSG_SUBTYPE_CMESSAGE_FAMILIAR_ADD.
returns 'u8' pins the byte.  The second set pre-fills `this` with garbage to
prove neither side reads a field.
"""

CASE = {
    'name': 'CMessageFamiliarAdd::GetMsgSubType',
    'short': 'CMessageFamiliarAdd::GetMsgSubType',
    'exe': 0x453480,
    'ours': 'CMessageFamiliarAdd::GetMsgSubType',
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
    'set2-garbage-this': dict(fill=0x5C),
}

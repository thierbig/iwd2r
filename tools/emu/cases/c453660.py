"""0x453660 CMessage92::GetMsgSubType(this) -- subtype byte 92.

Evidence docs/evidence/453660.md: `return 0x5c` (Ghidra) -- the VC6 build is
the `mov al, ds:<.rdata>; ret` getter shape (see the twin 0x4534B0
disassembly, objdump a0 46 cf 84 00 / c3).  No field is read and ECX is
untouched; ours returns CBaldurMessage::MSG_SUBTYPE_CMESSAGE_92.  returns
'u8' pins the byte.  The second set pre-fills `this` with garbage to prove
neither side reads a field.
"""

CASE = {
    'name': 'CMessage92::GetMsgSubType',
    'short': 'CMessage92::GetMsgSubType',
    'exe': 0x453660,
    'ours': 'CMessage92::GetMsgSubType',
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
    'set2-garbage-this': dict(fill=0x44),
}

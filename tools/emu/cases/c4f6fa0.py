"""0x4F6FA0 CMessage117::GetMsgSubType -- differential case.

BYTE GetMsgSubType() (thiscall virtual, `ret`; BYTE -> al).

exe-verified (capstone /tmp/t105/exe117ctor.txt): the whole body is
`mov al, byte ptr [0x84cf4c]; ret` -- the class-static
CBaldurMessage::MSG_SUBTYPE_CMESSAGE_117 = 117 (defined 0x4F6F6D-region
initializer; the const lives in exe .rdata at 0x84CF4C).  Ours is the same
shape: src/CMessage.cpp defines the const (0x84CF4C citation comment) and
GetMsgSubType returns it, so ours' compiled body also reads its own .rdata
byte.  `this` is never touched -- an untouched zero-filled block on both
sides keeps the state compare focused on the return value.
"""

CASE = {
    'name': 'CMessage117::GetMsgSubType',
    'short': 'msg117 subtype',
    'exe': 0x4F6FA0,
    'ours': ('map', '?GetMsgSubType@CMessage117@@UAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessage117',
    'this_size': 0x28,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'vptr_norm': True,
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.set_this(0, b'\x00' * size)
    return m


SETS = {
    'set1': dict(),
}

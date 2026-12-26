"""0x4f5240 CMessageClearActions::CMessageClearActions(caller, target) --
ctor.

Evidence docs/evidence/4F5240.md: thiscall ret 8; pure field placement --
vptr 0x848bcc (vptr_norm), base CMessage(caller, target) at +4 (target)
and +8 (caller), nothing else (src/CMessage.h: CMessageClearActions has
no members, size 0xC).  Ours is the identical base-ctor call.  Clone of
c4bd900.  Sets: plain, zero, extreme.
"""

CASE = {
    'name': 'CMessageClearActions::CMessageClearActions',
    'short': 'ClearActions ctor: vptr + base(caller,target), no members',
    'exe': 0x4f5240,
    'ours': 'CMessageClearActions::CMessageClearActions',
    'convention': 'thiscall',
    'this_class': 'CMessageClearActions',
    'this_size': 0xC,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    import struct
    cb = blk_alloc(4)
    tb = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('caller', cb, 4, 'val'), ('target', tb, 4, 'val')])
    m.uc.mem_write(cb, struct.pack('<I', inp['caller']))
    m.uc.mem_write(tb, struct.pack('<I', inp['target']))
    return m


SETS = {
    'set1-plain': dict(caller=0x11223344, target=0x55667788),
    'set2-zero': dict(caller=0, target=0),
    'set3-extreme': dict(caller=0xFFFFFFFF, target=0x80000000),
}

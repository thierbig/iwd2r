"""CBaldurMessage::GetDialogReplyUpdates (exe 0x4F4F70) - returns m_nDialogReplyUpdates.

`mov eax,[ecx+0xd6]`: the whole INT.  The neighbours are
filled with 0xEE, so a wrong offset or width reads something else.
"""
import struct

CASE = {
    'name': 'CBaldurMessage::GetDialogReplyUpdates',
    'short': 'CBaldurMessage GetDialogReplyUpdates',
    'exe': 0x4F4F70,
    'ours': ('map', '?GetDialogReplyUpdates@CBaldurMessage@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,
    'members': ('m_nDialogReplyUpdates',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(size), size, [])
    m.set_this(0, b'\xEE' * size)
    m.set_this(ctx['off'][side]['m_nDialogReplyUpdates'], struct.pack('<I', inp['v']))
    return m


SETS = {
    'zero': dict(v=0),
    'one': dict(v=1),
    'high': dict(v=0x80000001),
}

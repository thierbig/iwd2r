"""CBaldurMessage::GetDialogRequestPending (exe 0x4F4F50) - returns m_bDialogRequestPending.

`mov al,[ecx+0xd3]`: only AL is the BOOLEAN result.  The neighbours are
filled with 0xEE, so a wrong offset or width reads something else.
"""
import struct

CASE = {
    'name': 'CBaldurMessage::GetDialogRequestPending',
    'short': 'CBaldurMessage GetDialogRequestPending',
    'exe': 0x4F4F50,
    'ours': ('map', '?GetDialogRequestPending@CBaldurMessage@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,
    'members': ('m_bDialogRequestPending',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(size), size, [])
    m.set_this(0, b'\xEE' * size)
    m.set_this(ctx['off'][side]['m_bDialogRequestPending'], struct.pack('<B', inp['v']))
    return m


SETS = {
    'zero': dict(v=0),
    'one': dict(v=1),
    'high': dict(v=0xFF),
}

"""CBaldurMessage::SetDialogReplyUpdates (exe 0x4F4F80) - void thiscall(INT).

One dword store of the argument at +0xD6 (unaligned), `ret 4`.
"""
import struct

CASE = {
    'name': 'CBaldurMessage::SetDialogReplyUpdates',
    'short': 'CBaldurMessage SetDialogReplyUpdates',
    'exe': 0x4F4F80,
    'ours': ('map', '?SetDialogReplyUpdates@CBaldurMessage@@QAEXH@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,
    'members': ('m_nDialogReplyUpdates',),
    'field_mapped': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this, arg = blk_alloc(size), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [('nValue', arg, 4, 'val')])
    m.set_this(0, b'\xEE' * size)
    m.set_arg('nValue', 0, struct.pack('<I', inp['v']))
    return m


SETS = {
    'zero': dict(v=0),
    'three': dict(v=3),
    'negative': dict(v=0xFFFFFFFF),
    'bytes': dict(v=0x12345678),
}

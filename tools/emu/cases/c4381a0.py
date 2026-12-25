"""CBaldurMessage::CleanLeaveAreaLuaRequest (exe 0x4381A0) - void thiscall().

Three byte stores of 0, in the order +0xDA, +0xDC, +0xDB
(request pending, reply value, reply returned); no reads, no calls.  The
object starts filled with 0xAA, so a store of the wrong width or offset shows
in the compared write list.
"""

CASE = {
    'name': 'CBaldurMessage::CleanLeaveAreaLuaRequest',
    'short': 'CBaldurMessage CleanLeaveAreaLuaRequest',
    'exe': 0x4381A0,
    'ours': ('map', '?CleanLeaveAreaLuaRequest@CBaldurMessage@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,
    'members': ('m_bLeaveAreaLuaRequestPending', 'm_nLeaveAreaLuaReplyValue', 'm_bLeaveAreaLuaReplyReturned'),
    'field_mapped': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(size), size, [])
    m.set_this(0, bytes([inp['fill']]) * size)
    return m


SETS = {
    'pending': dict(fill=0xAA),
    'ones': dict(fill=0x01),
    'clean': dict(fill=0x00),
}

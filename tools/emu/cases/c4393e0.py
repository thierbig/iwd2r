"""CBaldurMessage::CleanLeaveAreaNameRequest (exe 0x4393E0) - void thiscall().

Three byte stores of 0, in the order +0xDD, +0xDF, +0xDE
(request pending, reply value, reply returned); no reads, no calls.  The
object starts filled with 0xAA, so a store of the wrong width or offset shows
in the compared write list.
"""

CASE = {
    'name': 'CBaldurMessage::CleanLeaveAreaNameRequest',
    'short': 'CBaldurMessage CleanLeaveAreaNameRequest',
    'exe': 0x4393E0,
    'ours': ('map', '?CleanLeaveAreaNameRequest@CBaldurMessage@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,
    'members': ('m_bLeaveAreaNameRequestPending', 'm_nLeaveAreaNameReplyValue', 'm_bLeaveAreaNameReplyReturned'),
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

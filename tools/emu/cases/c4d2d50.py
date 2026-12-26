"""0x4D2D50 CUIPanel::sub_4D2D50

A non-zero dword at +0x112 is consumed: flag 1 of +0x3C is set, +0x112 is
cleared, returns 1; otherwise nothing is touched and it returns 0.
"""
import struct

CASE = {
    'name': 'CUIPanel::sub_4D2D50',
    'short': 'CUIPanel::sub_4D2D50',
    'exe': 0x4D2D50,
    'ours': ('map', '?sub_4D2D50@CUIPanel@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x116,
    'members': ('m_wFlags', 'field_112'),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make
    m, _ = make(CASE, side, pe, addrs, ctx, {
        'm_wFlags': struct.pack('<H', inp['flags']),
        'field_112': struct.pack('<i', inp['pending'])})
    return m


SETS = {
    'idle':    dict(pending=0, flags=0x10),
    'pending': dict(pending=1, flags=0x8010),
    'any':     dict(pending=0x100, flags=1),     # a full dword test
}

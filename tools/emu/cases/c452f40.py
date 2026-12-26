"""0x452F40 CMultiplayerSettings::GetListenToJoinOption()

Returns m_bJoinRequests.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::GetListenToJoinOption',
    'short': 'mpset GetListenToJoinOption',
    'exe': 0x452F40,
    'ours': ('map', '?GetListenToJoinOption@CMultiplayerSettings@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [])


SETS = {
    'on': dict(this=mp.fields(m_bJoinRequests=1)),
    'off': dict(fill=1, this=mp.fields(m_bJoinRequests=0)),
    'is-2': dict(this=mp.fields(m_bJoinRequests=2)),
}

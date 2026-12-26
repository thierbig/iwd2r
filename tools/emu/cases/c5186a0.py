"""0x5186A0 CMultiplayerSettings::sub_5186A0()

Counts the players whose level-up-screen mark is set.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::sub_5186A0',
    'short': 'mpset sub_5186A0',
    'exe': 0x5186A0,
    'ours': ('map', '?sub_5186A0@CMultiplayerSettings@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [])


SETS = {
    'none': {},
    'some': dict(this=mp.fields(field_B2=(0, 1, 0, 2, 0xFF, 0))),
    'all': dict(this=mp.fields(field_B2=(1,) * 6)),
    'neighbours': dict(fill=1, this=mp.fields(field_B2=(0,) * 6)),
}

"""0x518F90 CMultiplayerSettings::SetRestrictStoreOption(bRestrictStore)

The host stores the option and sends the settings, a client asks the server.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::SetRestrictStoreOption',
    'short': 'mpset SetRestrictStoreOption',
    'exe': 0x518F90,
    'ours': ('map', '?SetRestrictStoreOption@CMultiplayerSettings@@QAEXE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [('bRestrictStore', mp.flag(inp['value']))])


SETS = {
    'on': dict(value=1),
    'off': dict(value=0, fill=1),
    'client': dict(value=1, host=0),
    'closed': dict(value=1, open=0),
}

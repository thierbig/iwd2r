"""0x518EB0 CMultiplayerSettings::SetImportingCharacterOption(nImportingBitField)

Accepts 7 (all), 3 (experience and statistics) and 1 (statistics); anything
else asserts.  The host stores it and sends the settings, a client asks the
server.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::SetImportingCharacterOption',
    'short': 'mpset SetImportingCharacterOption',
    'exe': 0x518EB0,
    'ours': ('map', '?SetImportingCharacterOption@CMultiplayerSettings@@QAEXE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [('nImportingBitField', mp.flag(inp['bits']))])


SETS = {
    **{f'host-{n}': dict(bits=n) for n in (7, 3, 1)},
    'client': dict(bits=3, host=0),
    'closed': dict(bits=7, open=0),
    **{f'bad-{n}': dict(bits=n, assert_text=False) for n in (0, 2, 4, 5, 6, 8)},
}

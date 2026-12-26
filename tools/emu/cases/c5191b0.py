"""0x5191B0 CMultiplayerSettings::SetCharacterCreationLocation(sAreaName, ptStart)

The host stores the area name and the start point for new characters, then
sends the settings.  Both arguments come by value; the callee destroys the
string on every path.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::SetCharacterCreationLocation',
    'short': 'mpset SetCharacterCreationLocation',
    'exe': 0x5191B0,
    'ours': ('map', '?SetCharacterCreationLocation@CMultiplayerSettings@@QAEXVCString@@VCPoint@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [('sAreaName', inp['name']), ('x', inp['x']), ('y', inp['y'])])


W = dict(name=b'AR3000', x=1200, y=-7)

SETS = {
    'host': W,
    'empty-name': dict(W, name=b''),
    'client': dict(W, host=0),
    'closed': dict(W, open=0),
}

"""0x517850 CMultiplayerSettings::Marshal(ppData, pdwSize)

Writes the settings into a new block of GetDataSize() bytes: the image that
goes to the clients and into the save.  The block is compared byte for byte
(it is heap memory, part of the final state), with the size, the two out
parameters and m_bRefreshCharacters, which the function clears.  Player ids
come through the real GetPlayerID (an invisible player gives 0), the kicked
ids from field_772, the gore levels from the game's options.  An area name
over 8 characters is cut, a shorter one is padded with zero.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::Marshal',
    'short': 'mpset Marshal',
    'exe': 0x517850,
    'ours': ('map', '?Marshal@CMultiplayerSettings@@QAEXPAPAEPAI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [('ppData&', bytes(4)), ('pdwSize&', bytes(4))])


THIS = {i: bytes((i * 7 + 3 & 0xFF,)) for i in range(mp.THIS_SIZE)}

SETS = {
    'plain': dict(this=THIS),
    'zeroed': {},
    'kicked': dict(this=THIS, kicked=(0, 0x202, 0, 0, 0x404, 1), visible=(1, 0, 1, 1, 0, 0)),
    'gore': dict(this=THIS, gore=0x01020304, goreopt=0x05060708),
    'area-empty': dict(this=THIS, area=b''),
    'area-8': dict(this=THIS, area=b'ABCDEFGH'),
    'area-12': dict(this=THIS, area=b'ABCDEFGHIJKL'),
}

"""0x5175F0 CMultiplayerSettings::GetDataSize()

7 permission sets of TOTAL_PERMISSIONS (0x84C534) bytes and 151 more: 207.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::GetDataSize',
    'short': 'mpset GetDataSize',
    'exe': 0x5175F0,
    'ours': ('map', '?GetDataSize@CMultiplayerSettings@@QAEIXZ'),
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


SETS = {'size': {}}

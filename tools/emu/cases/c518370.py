"""0x518370 CMultiplayerSettings::GetPlayerReady(PLAYER_ID playerID)

Whether an id is in the ready list; id 0 matches a free entry.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::GetPlayerReady',
    'short': 'mpset GetPlayerReady',
    'exe': 0x518370,
    'ours': ('map', '?GetPlayerReady@CMultiplayerSettings@@QAEEI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [('playerID', inp['id'])])


LIST = mp.fields(m_pnPlayerReady=(0x303, 0, 0, 0, 0, 0x101))
FULL = mp.fields(m_pnPlayerReady=(1, 2, 3, 4, 5, 6))

SETS = {
    'first': dict(this=LIST, id=0x303),
    'last': dict(this=LIST, id=0x101),
    'absent': dict(this=LIST, id=0x202),
    'zero': dict(this=LIST, id=0),
    'zero-full-list': dict(this=FULL, id=0),
}

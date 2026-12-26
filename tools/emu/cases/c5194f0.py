"""0x5194F0 CMultiplayerSettings::SetServerOnLoadGame(localPlayerID)

Keeps the six controllers aside and gives every slot to one player.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::SetServerOnLoadGame',
    'short': 'mpset SetServerOnLoadGame',
    'exe': 0x5194F0,
    'ours': ('map', '?SetServerOnLoadGame@CMultiplayerSettings@@QAEXI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [('localPlayerID', inp['id'])])


THIS = mp.fields(m_pnCharacterControlledByPlayer=(1, 2, 3, 4, 5, 0x60000006))

SETS = {
    'load': dict(this=THIS, id=0x101),
    'zero': dict(this=THIS, id=0),
}

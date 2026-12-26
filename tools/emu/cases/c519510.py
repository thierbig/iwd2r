"""0x519510 CMultiplayerSettings::ResetServerOnLoadGame()

Puts the six controllers back that SetServerOnLoadGame kept.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::ResetServerOnLoadGame',
    'short': 'mpset ResetServerOnLoadGame',
    'exe': 0x519510,
    'ours': ('map', '?ResetServerOnLoadGame@CMultiplayerSettings@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [])


THIS = mp.fields(m_pnCharacterControlledByPlayer=(9,) * 6,
                 m_pnLoadGameControlledByPlayer=(1, 2, 3, 4, 5, 0x60000006))

SETS = {
    'restore': dict(this=THIS),
    'zero': dict(fill=1, this=mp.fields(m_pnLoadGameControlledByPlayer=(0,) * 6)),
}

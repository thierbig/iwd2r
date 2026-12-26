"""0x517610 CMultiplayerSettings::InitializeSettings()

Every permission of every player on, except LEADER for players 1..5 when a
service provider is chosen (the default set ends with player 5's values);
nobody ready, no characters; on the host its own id in every party slot,
else 0; the options at their defaults; the difficulty from the ini file
(default 3, out of 1..5 is 3) with its two multipliers.  The object starts
filled with 0x5A, so the bytes the function leaves alone show: m_ptAreaStart,
m_pnLoadGameControlledByPlayer and field_B2.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::InitializeSettings',
    'short': 'mpset InitializeSettings',
    'exe': 0x517610,
    'ours': ('map', '?InitializeSettings@CMultiplayerSettings@@QAEXXZ'),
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


W = dict(fill=0x5A, local=2)

SETS = {
    'host': W,
    'client': dict(W, host=0),
    'host-is-2': dict(W, host=2),
    'no-provider': dict(W, provider=0),
    'provider-1': dict(W, provider=1),
    'no-provider-client': dict(W, provider=0, host=0),
    **{f'difficulty-{n}': dict(W, ini=n) for n in (1, 2, 4, 5, 0, 6)},
    'difficulty-negative': dict(W, ini=-1),
}

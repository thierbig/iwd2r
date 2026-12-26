"""0x518220 CMultiplayerSettings::ResetPermissionsForPlayer(nPlayerSlot, bFlush)

The host copies the default permissions to one player, then sends the
settings when bFlush.  Clients and a closed session do nothing.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::ResetPermissionsForPlayer',
    'short': 'mpset ResetPermissionsForPlayer',
    'exe': 0x518220,
    'ours': ('map', '?ResetPermissionsForPlayer@CMultiplayerSettings@@QAEXHE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [('nPlayerSlot', inp['slot']), ('bFlush', mp.flag(inp['flush']))])


THIS = mp.fields(m_cDefaultPermissions=(1, 0, 1, 1, 0, 2, 0, 1))
W = dict(this=THIS, slot=3, flush=1)

SETS = {
    'reset': W,
    'last-slot': dict(W, slot=5),
    'no-flush': dict(W, flush=0),
    'flush-is-2': dict(W, flush=2),
    'client': dict(W, host=0),
    'closed': dict(W, open=0),
}

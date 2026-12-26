"""0x518050 CMultiplayerSettings::SetPermission(nPlayerSlot, nPermission, bPermissionValue, bFlush)

On the host stores one permission of a player, or of the default set for
slot -1 and slots without a visible player.  LEADER (6) brings all eight
with it and PURCHASING (0) brings DIALOG (2).  The host's own slot always
gets the permission, in the game's copy too; whether the extra grants follow
is decided by the value asked for (kept in bl, 0x518131, tested at
0x518169), so taking one's own LEADER away changes only that byte.  A client
sends the request by player name, empty for the default set.

Slot -1: the exe asks GetPlayerID(-1), which reads the byte in front of the
visibility flags; ours does not ask.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::SetPermission',
    'short': 'mpset SetPermission',
    'exe': 0x518050,
    'ours': ('map', '?SetPermission@CMultiplayerSettings@@QAEXHHEE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [
        ('nPlayerSlot', inp['slot']),
        ('nPermission', inp['perm']),
        ('bPermissionValue', mp.flag(inp['value'])),
        ('bFlush', mp.flag(inp['flush'])),
    ])


LEADER, PURCHASING, DIALOG = 6, 0, 2
W = dict(slot=1, perm=LEADER, value=1, flush=1)

SETS = {
    'leader-on': W,
    'leader-off': dict(W, value=0),
    'leader-is-2': dict(W, value=2),
    'purchasing-on': dict(W, perm=PURCHASING),
    'purchasing-off': dict(W, perm=PURCHASING, value=0),
    'plain': dict(W, perm=4),
    'last': dict(W, perm=7),
    'own-leader-on': dict(W, slot=0),
    'own-leader-off': dict(W, slot=0, value=0),
    'own-purchasing-off': dict(W, slot=0, perm=PURCHASING, value=0),
    'own-dialog-is-2': dict(W, slot=0, perm=DIALOG, value=2),
    'default': dict(W, slot=-1),
    'default-off': dict(W, slot=-1, perm=3, value=0, fill=1, area_after=True),
    'empty-slot': dict(W, slot=5, perm=1),
    'invisible-slot': dict(W, slot=3, perm=1),
    'no-flush': dict(W, flush=0),
    'flush-is-2': dict(W, flush=2),
    'client': dict(W, host=0),
    'client-default': dict(W, host=0, slot=-1, value=0),
    'client-invisible': dict(W, host=0, slot=3, perm=1),
    'closed': dict(W, open=0),
}

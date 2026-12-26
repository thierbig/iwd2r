"""0x518660 CMultiplayerSettings::sub_518660(playerID, a2)

Stores the level-up-screen mark of a player, found with bInvisible TRUE.
Not covered: an id the network does not know, where the exe stores through
index -1 (0x51867F) and ours stores nothing.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::sub_518660',
    'short': 'mpset sub_518660',
    'exe': 0x518660,
    'ours': ('map', '?sub_518660@CMultiplayerSettings@@QAEXIE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [('playerID', inp['id']), ('a2', mp.flag(inp['value']))])


SETS = {
    'first': dict(id=0x101, value=1),
    'third': dict(id=0x303, value=0, fill=1),
    'invisible': dict(id=0x404, value=1),
    'value-is-2': dict(id=0x202, value=2),
}

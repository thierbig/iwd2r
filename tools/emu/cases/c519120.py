"""0x519120 CMultiplayerSettings::SetArbitrationLockStatus(bStatus, a2)

With an open session both sides store the lock; the host also sends it.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::SetArbitrationLockStatus',
    'short': 'mpset SetArbitrationLockStatus',
    'exe': 0x519120,
    'ours': ('map', '?SetArbitrationLockStatus@CMultiplayerSettings@@QAEXEE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [('bStatus', mp.flag(inp['value'])), ('a2', mp.flag(inp['a2']))])


SETS = {
    'lock': dict(value=1, a2=0),
    'unlock': dict(value=0, a2=1, fill=1),
    'client': dict(value=1, a2=1, host=0),
    'host-is-2': dict(value=1, a2=1, host=2),
    'closed': dict(value=1, a2=1, open=0),
}

"""0x519170 CMultiplayerSettings::SetArbitrationLockAllowInput(bAllowInput)

With an open session both sides store the byte; the host also sends it.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::SetArbitrationLockAllowInput',
    'short': 'mpset SetArbitrationLockAllowInput',
    'exe': 0x519170,
    'ours': ('map', '?SetArbitrationLockAllowInput@CMultiplayerSettings@@QAEXE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [('bAllowInput', mp.flag(inp['value']))])


SETS = {
    'on': dict(value=1),
    'off': dict(value=0, fill=1),
    'client': dict(value=1, host=0),
    'host-is-2': dict(value=1, host=2),
    'closed': dict(value=1, open=0),
}

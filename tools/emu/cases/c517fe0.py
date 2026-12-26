"""0x517FE0 CMultiplayerSettings::GetPermission(nPlayerSlot, nPermission)

The player's permission, or the default one for slot -1 and for a slot
without a visible player.  The exe's two range checks can never fail (they
ask for below AND above, 0x517FE6..0x51800C); ours refuses a bad permission
number before the array is read, where the exe asserts in
CGamePermission::GetSinglePermission, so bad numbers are not in the sets.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::GetPermission',
    'short': 'mpset GetPermission',
    'exe': 0x517FE0,
    'ours': ('map', '?GetPermission@CMultiplayerSettings@@QAEEHH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [('nPlayerSlot', inp['slot']), ('nPermission', inp['perm'])])


THIS = {i: bytes((i + 1,)) for i in range(0x38)}
W = dict(this=THIS, slot=1, perm=6)

SETS = {
    **{f'slot-{s}-perm-{p}': dict(W, slot=s, perm=p) for s in (-1, 0, 2) for p in (0, 3, 7)},
    'invisible-player': dict(W, slot=3),
    'empty-slot': dict(W, slot=5),
}

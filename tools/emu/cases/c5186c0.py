"""0x5186C0 CMultiplayerSettings::GetCharacterControlledByPlayer(nCharacterSlot)

The player slot that controls a party slot, through the real
FindPlayerLocationByID(id, FALSE): -1 for nobody, a stranger and an
invisible player.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::GetCharacterControlledByPlayer',
    'short': 'mpset GetCharacterControlledByPlayer',
    'exe': 0x5186C0,
    'ours': ('map', '?GetCharacterControlledByPlayer@CMultiplayerSettings@@QAEHH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [('nCharacterSlot', inp['slot'])])


THIS = mp.fields(m_pnCharacterControlledByPlayer=(0x303, 0x202, 0, 0x404, 0x999, 0x101))

SETS = {f'slot-{n}': dict(this=THIS, slot=n) for n in (0, 1, 2, 3, 4, 5, 6, -1)}

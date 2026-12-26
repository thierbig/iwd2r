"""0x518B60 CMultiplayerSettings::GetCharacterStatus(nCharacterSlot)

The status byte of a party slot; a bad slot asserts.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::GetCharacterStatus',
    'short': 'mpset GetCharacterStatus',
    'exe': 0x518B60,
    'ours': ('map', '?GetCharacterStatus@CMultiplayerSettings@@QAEEH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [('nCharacterSlot', inp['slot'])])


THIS = mp.fields(m_pnCharacterStatus=(1, 0, 2, 0xFF, 5, 6))

SETS = {f'slot-{n}': dict(this=THIS, slot=n) for n in (0, 1, 2, 3, 5, 6, -1)}

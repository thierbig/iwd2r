"""0x518300 CMultiplayerSettings::GetPlayerReady(SHORT nPlayerSlot)

Whether the player in a slot is in the ready list.  A slot without a visible
player gives id 0, which matches any free entry of the list.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::GetPlayerReady',
    'short': 'mpset GetPlayerReady',
    'exe': 0x518300,
    'ours': ('map', '?GetPlayerReady@CMultiplayerSettings@@QAEEF@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [('nPlayerSlot', 0xBEEF0000 | inp['slot'] & 0xFFFF)])


LIST = mp.fields(m_pnPlayerReady=(0x303, 0, 0, 0, 0, 0x101))
FULL = mp.fields(m_pnPlayerReady=(1, 2, 3, 4, 5, 6))

SETS = {
    **{f'slot-{n}': dict(this=LIST, slot=n) for n in (0, 1, 2, 3, 5, 6, -1)},
    'no-player-full-list': dict(this=FULL, slot=4),
}

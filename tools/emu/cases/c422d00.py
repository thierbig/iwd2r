"""0x422D00 CBaldurChitin::Is3DSound.

NULL game gate (returns 0), then CInfGame::Is3DSound 0x5BB800 on the game
with the channel; its answer is returned whole.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::Is3DSound',
    'short': 'Is3DSound',
    'exe': 0x422D00,
    'ours': ('map', '?Is3DSound@CBaldurChitin@@UAEHH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'u32',
    'objects': {'this': 'CBaldurChitin', 'game': 'CInfGame'},
    'extra': {
        'is3d': 0x5bb800,
        'is3d_ours': ('map', '?Is3DSound@CInfGame@@QAEHH@Z'),
    },
    'fields': {
        'm_pObjectGame': ('this', 0x1c54, ('m_pObjectGame',), 4),
    },
    'args': [('nSoundChannel', 'val')],
    'callees': [('CInfGame::Is3DSound', 'is3d', 'thiscall', ['u32'])],
}

build = accessor.builder(CASE)

SETS = {
    'no-game': {'m_pObjectGame': 0, 'nSoundChannel': 3, 'ret': 1},
    'yes': {'m_pObjectGame': '&game', 'nSoundChannel': 3, 'ret': 1},
    'no': {'m_pObjectGame': '&game', 'nSoundChannel': 0xffffffff, 'ret': 0},
    'wide-answer': {'m_pObjectGame': '&game', 'nSoundChannel': 0x14, 'ret': 0x10000},
}

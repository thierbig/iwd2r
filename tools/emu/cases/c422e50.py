"""0x422E50 CBaldurChitin::SetSoundVolumes.

NULL game gate, then CInfGame::ApplyVolumeSliders 0x5C0EA0 with TRUE (a
BOOLEAN: compared as a byte).
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::SetSoundVolumes',
    'short': 'SetSoundVolumes',
    'exe': 0x422E50,
    'ours': ('map', '?SetSoundVolumes@CBaldurChitin@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin', 'game': 'CInfGame'},
    'extra': {
        'apply': 0x5c0ea0,
        'apply_ours': ('map', '?ApplyVolumeSliders@CInfGame@@QAEXE@Z'),
    },
    'fields': {
        'm_pObjectGame': ('this', 0x1c54, ('m_pObjectGame',), 4),
    },
    'callees': [('CInfGame::ApplyVolumeSliders', 'apply', 'thiscall', ['u8'])],
}

build = accessor.builder(CASE)

SETS = {
    'no-game': {'m_pObjectGame': 0},
    'game': {'m_pObjectGame': '&game'},
}

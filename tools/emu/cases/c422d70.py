"""0x422D70 CBaldurChitin::GetEAXActive.

NULL game gate, then the options' environmental-audio flag at
game+0x4472 (m_cOptions 0x43EA + 0x88).
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetEAXActive',
    'short': 'GetEAXActive',
    'exe': 0x422D70,
    'ours': ('map', '?GetEAXActive@CBaldurChitin@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'u32',
    'objects': {'this': 'CBaldurChitin', 'game': 'CInfGame'},
    'extra': {},
    'fields': {
        'm_pObjectGame': ('this', 0x1c54, ('m_pObjectGame',), 4),
        'm_bEnvironmentalAudio': ('game', 0x4472, ('m_cOptions', 'm_bEnvironmentalAudio'), 4),
    },
}

build = accessor.builder(CASE)

SETS = {
    'no-game': {'m_pObjectGame': 0, 'm_bEnvironmentalAudio': 1},
    'zero': {'m_pObjectGame': '&game', 'm_bEnvironmentalAudio': 0},
    'one': {'m_pObjectGame': '&game', 'm_bEnvironmentalAudio': 1},
    'high-bit': {'m_pObjectGame': '&game', 'm_bEnvironmentalAudio': 0x80000000},
    'all-ones': {'m_pObjectGame': '&game', 'm_bEnvironmentalAudio': 0xffffffff},
    'mixed': {'m_pObjectGame': '&game', 'm_bEnvironmentalAudio': 0x12345678},
}

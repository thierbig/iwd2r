"""0x40CB10 CBaldurChitin::GetObjectGame.

`mov eax,[ecx+0x1c54]; ret`: reads m_pObjectGame.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetObjectGame',
    'short': 'GetObjectGame',
    'exe': 0x40CB10,
    'ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'u32',
    'objects': {'this': 'CBaldurChitin'},
    'extra': {},
    'fields': {
        'm_pObjectGame': ('this', 0x1c54, ('m_pObjectGame',), 4),
    },
}

build = accessor.builder(CASE)

SETS = {
    'zero': {'m_pObjectGame': 0},
    'one': {'m_pObjectGame': 1},
    'high-bit': {'m_pObjectGame': 0x80000000},
    'all-ones': {'m_pObjectGame': 0xffffffff},
    'mixed': {'m_pObjectGame': 0x12345678},
}

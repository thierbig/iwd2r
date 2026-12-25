"""0x438550 CBaldurChitin::GetScreenWorld.

`mov eax,[ecx+0x1c88]; ret`: reads m_pEngineWorld.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetScreenWorld',
    'short': 'GetScreenWorld',
    'exe': 0x438550,
    'ours': ('map', '?GetScreenWorld@CBaldurChitin@@QAEPAVCScreenWorld@@XZ'),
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
        'm_pEngineWorld': ('this', 0x1c88, ('m_pEngineWorld',), 4),
    },
}

build = accessor.builder(CASE)

SETS = {
    'zero': {'m_pEngineWorld': 0},
    'one': {'m_pEngineWorld': 1},
    'high-bit': {'m_pEngineWorld': 0x80000000},
    'all-ones': {'m_pEngineWorld': 0xffffffff},
    'mixed': {'m_pEngineWorld': 0x12345678},
}

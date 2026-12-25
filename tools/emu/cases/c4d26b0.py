"""0x4D26B0 CBaldurChitin::GetObjectCursor.

`mov eax,[ecx+0x1c50]; ret`: reads m_pObjectCursor.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetObjectCursor',
    'short': 'GetObjectCursor',
    'exe': 0x4D26B0,
    'ours': ('map', '?GetObjectCursor@CBaldurChitin@@QAEPAVCInfCursor@@XZ'),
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
        'm_pObjectCursor': ('this', 0x1c50, ('m_pObjectCursor',), 4),
    },
}

build = accessor.builder(CASE)

SETS = {
    'zero': {'m_pObjectCursor': 0},
    'one': {'m_pObjectCursor': 1},
    'high-bit': {'m_pObjectCursor': 0x80000000},
    'all-ones': {'m_pObjectCursor': 0xffffffff},
    'mixed': {'m_pObjectCursor': 0x12345678},
}

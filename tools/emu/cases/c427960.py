"""0x427960 CBaldurEngine::GetPickedCharacter.

Compares this+0x2c (m_nPickedCharacter, signed) with the party size, a signed
WORD at game+0x3846 of g_pBaldurChitin's game; from the party size up the member
is reset to -1 and that is returned.
"""
import accessor

CASE = {
    'name': 'CBaldurEngine::GetPickedCharacter',
    'short': 'GetPickedCharacter',
    'exe': 0x427960,
    'ours': ('map', '?GetPickedCharacter@CBaldurEngine@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'u32',
    'objects': {'this': 'CBaldurEngine', 'chitin': 'CBaldurChitin', 'game': 'CInfGame'},
    'extra': {
        'gbc': 0x8cf6dc,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'fields': {
        'm_nPickedCharacter': ('this', 0x2c, ('m_nPickedCharacter',), 4),
        'm_pObjectGame': ('chitin', 0x1c54, ('m_pObjectGame',), 4),
        'm_nCharacters': ('game', 0x3846, ('m_nCharacters',), 2),
    },
    'globals': {'gbc': 'chitin'},
}

build = accessor.builder(CASE)

SETS = {
    'inside': {'m_nPickedCharacter': 2, 'm_pObjectGame': '&game', 'm_nCharacters': 6},
    'last': {'m_nPickedCharacter': 5, 'm_pObjectGame': '&game', 'm_nCharacters': 6},
    'at-count': {'m_nPickedCharacter': 6, 'm_pObjectGame': '&game', 'm_nCharacters': 6},
    'above': {'m_nPickedCharacter': 7, 'm_pObjectGame': '&game', 'm_nCharacters': 6},
    'empty-party': {'m_nPickedCharacter': 0, 'm_pObjectGame': '&game', 'm_nCharacters': 0},
    'none-picked': {'m_nPickedCharacter': 0xffffffff, 'm_pObjectGame': '&game', 'm_nCharacters': 6},
    'none-of-none': {'m_nPickedCharacter': 0xffffffff, 'm_pObjectGame': '&game', 'm_nCharacters': 0},
    'negative-count': {'m_nPickedCharacter': 0, 'm_pObjectGame': '&game', 'm_nCharacters': 0xffff},
    'wide-value': {'m_nPickedCharacter': 0x10002, 'm_pObjectGame': '&game', 'm_nCharacters': 6},
}

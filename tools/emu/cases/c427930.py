"""0x427930 CBaldurEngine::GetSelectedCharacter.

Compares this+0x28 (m_nSelectedCharacter, signed) with the party size, a signed
WORD at game+0x3846 of g_pBaldurChitin's game; from the party size up the member
is reset to 0 and that is returned.
"""
import accessor

CASE = {
    'name': 'CBaldurEngine::GetSelectedCharacter',
    'short': 'GetSelectedCharacter',
    'exe': 0x427930,
    'ours': ('map', '?GetSelectedCharacter@CBaldurEngine@@UAEHXZ'),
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
        'm_nSelectedCharacter': ('this', 0x28, ('m_nSelectedCharacter',), 4),
        'm_pObjectGame': ('chitin', 0x1c54, ('m_pObjectGame',), 4),
        'm_nCharacters': ('game', 0x3846, ('m_nCharacters',), 2),
    },
    'globals': {'gbc': 'chitin'},
}

build = accessor.builder(CASE)

SETS = {
    'inside': {'m_nSelectedCharacter': 2, 'm_pObjectGame': '&game', 'm_nCharacters': 6},
    'last': {'m_nSelectedCharacter': 5, 'm_pObjectGame': '&game', 'm_nCharacters': 6},
    'at-count': {'m_nSelectedCharacter': 6, 'm_pObjectGame': '&game', 'm_nCharacters': 6},
    'above': {'m_nSelectedCharacter': 7, 'm_pObjectGame': '&game', 'm_nCharacters': 6},
    'empty-party': {'m_nSelectedCharacter': 0, 'm_pObjectGame': '&game', 'm_nCharacters': 0},
    'none-picked': {'m_nSelectedCharacter': 0xffffffff, 'm_pObjectGame': '&game', 'm_nCharacters': 6},
    'none-of-none': {'m_nSelectedCharacter': 0xffffffff, 'm_pObjectGame': '&game', 'm_nCharacters': 0},
    'negative-count': {'m_nSelectedCharacter': 0, 'm_pObjectGame': '&game', 'm_nCharacters': 0xffff},
    'wide-value': {'m_nSelectedCharacter': 0x10002, 'm_pObjectGame': '&game', 'm_nCharacters': 6},
}

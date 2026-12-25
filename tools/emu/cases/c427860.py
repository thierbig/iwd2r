"""0x427860 CBaldurEngine::SetSelectedCharacter.

Stores its argument, a full dword, at this+0x28 (m_nSelectedCharacter).  The end
state compares the member and that no other byte of the object changed.
"""
import accessor

CASE = {
    'name': 'CBaldurEngine::SetSelectedCharacter',
    'short': 'SetSelectedCharacter',
    'exe': 0x427860,
    'ours': ('map', '?SetSelectedCharacter@CBaldurEngine@@UAEXH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'void',
    'objects': {'this': 'CBaldurEngine'},
    'extra': {},
    'fields': {
        'm_nSelectedCharacter': ('this', 0x28, ('m_nSelectedCharacter',), 4),
    },
    'args': [('value', 'val')],
}

build = accessor.builder(CASE)

SETS = {
    'zero': {'m_nSelectedCharacter': 0x55, 'value': 0},
    'one': {'m_nSelectedCharacter': 0x55, 'value': 1},
    'high-bit': {'m_nSelectedCharacter': 0x55, 'value': 0x80000000},
    'all-ones': {'m_nSelectedCharacter': 0x55, 'value': 0xffffffff},
    'mixed': {'m_nSelectedCharacter': 0x55, 'value': 0x12345678},
}

"""0x427870 CBaldurEngine::SetPickedCharacter.

Stores its argument, a full dword, at this+0x2c (m_nPickedCharacter).  The end
state compares the member and that no other byte of the object changed.
"""
import accessor

CASE = {
    'name': 'CBaldurEngine::SetPickedCharacter',
    'short': 'SetPickedCharacter',
    'exe': 0x427870,
    'ours': ('map', '?SetPickedCharacter@CBaldurEngine@@UAEXH@Z'),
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
        'm_nPickedCharacter': ('this', 0x2c, ('m_nPickedCharacter',), 4),
    },
    'args': [('value', 'val')],
}

build = accessor.builder(CASE)

SETS = {
    'zero': {'m_nPickedCharacter': 0x55, 'value': 0},
    'one': {'m_nPickedCharacter': 0x55, 'value': 1},
    'high-bit': {'m_nPickedCharacter': 0x55, 'value': 0x80000000},
    'all-ones': {'m_nPickedCharacter': 0x55, 'value': 0xffffffff},
    'mixed': {'m_nPickedCharacter': 0x55, 'value': 0x12345678},
}

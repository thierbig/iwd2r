"""0x58FEF0 CBaldurChitin::GetDoubleSize.

`mov eax,[ecx+0x4a2c]; ret`: reads field_4A2C.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetDoubleSize',
    'short': 'GetDoubleSize',
    'exe': 0x58FEF0,
    'ours': ('map', '?GetDoubleSize@CBaldurChitin@@QAEHXZ'),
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
        'field_4A2C': ('this', 0x4a2c, ('field_4A2C',), 4),
    },
}

build = accessor.builder(CASE)

SETS = {
    'zero': {'field_4A2C': 0},
    'one': {'field_4A2C': 1},
    'high-bit': {'field_4A2C': 0x80000000},
    'all-ones': {'field_4A2C': 0xffffffff},
    'mixed': {'field_4A2C': 0x12345678},
}

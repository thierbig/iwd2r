"""0x4537C0 CBaldurChitin::GetActiveEngine.

`mov eax,[ecx+0x3c4]; ret`: reads pActiveEngine.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetActiveEngine',
    'short': 'GetActiveEngine',
    'exe': 0x4537C0,
    'ours': ('map', '?GetActiveEngine@CBaldurChitin@@QAEPAVCBaldurEngine@@XZ'),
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
        'pActiveEngine': ('this', 0x3c4, ('pActiveEngine',), 4),
    },
}

build = accessor.builder(CASE)

SETS = {
    'zero': {'pActiveEngine': 0},
    'one': {'pActiveEngine': 1},
    'high-bit': {'pActiveEngine': 0x80000000},
    'all-ones': {'pActiveEngine': 0xffffffff},
    'mixed': {'pActiveEngine': 0x12345678},
}

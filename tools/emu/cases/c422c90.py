"""0x422C90 CBaldurChitin::GetCloseConfirmationFlags.

`mov eax,[ecx+0x49a2]; ret`: reads m_dwCloseConfirmationFlags.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetCloseConfirmationFlags',
    'short': 'GetCloseConfirmationFlags',
    'exe': 0x422C90,
    'ours': ('map', '?GetCloseConfirmationFlags@CBaldurChitin@@UAEIXZ'),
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
        'm_dwCloseConfirmationFlags': ('this', 0x49a2, ('m_dwCloseConfirmationFlags',), 4),
    },
}

build = accessor.builder(CASE)

SETS = {
    'zero': {'m_dwCloseConfirmationFlags': 0},
    'one': {'m_dwCloseConfirmationFlags': 1},
    'high-bit': {'m_dwCloseConfirmationFlags': 0x80000000},
    'all-ones': {'m_dwCloseConfirmationFlags': 0xffffffff},
    'mixed': {'m_dwCloseConfirmationFlags': 0x12345678},
}

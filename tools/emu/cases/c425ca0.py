"""0x425CA0 CBaldurChitin::GetBaldurMessage.

`lea eax,[ecx+0x4888]; ret`: the address of m_cBaldurMessage, reported by the
member it names because the two layouts place it differently.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetBaldurMessage',
    'short': 'GetBaldurMessage',
    'exe': 0x425CA0,
    'ours': ('map', '?GetBaldurMessage@CBaldurChitin@@QAEPAVCBaldurMessage@@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'addr',
    'objects': {'this': 'CBaldurChitin'},
    'extra': {},
    'fields': {
        'm_cBaldurMessage': ('this', 0x4888, ('m_cBaldurMessage',), 4),
    },
}

build = accessor.builder(CASE)

SETS = {
    'address': {},
}

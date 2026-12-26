"""0x427850 CBaldurEngine::GetManager.

`lea eax,[ecx+0x30]; ret`: the address of m_cUIManager, reported by the
member it names because the two layouts place it differently.
"""
import accessor

CASE = {
    'name': 'CBaldurEngine::GetManager',
    'short': 'GetManager',
    'exe': 0x427850,
    'ours': ('map', '?GetManager@CBaldurEngine@@UAEPAVCUIManager@@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'addr',
    'objects': {'this': 'CBaldurEngine'},
    'extra': {},
    'fields': {
        'm_cUIManager': ('this', 0x30, ('m_cUIManager',), 4),
    },
}

build = accessor.builder(CASE)

SETS = {
    'address': {},
}

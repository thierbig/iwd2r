"""0x4537D0 CBaldurChitin::GetTlkTable.

`lea eax,[ecx+0x1cac]; ret`: the address of m_cTlkTable, reported by the
member it names because the two layouts place it differently.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetTlkTable',
    'short': 'GetTlkTable',
    'exe': 0x4537D0,
    'ours': ('map', '?GetTlkTable@CBaldurChitin@@QAEAAVCTlkTable@@XZ'),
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
        'm_cTlkTable': ('this', 0x1cac, ('m_cTlkTable',), 4),
    },
}

build = accessor.builder(CASE)

SETS = {
    'address': {},
}

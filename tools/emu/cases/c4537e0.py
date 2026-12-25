"""0x4537E0 CBaldurChitin::GetMessageHandler.

`lea eax,[ecx+0x4980]; ret`: the address of m_cMessageHandler, reported by the
member it names because the two layouts place it differently.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetMessageHandler',
    'short': 'GetMessageHandler',
    'exe': 0x4537E0,
    'ours': ('map', '?GetMessageHandler@CBaldurChitin@@QAEPAVCMessageHandler@@XZ'),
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
        'm_cMessageHandler': ('this', 0x4980, ('m_cMessageHandler',), 4),
    },
}

build = accessor.builder(CASE)

SETS = {
    'address': {},
}

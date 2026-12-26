"""0x424A70 CBaldurChitin::OnAltTab.

Hands both arguments to CChitin::OnAltTab 0x7914D0 on the same object.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::OnAltTab',
    'short': 'OnAltTab',
    'exe': 0x424A70,
    'ours': ('map', '?OnAltTab@CBaldurChitin@@UAEXPAUHWND__@@H@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin'},
    'extra': {
        'base': 0x7914d0,
        'base_ours': ('map', '?OnAltTab@CChitin@@UAEXPAUHWND__@@H@Z'),
    },
    'args': [('hWnd', 'val'), ('a2', 'val')],
    'callees': [('CChitin::OnAltTab', 'base', 'thiscall', ['u32', 'u32'])],
}

build = accessor.builder(CASE)

SETS = {
    'in': {'hWnd': 0x51234, 'a2': 1},
    'out': {'hWnd': 0xfffffffe, 'a2': 0},
}

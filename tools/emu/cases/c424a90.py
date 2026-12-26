"""0x424A90 CBaldurChitin::InitializeServices.

Hands the window to CChitin::InitializeServices 0x790240 and returns its
answer.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::InitializeServices',
    'short': 'InitializeServices',
    'exe': 0x424A90,
    'ours': ('map', '?InitializeServices@CBaldurChitin@@UAEHPAUHWND__@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'u32',
    'objects': {'this': 'CBaldurChitin'},
    'extra': {
        'base': 0x790240,
        'base_ours': ('map', '?InitializeServices@CChitin@@UAEHPAUHWND__@@@Z'),
    },
    'args': [('hWnd', 'val')],
    'callees': [('CChitin::InitializeServices', 'base', 'thiscall', ['u32'])],
}

build = accessor.builder(CASE)

SETS = {
    'ok': {'hWnd': 0x51234, 'ret': 1},
    'fails': {'hWnd': 0x51234, 'ret': 0},
    'wide-answer': {'hWnd': 0, 'ret': 0x80000000},
}

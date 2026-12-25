"""0x422EA0 CBaldurChitin::SetRenderCount.

Stores the low byte of its argument in the static CUIManager::RENDER_COUNT
(0x8AB948).  The static is read back from both images.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::SetRenderCount',
    'short': 'SetRenderCount',
    'exe': 0x422EA0,
    'ours': ('map', '?SetRenderCount@CBaldurChitin@@UAEXE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin'},
    'extra': {},
    'image': [{'name': 'RENDER_COUNT', 'orig': 0x8ab948, 'ours': ('map', '?RENDER_COUNT@CUIManager@@2EA'), 'size': 4}],
    'args': [('count', 'val')],
}

build = accessor.builder(CASE)

SETS = {
    'one': {'count': 1},
    'three': {'count': 3},
    'low-byte-only': {'count': 0x12345680},
}

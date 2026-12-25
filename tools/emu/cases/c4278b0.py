"""0x4278B0 CBaldurEngine::ResetControls.

CUIManager::InvalidateRect 0x4D45E0 on the manager at this+0x30, with NULL.
"""
import accessor

CASE = {
    'name': 'CBaldurEngine::ResetControls',
    'short': 'ResetControls',
    'exe': 0x4278B0,
    'ours': ('map', '?ResetControls@CBaldurEngine@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'void',
    'objects': {'this': 'CBaldurEngine'},
    'extra': {
        'invalidate': 0x4d45e0,
        'invalidate_ours': ('map', '?InvalidateRect@CUIManager@@QAEXPBVCRect@@@Z'),
    },
    'fields': {
        'm_cUIManager': ('this', 0x30, ('m_cUIManager',), 4),
    },
    'callees': [('CUIManager::InvalidateRect', 'invalidate', 'thiscall', ['addr'])],
}

build = accessor.builder(CASE)

SETS = {
    'whole-screen': {},
}

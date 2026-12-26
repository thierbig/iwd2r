"""0x427830 CBaldurEngine::CheckMouseWheel.

TRUE when either scroll-bar pointer (+0xFA, +0xFE) is set.  The third one at
+0x102 is planted and must not count.
"""
import accessor

CASE = {
    'name': 'CBaldurEngine::CheckMouseWheel',
    'short': 'CheckMouseWheel',
    'exe': 0x427830,
    'ours': ('map', '?CheckMouseWheel@CBaldurEngine@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'u32',
    'objects': {'this': 'CBaldurEngine'},
    'extra': {},
    'fields': {
        'm_pCurrentScrollBar': ('this', 0xfa, ('m_pCurrentScrollBar',), 4),
        'field_FE': ('this', 0xfe, ('field_FE',), 4),
        'field_102': ('this', 0x102, ('field_102',), 4),
    },
}

build = accessor.builder(CASE)

SETS = {
    'none': {'m_pCurrentScrollBar': 0, 'field_FE': 0, 'field_102': 0},
    'third-only': {'m_pCurrentScrollBar': 0, 'field_FE': 0, 'field_102': 1},
    'first': {'m_pCurrentScrollBar': 0x100, 'field_FE': 0, 'field_102': 0},
    'second': {'m_pCurrentScrollBar': 0, 'field_FE': 0x80000000, 'field_102': 0},
    'both': {'m_pCurrentScrollBar': 1, 'field_FE': 1, 'field_102': 0},
}

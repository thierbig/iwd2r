"""0x422E80 CBaldurChitin::RedrawScreen.

NULL active-engine gate, then the engine's virtual GetManager (slot 0xCC, run
for real through each side's CBaldurEngine vtable) and
CUIManager::InvalidateRect(NULL) on what it returns.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::RedrawScreen',
    'short': 'RedrawScreen',
    'exe': 0x422E80,
    'ours': ('map', '?RedrawScreen@CBaldurChitin@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin', 'engine': 'CBaldurEngine'},
    'extra': {
        'invalidate': 0x4d45e0,
        'invalidate_ours': ('map', '?InvalidateRect@CUIManager@@QAEXPBVCRect@@@Z'),
        'vt': 0x8480ec,
        'vt_ours': ('map', '??_7CBaldurEngine@@6B@'),
    },
    'fields': {
        'pActiveEngine': ('this', 0x3c4, ('pActiveEngine',), 4),
        'm_cUIManager': ('engine', 0x30, ('m_cUIManager',), 4),
    },
    'vtables': {'engine': 'vt'},
    'callees': [('CUIManager::InvalidateRect', 'invalidate', 'thiscall', ['addr'])],
}

build = accessor.builder(CASE)

SETS = {
    'no-engine': {'pActiveEngine': 0},
    'engine': {'pActiveEngine': '&engine'},
}

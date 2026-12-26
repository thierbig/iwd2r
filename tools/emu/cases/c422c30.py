"""0x422C30 CBaldurChitin::SetProgressBarActivateEngine.

Stores its argument, a full dword, at this+0x3968 (m_cCachingStatus.m_bActivateEngine).  The end
state compares the member and that no other byte of the object changed.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::SetProgressBarActivateEngine',
    'short': 'SetProgressBarActivateEngine',
    'exe': 0x422C30,
    'ours': ('map', '?SetProgressBarActivateEngine@CBaldurChitin@@UAEXH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin'},
    'extra': {},
    'fields': {
        'm_cCachingStatus.m_bActivateEngine': ('this', 0x3968, ('m_cCachingStatus', 'm_bActivateEngine'), 4),
    },
    'args': [('value', 'val')],
}

build = accessor.builder(CASE)

SETS = {
    'zero': {'m_cCachingStatus.m_bActivateEngine': 0x55, 'value': 0},
    'one': {'m_cCachingStatus.m_bActivateEngine': 0x55, 'value': 1},
    'high-bit': {'m_cCachingStatus.m_bActivateEngine': 0x55, 'value': 0x80000000},
    'all-ones': {'m_cCachingStatus.m_bActivateEngine': 0x55, 'value': 0xffffffff},
    'mixed': {'m_cCachingStatus.m_bActivateEngine': 0x55, 'value': 0x12345678},
}

"""0x422C40 CBaldurChitin::SetCDSwitchActivateEngine.

Stores its argument, a full dword, at this+0x4864 (m_cSwitchingCDStatus.m_bActivateEngine).  The end
state compares the member and that no other byte of the object changed.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::SetCDSwitchActivateEngine',
    'short': 'SetCDSwitchActivateEngine',
    'exe': 0x422C40,
    'ours': ('map', '?SetCDSwitchActivateEngine@CBaldurChitin@@UAEXH@Z'),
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
        'm_cSwitchingCDStatus.m_bActivateEngine': ('this', 0x4864, ('m_cSwitchingCDStatus', 'm_bActivateEngine'), 4),
    },
    'args': [('value', 'val')],
}

build = accessor.builder(CASE)

SETS = {
    'zero': {'m_cSwitchingCDStatus.m_bActivateEngine': 0x55, 'value': 0},
    'one': {'m_cSwitchingCDStatus.m_bActivateEngine': 0x55, 'value': 1},
    'high-bit': {'m_cSwitchingCDStatus.m_bActivateEngine': 0x55, 'value': 0x80000000},
    'all-ones': {'m_cSwitchingCDStatus.m_bActivateEngine': 0x55, 'value': 0xffffffff},
    'mixed': {'m_cSwitchingCDStatus.m_bActivateEngine': 0x55, 'value': 0x12345678},
}

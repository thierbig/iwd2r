"""0x4258C0 CBaldurChitin::OnMultiplayerSessionToClose.

`mov byte [ecx+0x497c],1; ret`: one BYTE of the message object, +0xF4 of
m_cBaldurMessage at +0x4888.  The neighbours must keep their values.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::OnMultiplayerSessionToClose',
    'short': 'OnMultiplayerSessionToClose',
    'exe': 0x4258C0,
    'ours': ('map', '?OnMultiplayerSessionToClose@CBaldurChitin@@UAEXXZ'),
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
        'm_cBaldurMessage.m_bMultiplayerSessionShutdown': ('this', 0x497c, ('m_cBaldurMessage', 'm_bMultiplayerSessionShutdown'), 1),
    },
}

build = accessor.builder(CASE)

SETS = {
    'clear': {'m_cBaldurMessage.m_bMultiplayerSessionShutdown': 0},
    'already-set': {'m_cBaldurMessage.m_bMultiplayerSessionShutdown': 1},
    'other': {'m_cBaldurMessage.m_bMultiplayerSessionShutdown': 0xff},
}

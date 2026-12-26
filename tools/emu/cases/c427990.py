"""0x427990 CBaldurEngine::SelectEngine.

The change from one screen to another, from the listing 0x427990..0x427a5d: the
active screen's tooltip is cleared, the cursor becomes shape 0, the active screen
hands out its chat text and whether the text box had the input, and is cancelled;
CWarp::SelectEngine runs on this object, and the new screen gets the text and the
input mark.

Every screen has CBaldurEngine's real vtable, so the calls are dispatched; the
strings are lib_model's, so the text is followed from one screen to the other.
Without an active screen the exe reads through NULL before its own check
(0x4279bb), so there is no such set.
"""
import accessor
import lib_model

CASE = {
    'name': 'CBaldurEngine::SelectEngine',
    'short': 'SelectEngine',
    'exe': 0x427990,
    'ours': ('map', '?SelectEngine@CBaldurEngine@@UAEXPAVCWarp@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': 'CBaldurEngine', 'baldur': 'CBaldurChitin', 'open': 'CBaldurEngine',
                'next': 'CBaldurEngine', 'pointer': None},
    'size': {'this': 0x200, 'open': 0x200, 'next': 0x200, 'pointer': 0x10},
    'globals': {'gbaldur': 'baldur'},
    'vtables': dict.fromkeys(('this', 'open', 'next'), 'vt'),
    'fields': {
        'active': ('baldur', 0x3C4, ('pActiveEngine',), 4),
        'pcursor': ('baldur', 0x1C50, ('m_pObjectCursor',), 4),
        'open-manager': ('open', 0x30, ('m_cUIManager',), 0),
        'next-manager': ('next', 0x30, ('m_cUIManager',), 0),
    },
    'args': [('to', 'val')],
    'callees': [
        ('CUIManager::ClearTooltip', 'tooltip', 'thiscall', []),
        ('CInfCursor::SetCursor', 'cursor', 'thiscall', ['u32', 'u8']),
        ('GetChatEditBoxStatus', 'getchat', 'thiscall', ['out', 'out']),
        ('CancelEngine', 'cancel', 'thiscall', []),
        ('CWarp::SelectEngine', 'select', 'thiscall', ['addr']),
        ('SetChatEditBoxStatus', 'setchat', 'thiscall', ['string', 'u32']),
    ],
    'extra': {
        **lib_model.extra('cstring'),
        'empty_orig': 0x8C1758,
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'vt': 0x8480EC,
        'vt_ours': ('map', '??_7CBaldurEngine@@6B@'),
        'tooltip': 0x4D4060,
        'tooltip_ours': ('map', '?ClearTooltip@CUIManager@@QAEXXZ'),
        'cursor': 0x5972E0,
        'cursor_ours': ('map', '?SetCursor@CInfCursor@@QAEXHE@Z'),
        'getchat': 0x4282A0,
        'getchat_ours': ('map', '?GetChatEditBoxStatus@CBaldurEngine@@UAEXAAVCString@@AAH@Z'),
        'cancel': 0x78E730,
        'cancel_ours': ('map', '?CancelEngine@CBaldurEngine@@UAEXXZ'),
        'select': 0x7B5530,
        'select_ours': ('map', '?SelectEngine@CWarp@@UAEXPAV1@@Z'),
        'setchat': 0x71E750,
        'setchat_ours': ('map', '?SetChatEditBoxStatus@CBaldurEngine@@UAEXABVCString@@H@Z'),
    },
}
build = accessor.builder(CASE)

def ask(text, capture, to='&next'):
    return dict(active='&open', pcursor='&pointer', to=to,
                out={'GetChatEditBoxStatus': {0: text, 1: capture}})


SETS = {
    'no-text': ask(b'', 0),
    'text': ask(b'Hold the bridge', 0),
    'text-and-input': ask(b'Hold the bridge', 1),
    'input-two': ask(b'x', 2),
    'to-the-open-one': ask(b'abc', 1, '&open'),
    # the default GetChatEditBoxStatus leaves both alone
    'untouched': dict(ask(b'', 0), out={}),
}

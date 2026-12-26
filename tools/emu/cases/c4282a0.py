"""0x4282A0 CBaldurEngine::GetChatEditBoxStatus.

The base class has no chat box: it empties the caller's string and clears the
caller's flag.  Both cells start non-empty in one set.
"""
import accessor
import lib_model

CASE = {
    'name': 'CBaldurEngine::GetChatEditBoxStatus',
    'short': 'GetChatEditBoxStatus',
    'exe': 0x4282A0,
    'ours': ('map', '?GetChatEditBoxStatus@CBaldurEngine@@UAEXAAVCString@@AAH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'void',
    'objects': {'this': 'CBaldurEngine'},
    'extra': {**lib_model.extra('cstring')},
    'args': [('sChatText', 'string'), ('bInputCapture', 'dword')],
}

build = accessor.builder(CASE)

SETS = {
    'both-set': {'sChatText': 'hello', 'bInputCapture': 1},
    'both-clear': {'sChatText': '', 'bInputCapture': 0},
    'flag-high-bits': {'sChatText': 'x', 'bInputCapture': 0xffff0000},
}

"""0x422DC0 CBaldurChitin::GetGameSpyGameName.

Assigns the GameSpy game name to the caller's string.

BALDUR_GAMESPY_GAMENAME is a CString static.  Both programs run
their own initialiser for it first, so the text compared is the one in each image.
"""
import accessor
import lib_model

CASE = {
    'name': 'CBaldurChitin::GetGameSpyGameName',
    'short': 'GetGameSpyGameName',
    'exe': 0x422DC0,
    'ours': ('map', '?GetGameSpyGameName@CBaldurChitin@@UAEXAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin'},
    'extra': {
        **lib_model.extra('cstring'),
        'atexit': 0x7e74c6,
        'atexit_ours': ('map', '_atexit'),
        'text': 0x8cb200,
        'text_ours': ('map', '?BALDUR_GAMESPY_GAMENAME@CBaldurChitin@@2VCString@@B'),
        'init': 0x421cc0,
        'init_ours': ('map', '??__E?BALDUR_GAMESPY_GAMENAME@CBaldurChitin@@2VCString@@B@@YAXXZ'),
    },
    'static': {'text': 'init'},
    'args': [('sGameSpyName', 'string')],
}

build = accessor.builder(CASE)

SETS = {
    'empty': {'sGameSpyName': ''},
    'replaces-old-text': {'sGameSpyName': 'something longer than it'},
}

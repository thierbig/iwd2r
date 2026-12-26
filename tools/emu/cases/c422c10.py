"""0x422C10 CBaldurChitin::GetScreenShotFilePrefix.

Assigns the screenshot file prefix to the caller's string.

PRINTSCREEN_FILE_NAME is a CString static.  Both programs run
their own initialiser for it first, so the text compared is the one in each image.
"""
import accessor
import lib_model

CASE = {
    'name': 'CBaldurChitin::GetScreenShotFilePrefix',
    'short': 'GetScreenShotFilePrefix',
    'exe': 0x422C10,
    'ours': ('map', '?GetScreenShotFilePrefix@CBaldurChitin@@UAEXAAVCString@@@Z'),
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
        'text': 0x8cd308,
        'text_ours': ('map', '?PRINTSCREEN_FILE_NAME@CBaldurChitin@@2VCString@@B'),
        'init': 0x421c00,
        'init_ours': ('map', '??__E?PRINTSCREEN_FILE_NAME@CBaldurChitin@@2VCString@@B@@YAXXZ'),
    },
    'static': {'text': 'init'},
    'args': [('szGameFileName', 'string')],
}

build = accessor.builder(CASE)

SETS = {
    'empty': {'szGameFileName': ''},
    'replaces-old-text': {'szGameFileName': 'something longer than it'},
}

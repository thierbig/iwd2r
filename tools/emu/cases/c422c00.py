"""0x422C00 CBaldurChitin::GetIconRes.

`mov eax,0x8cd43c; ret`: the name of the window icon resource.

ICON_RES_ID is a CString static.  Both programs run
their own initialiser for it first, so the text compared is the one in each image.
"""
import accessor
import lib_model

CASE = {
    'name': 'CBaldurChitin::GetIconRes',
    'short': 'GetIconRes',
    'exe': 0x422C00,
    'ours': ('map', '?GetIconRes@CBaldurChitin@@UAEABVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'string',
    'objects': {'this': 'CBaldurChitin'},
    'extra': {
        **lib_model.extra('cstring'),
        'atexit': 0x7e74c6,
        'atexit_ours': ('map', '_atexit'),
        'text': 0x8cd43c,
        'text_ours': ('map', '?ICON_RES_ID@CBaldurChitin@@2VCString@@B'),
        'init': 0x421c40,
        'init_ours': ('map', '??__E?ICON_RES_ID@CBaldurChitin@@2VCString@@B@@YAXXZ'),
    },
    'static': {'text': 'init'},
}

build = accessor.builder(CASE)

SETS = {
    'name': {},
}

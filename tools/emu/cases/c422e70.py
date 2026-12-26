"""0x422E70 CBaldurChitin::UnloadFonts.

CVidFont::Unload 0x7A0880 on the font at this+0x4A34, then the static
CVidFont::UnloadAllFonts 0x7A0A40 (a tail jump in the exe), in that order.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::UnloadFonts',
    'short': 'UnloadFonts',
    'exe': 0x422E70,
    'ours': ('map', '?UnloadFonts@CBaldurChitin@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin'},
    'extra': {
        'unload': 0x7a0880,
        'unload_ours': ('map', '?Unload@CVidFont@@QAEXXZ'),
        'unload_all': 0x7a0a40,
        'unload_all_ours': ('map', '?UnloadAllFonts@CVidFont@@SAXXZ'),
    },
    'fields': {
        'field_4A34': ('this', 0x4a34, ('field_4A34',), 4),
    },
    'callees': [('CVidFont::Unload', 'unload', 'thiscall', []), ('CVidFont::UnloadAllFonts', 'unload_all', 'cdecl', [])],
}

build = accessor.builder(CASE)

SETS = {
    'unload': {},
}

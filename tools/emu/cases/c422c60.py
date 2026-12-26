"""0x422C60 CBaldurChitin::GetSavedBitsPerPixel.

GetPrivateProfileIntA("Program Options", "BitsPerPixel", 16, ini file).  The
file name comes from the virtual GetIniFileName (slot 0xA0), run for real
through each side's vtable; the default is the constant WORD at 0x85DE2C, read
from each image.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetSavedBitsPerPixel',
    'short': 'GetSavedBitsPerPixel',
    'exe': 0x422C60,
    'ours': ('map', '?GetSavedBitsPerPixel@CBaldurChitin@@UAEIXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'u32',
    'objects': {'this': 'CBaldurChitin'},
    'extra': {
        **accessor.GPPI,
        'vt': 0x847f90,
        'vt_ours': ('map', '??_7CBaldurChitin@@6B@'),
    },
    'vtables': {'this': 'vt'},
}

build = accessor.builder(CASE)

SETS = {
    'missing': {'ini': {}},
    'sixteen': {'ini': {('Program Options', 'BitsPerPixel'): 0x10}},
    'thirty-two': {'ini': {('Program Options', 'BitsPerPixel'): 0x20}},
    'wide': {'ini': {('Program Options', 'BitsPerPixel'): 0x12345}},
}

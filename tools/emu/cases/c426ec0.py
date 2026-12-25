"""0x426EC0 CBaldurChitin::GetMultiplayerDirectPlayPort.

GetPrivateProfileIntA("Multiplayer", "Port", 0, ini file), returned as a WORD.
The file name comes from the virtual GetIniFileName (slot 0xA0), run for real
through each side's vtable.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetMultiplayerDirectPlayPort',
    'short': 'GetMultiplayerDirectPlayPort',
    'exe': 0x426EC0,
    'ours': ('map', '?GetMultiplayerDirectPlayPort@CBaldurChitin@@UAEGXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'u16',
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
    'port': {'ini': {('Multiplayer', 'Port'): 0xba08}},
    'cut-to-word': {'ini': {('Multiplayer', 'Port'): 0x1ba08}},
}

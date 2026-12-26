"""0x422E30 CBaldurChitin::GetMovieVolume.

-(v-100)^2 of the options' movie volume at game+0x4412 (m_cOptions 0x43EA +
0x28), in 32-bit arithmetic.  The exe has no NULL gate and ours has none.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetMovieVolume',
    'short': 'GetMovieVolume',
    'exe': 0x422E30,
    'ours': ('map', '?GetMovieVolume@CBaldurChitin@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'u32',
    'objects': {'this': 'CBaldurChitin', 'game': 'CInfGame'},
    'extra': {},
    'fields': {
        'm_pObjectGame': ('this', 0x1c54, ('m_pObjectGame',), 4),
        'm_nVolumeMovie': ('game', 0x4412, ('m_cOptions', 'm_nVolumeMovie'), 4),
    },
}

build = accessor.builder(CASE)

SETS = {
    'full': {'m_pObjectGame': '&game', 'm_nVolumeMovie': 0x64},
    'silent': {'m_pObjectGame': '&game', 'm_nVolumeMovie': 0},
    'half': {'m_pObjectGame': '&game', 'm_nVolumeMovie': 0x32},
    'one-short': {'m_pObjectGame': '&game', 'm_nVolumeMovie': 0x63},
    'above': {'m_pObjectGame': '&game', 'm_nVolumeMovie': 0x82},
    'negative': {'m_pObjectGame': '&game', 'm_nVolumeMovie': 0xffffffff},
    'wraps': {'m_pObjectGame': '&game', 'm_nVolumeMovie': 0x10000},
}

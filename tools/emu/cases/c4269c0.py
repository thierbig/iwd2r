"""0x4269C0 CBaldurChitin::GetPanicCDStrings.

From the listing 0x4269c0..0x426b14: texts 20714, 20715 and 20716 go to the three
strings in that order.  The exe takes them straight from CTlkTable::Fetch, ours
through FetchString, which gives an empty text for a failed fetch; the sets
only fetch texts that exist.
"""
import accessor
import lib_model

CASE = {
    'name': 'CBaldurChitin::GetPanicCDStrings',
    'short': 'GetPanicCDStrings',
    'exe': 0x4269C0,
    'ours': ('map', '?GetPanicCDStrings@CBaldurChitin@@UAEXAAVCString@@00@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin', 'baldur': 'CBaldurChitin'},
    'globals': {'gbaldur': 'baldur'},
    'fields': {'table': ('baldur', 0x1CAC, ('m_cTlkTable',), 0)},
    'args': [('removed', 'string'), ('place', 'string'), ('drive', 'string')],
    'callees': [
        ('CTlkTable::Fetch', 'fetch', 'thiscall', ['u32', 'out']),
        ('CSound::CSound', 'sound', 'thiscall', [], 'quiet'),
        ('CSound::~CSound', 'sound_end', 'thiscall', [], 'quiet'),
    ],
    'extra': {
        **lib_model.extra('cstring'),
        'empty_orig': 0x8C1758,
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'fetch': 0x7941D0,
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'sound': 0x7A8BB0,
        'sound_ours': ('map', '??0CSound@@QAE@XZ'),
        'sound_end': 0x7A8E20,
        'sound_end_ours': ('map', '??1CSound@@UAE@XZ'),
    },
}
build = accessor.builder(CASE)

W = dict(removed='old', place='', drive='x', ret={'CTlkTable::Fetch': 1})
SETS = {
    'three': dict(W, out={'CTlkTable::Fetch': [b'Media removed', b'Please place', b'in drive']}),
    'one-empty': dict(W, out={'CTlkTable::Fetch': [b'Media removed', b'', b'in drive']}),
}

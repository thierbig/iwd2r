"""0x422CA0 CBaldurChitin::GetCloseConfirmationStr.

From the listing 0x422ca0..0x422cfb: the text of the id at +0x49A6 goes to the
string.  CBaldurEngine::FetchString runs for real down to CTlkTable::Fetch.
"""
import accessor
import lib_model

CASE = {
    'name': 'CBaldurChitin::GetCloseConfirmationStr',
    'short': 'GetCloseConfirmationStr',
    'exe': 0x422CA0,
    'ours': ('map', '?GetCloseConfirmationStr@CBaldurChitin@@UAEXAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin', 'baldur': 'CBaldurChitin'},
    'globals': {'gbaldur': 'baldur'},
    'fields': {
        'id': ('this', 0x49A6, ('m_dwCloseConfirmationStrId',), 4),
        'table': ('baldur', 0x1CAC, ('m_cTlkTable',), 0),
    },
    'args': [('text', 'string')],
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

def ask(number, answer, text):
    return dict(id=number, text='old', ret={'CTlkTable::Fetch': answer},
                out={'CTlkTable::Fetch': text})


SETS = {
    'text': ask(16456, 1, b'Quit the game?'),
    'id-minus-one': ask(-1, 0, b''),
    'failed': ask(16456, 0, b'left behind'),
}

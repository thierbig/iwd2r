"""0x427B60 CBaldurEngine::FetchString.

From the listing 0x427b60..0x427c1d: the text of one string id from the game's
CTlkTable (g_pBaldurChitin+0x1CAC), or an empty text when Fetch answers 0.
"""
import accessor
import lib_model

CASE = {
    'name': 'CBaldurEngine::FetchString',
    'short': 'FetchString',
    'exe': 0x427B60,
    'ours': ('map', '?FetchString@CBaldurEngine@@SA?AVCString@@I@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'gone',
    'objects': {'this': None, 'baldur': 'CBaldurChitin'},
    'size': {'this': 0x10},
    'globals': {'gbaldur': 'baldur'},
    'fields': {'table': ('baldur', 0x1CAC, ('m_cTlkTable',), 0)},
    'args': [('text', 'string'), ('id', 'val')],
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


def ask(answer, text=b'Targos'):
    return dict(text='', id=20714, ret={'CTlkTable::Fetch': answer}, out={'CTlkTable::Fetch': text})


SETS = {
    'found': ask(1),
    'found-empty': ask(1, b''),
    # a failed fetch may leave a text behind: it is dropped
    'failed': ask(0),
    # only the low byte is the answer
    'failed-high-bits': ask(0x100),
    'found-two': ask(2),
}

"""0x425E80 CBaldurChitin::GetGameSpyResponse.

From the listing 0x425e80..0x425faa: both outputs are cleared, the query kind
(four bytes at 0x84c890: 0 to 3) picks the text function of g_pBaldurChitin's
CBaldurMessage, and a text that is not empty is copied, without its ending zero,
into a new block of its length.  Answers 1 for a known kind, 0 for another.
"""
import accessor
import lib_model

CASE = {
    'name': 'CBaldurChitin::GetGameSpyResponse',
    'short': 'GetGameSpyResponse',
    'exe': 0x425E80,
    'ours': ('map', '?GetGameSpyResponse@CBaldurChitin@@UAEEEPAPAEPAI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'ret': 'u8',
    'objects': {'this': 'CBaldurChitin', 'baldur': 'CBaldurChitin'},
    'globals': {'gbaldur': 'baldur'},
    'fields': {'message': ('baldur', 0x4888, ('m_cBaldurMessage',), 0)},
    'args': [('kind', 'val'), ('data', 'block'), ('size', 'dword')],
    'callees': [
        ('CBaldurMessage::GetGameSpyQueryBasic', 'basic', 'thiscall', ['out']),
        ('CBaldurMessage::GetGameSpyQueryInfo', 'info', 'thiscall', ['out']),
        ('CBaldurMessage::GetGameSpyQueryRules', 'rules', 'thiscall', ['out']),
        ('CBaldurMessage::GetGameSpyQueryPlayers', 'players', 'thiscall', ['out']),
    ],
    'extra': {
        **lib_model.extra('cstring', 'mem', 'mem_ours'),
        'empty_orig': 0x8C1758,
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'basic': 0x43C750,
        'basic_ours': ('map', '?GetGameSpyQueryBasic@CBaldurMessage@@QAEEAAVCString@@@Z'),
        'info': 0x43C860,
        'info_ours': ('map', '?GetGameSpyQueryInfo@CBaldurMessage@@QAEEAAVCString@@@Z'),
        'rules': 0x43CC90,
        'rules_ours': ('map', '?GetGameSpyQueryRules@CBaldurMessage@@QAEEAAVCString@@@Z'),
        'players': 0x43D120,
        'players_ours': ('map', '?GetGameSpyQueryPlayers@CBaldurMessage@@QAEEAAVCString@@@Z'),
    },
}
build = accessor.builder(CASE)

TEXTS = {'CBaldurMessage::GetGameSpyQueryBasic': b'\\gamename\\iwd2',
         'CBaldurMessage::GetGameSpyQueryInfo': b'\\hostname\\Targos docks',
         'CBaldurMessage::GetGameSpyQueryRules': b'r',
         'CBaldurMessage::GetGameSpyQueryPlayers': b'\\player_0\\Ana\\player_1\\Bo'}


def ask(kind, out=TEXTS):
    return dict(kind=kind, data=0x55, size=0x66, out=out)


SETS = {
    'basic': ask(0),
    'info': ask(1),
    'rules': ask(2),
    'players': ask(3),
    'four': ask(4),
    'last': ask(255),
    # the kind is a byte
    'high-bits': ask(0x101),
    'empty-text': ask(0, {}),
}

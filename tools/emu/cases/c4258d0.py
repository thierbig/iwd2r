"""0x4258D0 CBaldurChitin::OnMultiplayerSessionOpen.

From the listing 0x4258d0..0x425b6f.  A hosting mark of exactly 1 (0x425921)
asks for the service provider's type; TCP/IP and [GameSpy] Enabled (any value
but 0) start the CGameSpy heartbeat.  [RogerWilco] Enabled of exactly 1 asks the
type again and, for TCP/IP on a machine that is not the host, reads the address
of the host (its use was compiled out).  Texts 10236, 10245 and 10246 go to the
three strings, then the chat buffer and the chats of the open screens are cleared.

Ours leaves out one call: the exe also clears the multiplayer screen's chat
(+0x1C90, 0x64d690); see docs/evidence/4258D0.md.  Every set has that pointer
NULL, so the case says nothing about it.
"""
import accessor
import lib_model

CASE = {
    'name': 'CBaldurChitin::OnMultiplayerSessionOpen',
    'short': 'OnMultiplayerSessionOpen',
    'exe': 0x4258D0,
    'ours': ('map', '?OnMultiplayerSessionOpen@CBaldurChitin@@UAEXAAVCString@@00@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin', 'chitin': 'CChitin', 'baldur': 'CBaldurChitin',
                'world': None, 'map': None},
    'size': {'world': 0x10, 'map': 0x10},
    'globals': {'gchitin': 'chitin', 'gbaldur': 'baldur'},
    'vtables': {'this': 'vt', 'baldur': 'vt'},
    'fields': {
        'network': ('chitin', 0x952, ('cNetwork',), 0),
        'gamespy': ('chitin', 0x18D4, ('cGameSpy',), 0),
        'provider': ('chitin', 0x96E, ('cNetwork', 'm_nServiceProvider'), 4),
        'hosting': ('chitin', 0x1033, ('cNetwork', 'm_bIsHost'), 1),
        'tlk': ('baldur', 0x1CAC, ('m_cTlkTable',), 0),
        'chat': ('this', 0x4890, ('m_cBaldurMessage', 'm_cChatBuffer'), 0),
        'pworld': ('this', 0x1C88, ('m_pEngineWorld',), 4),
        'pmulti': ('this', 0x1C90, ('field_1C90',), 4),
        'pmap': ('this', 0x1C9C, ('m_pEngineWorldMap',), 4),
    },
    'args': [('joined', 'string'), ('dropped', 'string'), ('left', 'string')],
    'callees': [
        ('CNetwork::GetServiceProviderType', 'ptype', 'thiscall', ['u32', 'out']),
        ('CGameSpy::sub_4D2060', 'start', 'thiscall', []),
        ('CNetwork::sub_7A73D0', 'hostaddr', 'thiscall', ['out']),
        ('CTlkTable::Fetch', 'fetch', 'thiscall', ['u32', 'out']),
        ('CChatBuffer::ClearMessages', 'clear', 'thiscall', []),
        ('CScreenWorld::ClearChatMessages', 'wclear', 'thiscall', []),
        ('CScreenWorldMap::ClearChatMessages', 'mclear', 'thiscall', []),
        ('CSound::CSound', 'sound', 'thiscall', [], 'quiet'),
        ('CSound::~CSound', 'sound_end', 'thiscall', [], 'quiet'),
    ],
    'extra': {
        **lib_model.extra('cstring'),
        'empty_orig': 0x8C1758,
        'vt': 0x847F90,
        'vt_ours': ('map', '??_7CBaldurChitin@@6B@'),
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'tcp': 0x85E64C,
        'tcp_ours': ('map', '?SERV_PROV_TCP_IP@CNetwork@@2HB'),
        'ptype': 0x7A5520,
        'ptype_ours': ('map', '?GetServiceProviderType@CNetwork@@QAEEHAAH@Z'),
        'start': 0x4D2060,
        'start_ours': ('map', '?sub_4D2060@CGameSpy@@QAEEXZ'),
        'hostaddr': 0x7A73D0,
        'hostaddr_ours': ('map', '?sub_7A73D0@CNetwork@@QAEXAAVCString@@@Z'),
        'fetch': 0x7941D0,
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'clear': 0x442CA0,
        'clear_ours': ('map', '?ClearMessages@CChatBuffer@@QAEXXZ'),
        'wclear': 0x692690,
        'wclear_ours': ('map', '?ClearChatMessages@CScreenWorld@@QAEXXZ'),
        'mclear': 0x6A01C0,
        'mclear_ours': ('map', '?ClearChatMessages@CScreenWorldMap@@QAEXXZ'),
        'sound': 0x7A8BB0,
        'sound_ours': ('map', '??0CSound@@QAE@XZ'),
        'sound_end': 0x7A8E20,
        'sound_end_ours': ('map', '??1CSound@@UAE@XZ'),
        'gppi': 0x847310,
        'gppi_ours': ('map', '?GetPrivateProfileIntA@@YAIPBD0H0@Z'),
    },
}
build = accessor.builder(CASE)

TCP = 3        # CNetwork::SERV_PROV_TCP_IP, read from each image below


def ask(game=0, roger=0, kind=TCP, **kw):
    out = dict(provider=2, hosting=1, pworld='&world', pmulti=0, pmap='&map',
               joined='a', dropped='bb', left='', ret={},
               ini={('GameSpy', 'Enabled'): game, ('RogerWilco', 'Enabled'): roger},
               out={'CNetwork::GetServiceProviderType': kind, 'CNetwork::sub_7A73D0': b'10.0.0.1',
                    'CTlkTable::Fetch': [b'joined', b'dropped', b'has left']})
    return dict(out, **kw)


SETS = {
    'host-gamespy': ask(1),
    'host-gamespy-two': ask(2),
    'host-no-gamespy': ask(0),
    'host-other-provider': ask(1, kind=1),
    'hosting-two': ask(1, hosting=2),
    'client': ask(1, hosting=0),
    'client-roger': ask(1, 1, hosting=0),
    'client-roger-two': ask(1, 2, hosting=0),
    'client-roger-other': ask(1, 1, kind=1, hosting=0),
    'host-roger': ask(1, 1),
    'hosting-two-roger': ask(1, 1, hosting=2),
    'no-screens': ask(pworld=0, pmap=0),
    'only-map': ask(pworld=0),
}

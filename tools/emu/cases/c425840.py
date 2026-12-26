"""0x425840 CBaldurChitin::OnMultiplayerSessionClose.

From the listing 0x425840..0x4258b2: two calls on the engine's CGameSpy
(+0x18D4), GetPrivateProfileIntA("RogerWilco", "Enabled", 0, ini) with the ini
name from g_pBaldurChitin, the service provider's type when the answer is
exactly 1 (0x425888), and the shutdown mark of this object's CBaldurMessage.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::OnMultiplayerSessionClose',
    'short': 'OnMultiplayerSessionClose',
    'exe': 0x425840,
    'ours': ('map', '?OnMultiplayerSessionClose@CBaldurChitin@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin', 'chitin': 'CChitin', 'baldur': 'CBaldurChitin'},
    'globals': {'gchitin': 'chitin', 'gbaldur': 'baldur'},
    'vtables': {'this': 'vt', 'baldur': 'vt'},
    'fields': {
        'gamespy': ('chitin', 0x18D4, ('cGameSpy',), 0),
        'network': ('chitin', 0x952, ('cNetwork',), 0),
        'provider': ('chitin', 0x96E, ('cNetwork', 'm_nServiceProvider'), 4),
        'shutdown': ('this', 0x488F, ('m_cBaldurMessage', 'm_bPlayerShutdown'), 1),
    },
    'callees': [
        ('CGameSpy::sub_4D1EC0', 'beat', 'thiscall', ['u32']),
        ('CGameSpy::sub_4D2310', 'shut', 'thiscall', []),
        ('CNetwork::GetServiceProviderType', 'ptype', 'thiscall', ['u32', 'out']),
        ('GetPrivateProfileIntA', 'gppix', 'win32', ['cstr', 'cstr', 'u32', 'cstr']),
    ],
    'extra': {
        'vt': 0x847F90,
        'vt_ours': ('map', '??_7CBaldurChitin@@6B@'),
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'beat': 0x4D1EC0,
        'beat_ours': ('map', '?sub_4D1EC0@CGameSpy@@QAEEH@Z'),
        'shut': 0x4D2310,
        'shut_ours': ('map', '?sub_4D2310@CGameSpy@@QAEEXZ'),
        'ptype': 0x7A5520,
        'ptype_ours': ('map', '?GetServiceProviderType@CNetwork@@QAEEHAAH@Z'),
        # gppix (not gppi): a 'gppi_ours' extra would let accessor install its
        # own gppi stub on ours only, and its record decodes the strings
        # ('RogerWilco' as str) where the exe-side callee stub keeps bytes.
        'gppix': 0x847310,
        'gppix_ours': ('map', '?GetPrivateProfileIntA@@YAIPBD0H0@Z'),
    },
}
build = accessor.builder(CASE)

W = dict(shutdown=0, provider=5)
SETS = {'answer %d' % n: dict(W, ret={'GetPrivateProfileIntA': n}) for n in (0, 1, 2, -1)}

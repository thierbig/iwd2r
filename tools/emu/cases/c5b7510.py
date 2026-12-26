"""0x5B7510 CInfGame::GetArea(CString): the loaded area with a name.

From the listing 0x5b7510..0x5b75b6: the first of the twelve areas (+0x37e2)
that is there and whose name (+0x1f0) equals the text, or none.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::GetArea', 0x5B7510, '?GetArea@CInfGame@@QAEPAVCGameArea@@VCString@@@Z', ret='addr',
    lib=('cstring', 'crt'), objects={'this': 'CInfGame', 'a': 'CGameArea', 'b': 'CGameArea'},
    fields={**{'area%d' % i: ('this', 0x37E2 + 4 * i, ('m_gameAreas', 4 * i), 4) for i in range(12)},
            'a-name': ('a', 0x1F0, ('m_resRef',), 8), 'b-name': ('b', 0x1F0, ('m_resRef',), 8)},
    args=[('name', 'string')])
build = accessor.builder(CASE)
ref = lambda s: int.from_bytes(s.encode().ljust(8, b'\0'), 'little')


def ask(name, a='AR1000', b='AR1001', **places):
    return {**{'area%d' % i: 0 for i in range(12)}, **places, 'a-name': ref(a), 'b-name': ref(b), 'name': name}


SETS = {
    'first': ask('AR1000', area0='&a', area1='&b'), 'last': ask('AR1001', area0='&a', area11='&b'),
    'small-letters': ask('ar1000', area0='&a'), 'absent': ask('AR1002', area0='&a', area11='&b'),
    'none': ask('AR1000'), 'eight': ask('AR100012', a='AR100012', area3='&a'), 'twice': ask('AR1', 'AR1', 'AR1', area4='&b', area5='&a'),
    'longer-text': ask('AR10001', area3='&a'), 'empty': ask('', a='', area3='&a'),
}

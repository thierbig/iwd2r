"""0x5AC0D0: every loaded area notes whether it forbids saving (dword +0xb16).

From the listing 0x5ac0d0..0x5ac10e: 1 when CGameArea::CanSaveGame answers
false (a byte), else 0; for each of the twelve areas that is there and loaded.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::sub_5AC0D0', 0x5AC0D0, '?sub_5AC0D0@CInfGame@@QAEXXZ',
    objects={'this': 'CInfGame', 'a': 'CGameArea', 'b': 'CGameArea'},
    fields={**{'area%d' % i: ('this', 0x37E2 + 4 * i, ('m_gameAreas', 4 * i), 4) for i in range(12)},
            **{'%s-%s' % (o, n): (o, at, (path,), w) for o in 'ab' for n, at, path, w in (
                ('loaded', 0x1EF, 'm_bAreaLoaded', 1), ('answer', 0xB16, 'field_B16', 4))}},
    callees=[('CanSaveGame', 'can', 'thiscall', ['gone'])],
    extra={'can': 0x46F5A0, 'can_ours': ('map', '?CanSaveGame@CGameArea@@QAEEAAI@Z')})
build = accessor.builder(CASE)


def ask(can, a=1, b=1, **places):
    return {**{'area%d' % i: 0 for i in range(12)}, **places, 'a-loaded': a, 'b-loaded': b, 'a-answer': 7,
            'b-answer': 7, 'ret': {'CanSaveGame': can}}


SETS = {
    'both': ask([1, 0], area0='&a', area11='&b'), 'other-way': ask([0, 1], area4='&a', area5='&b'),
    'not-loaded': ask([0], b=0, area0='&a', area1='&b'), 'none': ask(0), 'byte': ask(0x100, area2='&a'),
}

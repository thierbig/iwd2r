"""0x5C7830 CInfGame::IsItemExclusive: only one magical protection at a time.

From the listing 0x5c7830..0x5c78e6.  For an exclusive item (0x545730) the
slots 7, 8, 1, 4, 0 are looked through, the asked one left out: an exclusive
item in one of them gives true and message 0x50cd.  The message is -1 first.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::IsItemExclusive', 0x5C7830,
    '?IsItemExclusive@CInfGame@@QAEHPAVCGameSprite@@HPAVCItem@@AAI@Z', ret='u32', chitin=True,
    objects={'this': 'CInfGame', 'a': 'CGameSprite', 'item': 'CItem', 'plain': 'CItem', 'ring': 'CItem'},
    size=dict.fromkeys(('item', 'plain', 'ring'), 0x100),
    fields={'slot%d' % i: ('a', 0x4AD8 + 4 * i, ('m_equipment', 'm_items', 4 * i), 4) for i in range(12)},
    args=[('who', 'val'), ('slot', 'val'), ('what', 'val'), ('message', 'dword')],
    callees=[('IsItemExclusive', 'is', 'thiscall', ['addr'])],
    extra={'is': 0x545730, 'is_ours': ('map', '?IsItemExclusive@CRuleTables@@QBEHPAVCItem@@@Z')})
build = accessor.builder(CASE)


def ask(slot, what='&item', **have):
    return {**{'slot%d' % i: have.get('s%d' % i, 0) for i in range(12)}, 'who': '&a', 'slot': slot,
            'what': what, 'message': 5, 'ret': lambda seen: seen[1] in ('item', 'ring')}


SETS = {**{'other-in-%d' % i: ask(2, **{'s%d' % i: '&ring'}) for i in range(12)},
        **{'same-slot-%d' % i: ask(i, **{'s%d' % i: '&ring'}) for i in (0, 1, 4, 7, 8)},
        'plain-item': ask(2, '&plain', s7='&ring'), 'no-item': ask(2, 0, s7='&ring'),
        'plain-others': ask(2, s7='&plain', s8='&plain', s0='&plain'),
        'after-a-plain-one': ask(7, s7='&ring', s8='&plain', s4='&ring'), 'nothing-worn': ask(7)}

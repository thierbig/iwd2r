"""0x765E40 CGameSprite::DisplaySkills.

The skill lines of the character record: a skill whose base and current value
agree is shown once, and left out at zero; else both are shown.  Both values
are signed bytes (movsx at 0x765EC9 and at 0x765ED0), so a skill below zero in
the file is a small negative number, not one near 256.

The order of the skills is reversed by the planted rule answer; the text line
is compared after formatting.
"""
import sprite_model

T, C = 'thiscall', 'cdecl'
COUNT = 16


CASE, make = sprite_model.case(
    0x765E40, 'CGameSprite::DisplaySkills', '?DisplaySkills@CGameSprite@@QAEXPAVCUIControlTextDisplay@@@Z',
    world=True,
    objects={'text': None, 'engine': None},
    size={'text': 0x100, 'engine': 0x100},
    fields={'rules': ('game', 0, 'm_ruleTables', 0), 'engine now': ('chitin', 0x3C4, 'pActiveEngine', 4),
            **{'base %d' % i: (0x7B4 + i, 'm_baseStats.m_skills+%d' % i, 1) for i in range(COUNT)},
            **{'now %d' % i: (0xA64 + i, 'm_derivedStats.m_nSkills+%d' % i, 1) for i in range(COUNT)}},
    callees={
        'GetSkillId': (0x545D80, '?GetSkillId@CRuleTables@@QBEII@Z', T, ['u32']),
        'GetSkillName': (0x545CA0, '?GetSkillName@CRuleTables@@QBEII@Z', T, ['u32']),
    },
    extra={'fetch': 0x427B60, 'fetch_ours': ('map', '?FetchString@CBaldurEngine@@SA?AVCString@@I@Z'),
           'update': 0x427C20,
           'update_ours': ('map', '?UpdateText@CBaldurEngine@@SAXPAVCUIControlTextDisplay@@PBDZZ')},
    args=[('pText', 'val')])


def build(side, inp, pe, addrs, ctx):
    m = make(side, inp, pe, addrs, ctx)
    ours = '_ours' if side == 'ours' else ''

    def fetch(_m, a):
        m.lib.put(a[0], b'name %d' % a[1])
        return a[0], [a[1]]

    def update(_m, a):      # the exe's takes the engine too
        a = a if ours else a[1:]
        rest = a[2:]
        return 0, [m.named(a[0]), m.lib._formatted(m.lib.chars(a[1]), lambda: rest.pop(0))]

    m.add_stub({'name': 'FetchString', 'kind': 'code', 'addr': addrs['fetch' + ours], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'action': fetch})
    m.add_stub({'name': 'UpdateText', 'kind': 'code', 'addr': addrs['update' + ours], 'conv': 'cdecl',
                'nargs': 6, 'pop': 0, 'action': update})
    return m


def _set(base=(), now=(), text='&text', engine='&engine'):
    """`base` and `now`: {skill: value}, zero elsewhere."""
    base, now = dict(base), dict(now)
    return {'chitin.game': '&game', 'engine now': engine, 'pText': text,
            **{'base %d' % i: base.get(i, 0) for i in range(COUNT)},
            **{'now %d' % i: now.get(i, 0) for i in range(COUNT)},
            'ret': {'GetSkillId': lambda seen: COUNT - 1 - seen[1], 'GetSkillName': lambda seen: 1000 + seen[1]}}


SETS = {
    'none': _set(),
    'same': _set({0: 4, 15: 127}, {0: 4, 15: 127}),
    'better-now': _set({3: 4}, {3: 9}),
    'only-now': _set({}, {7: 1}),
    'lost': _set({8: 6}, {8: 0}),
    'now-negative': _set({2: 1}, {2: 0xFF}),
    'both-negative-same': _set({2: 0xFE}, {2: 0xFE}),
    'both-negative': _set({2: 0xFE}, {2: 0xFD}),
    'base-negative': _set({2: 0x80, 5: 0xFF}, {2: 3}),
    'all': _set({i: i for i in range(COUNT)}, {i: i * 17 & 0xFF for i in range(COUNT)}),
    'no-text': _set(text=0),
    'no-engine': _set(engine=0),
}

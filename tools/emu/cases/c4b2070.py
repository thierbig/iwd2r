"""0x4B2070 CGameEffectStoneToFlesh::ApplyEffect(this, CGameSprite*).

Only for a petrified creature: its owner sends a Raise Dead effect (flags 0x2B);
one hit point, icon 71 goes; an exportable character gets its dialog and view back.  The effect
is sent as a copy; the planted copy is the effect itself.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B2070, 'CGameEffectStoneToFlesh')


def tune(m, inp, addrs):
    for spec in m.stubs.values():
        if spec['name'] == 'Copy':
            spec['action'] = lambda mc, raw: (raw[0], None)
    t.uncompared(m, 'Copy')


build = t.builder(CASE, tune)

SETS = t.control({
    f'state{g:x}-flags{f:x}-portrait{p}': {'eff': dict(m_done=7), 'spr': {('derived', 0, 4): g, ('base', 8, 4): f},
                                           'ret': {'GetCharacterPortraitNum': p}}
    for g in (0, 0x80, 0xFFFFFF7F, 0xFFFFFFFF) for f in (0, 0x800) for p in (0xFFFF, 2)
})

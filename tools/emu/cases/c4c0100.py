"""0x4C0100 CGameEffectMinHitPoints::ApplyEffect(this, CGameSprite*).

The first of these effects sets the minimum, a second one ends.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4C0100, 'CGameEffectMinHitPoints')
MIN = 0xD4              # m_nMinHitPoints in the derived stats
build = t.builder(CASE)

SETS = {
    f'{n}-now{v}': {**s, 'spr': {**s['spr'], ('derived', MIN, 4): v}}
    for v in (0, 1, -1, 50)
    for n, s in t.grid(flags=(0,), amounts=(5, 0, -20), durations=(1,), secondary=(1,), state=('clear',)).items()
}

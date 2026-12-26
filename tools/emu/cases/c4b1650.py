"""0x4B1650 CGameEffectSlow::ApplyEffect(this, CGameSprite*).

Ends at once in a cut scene; otherwise text 14668 and AddSlowEffect, which runs for real.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B1650, 'CGameEffectSlow')
build = t.builder(CASE)

SETS = {f'cut{c}-{n}': {**s, 'game': {'cutscene': c}} for c in (0, 1, 2) for n, s in t.grid(amounts=(5,)).items()}

"""0x4BD650 CGameEffectEntangle::ApplyEffect(this, CGameSprite*).

Ends in a cut scene.  Visual effect, sound CRE_P01; once: spell state, icon 92,
-2 attack, -4 dexterity through the best-bonus rule, and no movement.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BD650, 'CGameEffectEntangle')
build = t.builder(CASE)

SETS = {f'cut{c}-{n}': {**s, 'game': {'cutscene': c}} for c in (0, 1) for n, s in t.grid(amounts=(5,)).items()}

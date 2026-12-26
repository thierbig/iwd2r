"""0x4B3D00 CGameEffectDispelEffects::ApplyEffect(this, CGameSprite*).

Removes the seven Eye abilities, then the timed effects: all of them with flags
0, else by a 1d100 roll against the caster level; re-equips the creature.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B3D00, 'CGameEffectDispelEffects')
build = t.builder(CASE)

SETS = {f'{n}-roll{r}': {**s, 'ret': {'rand': r}} for r in (0, 99, 12345)
        for n, s in t.grid(flags=(0, 1, 2), amounts=(5,), durations=(1,), state=('clear',)).items()}

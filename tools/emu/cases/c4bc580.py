"""0x4BC580 CGameEffectDisableSpellType::ApplyEffect(this, CGameSprite*).

Flags 0 disables the three kinds of spells, 1 the first two, 2 to 4 one kind; the selected creature has its buttons redrawn.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BC580, 'CGameEffectDisableSpellType')
build = t.builder(CASE)

SETS = {
    f'{n}-sel{q}': {**s, 'ret': {'GetSelectedCharacter': q}}
    for q in (3, 2) for n, s in t.grid(flags=tuple(range(6)), amounts=(5,), durations=(1,), secondary=(1,), state=('clear',)).items()
}

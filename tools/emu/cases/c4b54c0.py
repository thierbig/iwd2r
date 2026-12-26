"""0x4B54C0 CGameEffectDayBlindness::ApplyEffect(this, CGameSprite*).

Drow -1 and duergar -2 to the saves and every skill, once.  Without an area nothing happens.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B54C0, 'CGameEffectDayBlindness')
build = t.builder(CASE)

SETS = t.control({
    f'{n}-race{r}-sub{b}-area{a}': {**s, 'area': a, 'sraw': {0x26: (1, r), 0x27: (1, b)}}
    for a in (True, False) for r in range(8) for b in range(4)
    for n, s in t.grid(flags=(0,), amounts=(5,), durations=(1,), secondary=(0,)).items()
})
